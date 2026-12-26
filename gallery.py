import tempfile
import os, json, time, random, hashlib, re, threading, math
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageOps
import designs
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

Image.MAX_IMAGE_PIXELS = 60000000
ROOT=Path(os.getenv('ROOT','.'))
SRC,OUT,DATA=[ROOT/x for x in ('photos','output','data')]
for d in (SRC,OUT,DATA): d.mkdir(exist_ok=True)
DEFAULT=dict(style='Linnen',counts=[6],gap=36,amount=16,hours=24,album='',season=False,fit=False,seasonal=True,source='nas',layout='Speels',clouds=[])
LAYOUTS=(*designs.DESIGNS,'Strak','Afwisselend')
COLORS={'Linnen':'#f2eee5','Galerie':'#191b1c','Wit':'#ffffff','Salie':'#d7ded1','Klei':'#dfbeaa','Mist':'#d7e2ea'}

def save(path,obj):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(json.dumps(obj).encode())
            f.flush()
            tmp.replace(path)
        finally:tmp.unlink(missing_ok=True)

def load(path,default):
    return json.loads(path.read_text()) if path.exists() else default

def shot_date(exif,name):
    try: original=exif.get_ifd(34665).get(36867)
    except Exception: original=None
    for v in (original,exif.get(36867),name,exif.get(306)):
        match=re.search(r'((?:19|20)\d{2})[-:]?(\d{2})[-:]?(\d{2})',str(v)[:32])
        if match:
            try: return datetime(*map(int,match.groups())).date().isoformat()
            except ValueError: pass
    return ''

def quarter(month):
    return month%12//3

def season_order(photos,ages,month):
    # Sorteer op seizoen en laatste gebruik. / Sort once per batch. Within the same season prefer the least recently shown.
    def score(p):
        m=int(p['date'][5:7]) if p['date'] else None
        dist=min(abs(m-month),12-abs(m-month)) if m else 4
        rank=0 if m and quarter(m)==quarter(month) else 1 if dist<=2 else 2 if not m else 3
        return rank,ages.get(p['id'],0),dist+random.random()*3
    return sorted(photos,key=score)

# Mappen van de NAS of Windows, zonder eigen foto's. / NAS and Windows folders that hold no photos of your own.
SYSTEM_FOLDERS={'#recycle','@recycle','@recycle_bin','$recycle.bin','recycle bin','recycler','.trash','#snapshot','@snapshot',
                '@eadir','@tmp','@sharebin','@appstore','lost+found','system volume information'}

def skipped(parts):
    return any(s.startswith('.') for s in parts) or any(s.lower() in SYSTEM_FOLDERS for s in parts[:-1])

def scan(album,root=SRC,cache_fits=None):
    cache=load(DATA/'cache-v2.json',{})
    found={}; new={}; bad=0; albums=set()
    for p in root.rglob('*'):
        if p.suffix.lower() not in ('.jpg','.jpeg','.png','.webp','.heic','.heif') or p.is_symlink() or not p.is_file():continue
        rel=p.relative_to(root)
        if skipped(rel.parts) or root.resolve() not in p.resolve().parents:continue
        if len(rel.parts)>1: albums.add(rel.parts[0])
        try:
            st=p.stat()
            key=str(p)
            rec=cache.get(key,{})
            if rec.get('tag')!=[st.st_mtime_ns,st.st_size]:
                if st.st_size>80000000: raise ValueError()
                with Image.open(p) as im:
                    w,h=im.size
                    if w*h>60000000: raise ValueError()
                    exif=im.getexif()
                    if exif.get(274,1) in (5,6,7,8):w,h=h,w
                    date=shot_date(exif,p.name)
                    im.thumbnail((64,64))
                    im.load()
                rec=dict(tag=[st.st_mtime_ns,st.st_size],ratio=w/h,id=hashlib.sha256(p.read_bytes()).hexdigest(),date=date if re.fullmatch(r'\d{4}-\d\d-\d\d',date) else '')
            new[key]=rec
            if not album or (len(rel.parts)>1 and rel.parts[0]==album):found[rec['id']]=dict(rec,path=p)
        except Exception:bad+=1
    if cache_fits is None or cache_fits(len(json.dumps(new).encode())):
        save(DATA/'cache-v2.json',new)
    return list(found.values()),sorted(albums),bad

# Probeer kolommen en rijen. / Each column holds a stack of equally high photos. Also try horizontal bands.
patterns={1:['1'],2:['11'],3:['12','21','111'],4:['22','13','31','121','211','112'],5:['23','32','122','212','221'],6:['222','33','132','231','213','312']}
def layouts(n):
    for pat in patterns[n]:
        for flip in (False,True):
            for bias in ([1,.72,1.42] if len(pat)>1 else [1]):
                if flip and n==1:continue
                widths=[bias]+[1]*(len(pat)-1)
                x=0; boxes=[]
                for c,width in zip(map(int,pat),widths):
                    dx=width/sum(widths)
                    for i in range(c):
                        b=(x,i/c,x+dx,(i+1)/c)
                        boxes.append((b[1],b[0],b[3],b[2]) if flip else b)
                    x+=dx
                yield pat+str(flip),boxes

def choose(pool,hist,cfg,last):
    limit=max(cfg['counts'])
    available=len(cfg.get('_queue',pool))
    top=min(limit,available)
    sizes=list(range(1 if limit<=2 or top==1 else 2,top+1))
    # Prefer different sizes and avoid leaving a single photo at the end.
    choices=[i for i in sizes if i!=last.get('n')] or sizes
    balanced=[i for i in choices if available-i!=1] or choices
    n=max(balanced) if not last else random.choice(balanced)
    if cfg.get('guest'):
        # Keep the selected order, including photos from the same day.
        if limit>=3 and available-n==1:
            n=max(i for i in sizes if available-i!=1)
        group=cfg['_queue'][:n]
        del cfg['_queue'][:n]
        draw=[]
    elif '_queue' in cfg:
        queue=cfg['_queue']
        if not queue:raise ValueError('empty queue')
        n=min(n,len(queue))
        group=[]
        while len(group)<n:
            # Houd voorrang voor seizoensfoto’s. / Never skip a seasonal photo in favour of another season for date diversity.
            def same(p):
                return p['date'] and quarter(int(p['date'][5:7]))==cfg['_quarter']
            days={p['date'] for p in group}
            j=next((i for i,p in enumerate(queue) if bool(same(p))==bool(same(queue[0])) and (not p['date'] or p['date'] not in days)),0)
            group.append(queue.pop(j))
        draw=[]
    else:
        # Maak de ronde af. / Complete a round before drawing again.
        fresh=[p for p in pool if p['id'] not in hist]
        if len(fresh)<n:
            if not fresh:hist.clear()
            else:n=len(fresh)
        options=[p for p in pool if p['id'] not in hist]
        random.shuffle(options)
        options.sort(key=lambda p:p['id'] in last.get('ids',[]))
        group=[];days=set()
        for p in options:
            if p['date'] and p['date'] in days:continue
            group.append(p);days.add(p['date'])
            if len(group)==n:break
        group.extend([p for p in options if p not in group][:n-len(group)])
        draw=list(group)
        if len(group)<min(sizes):
            # Vul aan uit de volgende ronde. / Complete the last frame with distinct images from the next cycle.
            extra=[p for p in pool if p not in group]
            random.shuffle(extra)
            extra.sort(key=lambda p:p['id'] in last.get('ids',[]))
            hist.clear()
            draw=extra[:min(sizes)-len(group)]
            group+=draw
            n=len(group)
    if '_prepare' in cfg:
        # Onleesbare foto's vallen af. / Unreadable photos drop out of the group.
        cfg['_prepare'](group)
        n=len(group)
        if not group:
            for photo in draw:hist[photo['id']]=len(hist)
            return [],last
    group.sort(key=lambda p:p['ratio'])
    def aspect(b):return (b[2]-b[0])*16/9/(b[3]-b[1])
    choices=[]
    for name,boxes in layouts(n):
        boxes.sort(key=aspect)
        loss=sum(abs(math.log(aspect(b)/p['ratio'])) for b,p in zip(boxes,group))/n
        choices.append((loss+random.random()*.16+.17*(last.get('name')==name),name,boxes))
    _,name,boxes=min(choices)
    ids=[p['id'] for p in group]
    for photo in draw:hist[photo["id"]]=len(hist)
    return list(zip(group,boxes)),dict(ids=ids,n=n,name=name)

def paint(plan,color,cfg,width=3840):
    layout=cfg['layout']
    if layout=='Afwisselend':
        # Gebruik elke lay-out een keer voordat er een terugkomt. / Use every design before repeating one.
        bag=cfg.setdefault('_layouts',[])
        if not bag:bag.extend(random.sample(list(designs.DESIGNS),len(designs.DESIGNS)))
        layout=bag.pop()
    if layout!='Strak':
        return designs.paint(layout,[photo for photo,_ in plan],color,cfg['gap'],width)
    height=width*9//16
    gap=round(cfg['gap']*width/3840)
    canvas=Image.new('RGB',(width,height),color)
    for p,(x,y,r,b) in plan:
        left,top=round(gap/2+x*(width-gap)+gap/2),round(y*(height-gap)+gap)
        w,h=round(r*(width-gap))-left,round(b*(height-gap))-top
        with Image.open(p['path']) as raw:
            img=ImageOps.exif_transpose(raw).convert('RGB')
        keep=cfg['fit'] or abs(math.log((w/h)/p['ratio']))>.48
        fit=ImageOps.contain if keep else ImageOps.fit
        tile=fit(img,(w,h),method=Image.Resampling.LANCZOS)
        canvas.paste(tile,(left+(w-tile.width)//2,top+(h-tile.height)//2))
    return canvas

def palette(cfg):
    name=cfg['style'];note=name
    if cfg['season']:
        idx=datetime.now().month%12//3
        name=['Mist','Salie','Linnen','Klei'][idx]
        note=['Winter','Lente','Zomer','Herfst'][idx]+' · '+name
    return COLORS[name],note
