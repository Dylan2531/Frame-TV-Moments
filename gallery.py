import tempfile
import os, json, time, random, hashlib, re, threading, math
from bisect import bisect_left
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
DEFAULT=dict(style='Linnen',counts=[6],gap=36,amount=16,hours=24,album='',season=False,fit=False,seasonal=True,source='nas',layout='Speels',clouds=[],mix={},gradual=True)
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

def season_order(photos,ages,month=None,new=()):
    # Sorteer op seizoen en schud daarbinnen. / Sort by season and shuffle within it.
    # new: pas toegevoegd, die gaan altijd voor. / new: just added, these always come first.
    # Daarna wat nog niet te zien was. Wat kort geleden te zien was, schuift naar achteren maar niet in vaste volgorde.
    # Then photos not seen yet. Recently shown ones move back, without repeating the previous order.
    shown=sorted(ages[p['id']] for p in photos if ages.get(p['id']))
    def turn(p):
        age=ages.get(p['id'])
        return 1+bisect_left(shown,age)/len(shown)+random.random()/2 if age else random.random()
    if not month:return sorted(photos,key=lambda p:(p['id'] not in new,turn(p)))
    def score(p):
        m=int(p['date'][5:7]) if p['date'] else None
        dist=min(abs(m-month),12-abs(m-month)) if m else 4
        rank=0 if m and quarter(m)==quarter(month) else 1 if dist<=2 else 2 if not m else 3
        return p['id'] not in new,rank,turn(p)
    return sorted(photos,key=score)

def spread(weights):
    """Turn weights into whole percentages that add up to 100, with at least 1 each. The browser does the same."""
    total=sum(weights.values())
    exact={k:w*100/total for k,w in weights.items()}
    parts={k:max(1,int(v)) for k,v in exact.items()}
    # Verdeel wat door afronden overblijft. / Hand out what rounding left over.
    for k in sorted(exact,key=lambda k:int(exact[k])-exact[k]):
        if sum(parts.values())<100:parts[k]+=1
    while sum(parts.values())>100:parts[max(parts,key=parts.get)]-=1
    return parts

class Queue:
    """Photos waiting for a place in this set. Every photo is handed out once.

    With shares, each album gets its percentage of the places. When an album runs out, the others fill in.
    """
    def __init__(self,photos,shares=None,quarter=None,new=()):
        self.shares=shares or {None:100}
        self.quarter=quarter
        self.new=set(new)
        self.lines={}
        for photo in photos:self.lines.setdefault(self.home(photo),[]).append(photo)
        self.taken=dict.fromkeys(self.lines,0)
        # Bij gelijke stand beslist het toeval, niet de albumvolgorde. / Chance settles a tie, not the album order.
        self.luck={k:random.random() for k in self.lines}

    def pack(self):
        return dict(ids=[p['id'] for line in self.lines.values() for p in line],taken=[[k,n] for k,n in self.taken.items()],quarter=self.quarter,new=sorted(self.new))

    @classmethod
    def unpack(cls,saved,photos,shares=None):
        queue=cls([photos[i] for i in saved['ids']],shares,saved['quarter'],saved['new'])
        queue.taken.update((k,n) for k,n in saved['taken'])
        return queue

    def __len__(self):
        return sum(map(len,self.lines.values()))

    def home(self,photo):
        return photo['group'] if None not in self.shares else None

    def due(self,lines,taken):
        # Het album dat het verst achterloopt op zijn deel. / The album that is furthest behind its share.
        return min((k for k in lines if lines[k]),key=lambda k:((taken[k]+.5)/self.shares[k],self.luck[k]))

    def rank(self,photo):
        """Whether the photo is new, and whether it is from this season."""
        return photo['id'] in self.new,self.quarter is not None and bool(photo['date']) and quarter(int(photo['date'][5:7]))==self.quarter

    def ahead(self,k):
        """Look at the next k photos without taking them."""
        # Houd voorrang voor nieuwe foto’s en die van het seizoen. / Never skip a new or seasonal photo in favour of another.
        lines={}
        for key,line in self.lines.items():
            if line:lines[key]=[p for p in line if self.rank(p)==self.rank(line[0])][:k]
        taken=self.taken.copy();found=[]
        while len(found)<k and any(lines.values()):
            key=self.due(lines,taken)
            found.append(lines[key].pop(0))
            taken[key]+=1
        return found

    def take(self,photo):
        key=self.home(photo)
        self.lines[key].remove(photo)
        self.taken[key]+=1

    def unused(self,photo):
        """A taken photo did not make it into a collage, so it does not count for its album."""
        self.taken[self.home(photo)]-=1

    def pick(self,days=None):
        """Take the next photo, preferably from a day that is not in days."""
        line=self.lines[self.due(self.lines,self.taken)]
        photo=line[0]
        if days is not None:
            photo=next((p for p in line if self.rank(p)==self.rank(line[0]) and (not p['date'] or p['date'] not in days)),photo)
        self.take(photo)
        return photo

# Mappen van de NAS of Windows, zonder eigen foto's. / NAS and Windows folders that hold no photos of your own.
SYSTEM_FOLDERS={'#recycle','@recycle','@recycle_bin','$recycle.bin','recycle bin','recycler','.trash','#snapshot','@snapshot',
                '@eadir','@tmp','@sharebin','@appstore','lost+found','system volume information'}

def skipped(parts):
    return any(s.startswith('.') for s in parts) or any(s.lower() in SYSTEM_FOLDERS for s in parts[:-1])

def scan(album,root=SRC,cache_fits=None,report=None):
    cache=load(DATA/'cache-v2.json',{})
    found={}; new={}; bad=0; albums=set()
    for p in root.rglob('*'):
        if p.suffix.lower() not in ('.jpg','.jpeg','.png','.webp','.heic','.heif') or p.is_symlink() or not p.is_file():continue
        rel=p.relative_to(root)
        if skipped(rel.parts) or root.resolve() not in p.resolve().parents:continue
        if len(rel.parts)>1: albums.add(rel.parts[0])
        if report:report(len(new)+bad+1)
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

# Zo vaak mag een collage uit twee foto's bestaan. / How often a collage may hold just two photos.
PAIR_CHANCE=.07

def group_size(limit,available,last,loose):
    """Number of photos for the next collage. With a limit above two, pairs are rare.

    loose: leftover photos still find a place, so they need no collage of their own.
    """
    top=min(limit,available)
    if limit<=2 or top<=2:
        sizes=list(range(1 if limit<=2 or top==1 else 2,top+1))
        # Laat geen losse foto over. / Avoid leaving a single photo at the end.
        choices=[i for i in sizes if i!=last.get('n')] or sizes
        choices=[i for i in choices if available-i!=1] or choices
    else:
        if last and last.get('n')!=2 and available>4 and random.random()<PAIR_CHANCE:return 2
        sizes=list(range(3,top+1))
        # Laat geen één of twee foto's over. / Avoid leaving one or two photos behind.
        choices=[i for i in sizes if available-i not in (1,2)]
        if not choices:choices=sizes if loose else [i for i in sizes if available-i!=1] or [2]
        choices=[i for i in choices if i!=last.get('n')] or choices
    return random.choice(choices) if last else max(choices)

def choose(cfg,last):
    queue=cfg['_queue']
    if not queue:raise ValueError('empty queue')
    n=group_size(max(cfg['counts']),len(queue),last,cfg.get('gradual'))
    group=[]
    while len(group)<n:
        # Een eigen selectie houdt haar volgorde. / A hand-picked selection keeps its order, also within one day.
        group.append(queue.pick(None if cfg.get('guest') else {p['date'] for p in group}))
    if '_prepare' in cfg:
        # Onleesbare en dubbele foto's vallen af. / Unreadable and duplicate photos drop out of the group.
        asked=group.copy()
        cfg['_prepare'](group)
        for photo in asked:
            if photo not in group:queue.unused(photo)
        n=len(group)
        if not group:return [],last
    group.sort(key=lambda p:p['ratio'])
    def aspect(b):return (b[2]-b[0])*16/9/(b[3]-b[1])
    choices=[]
    for name,boxes in layouts(n):
        boxes.sort(key=aspect)
        loss=sum(abs(math.log(aspect(b)/p['ratio'])) for b,p in zip(boxes,group))/n
        choices.append((loss+random.random()*.16+.17*(last.get('name')==name),name,boxes))
    _,name,boxes=min(choices)
    ids=[p['id'] for p in group]
    return list(zip(group,boxes)),dict(ids=ids,n=n,name=name)

def swap(cfg,scene,last):
    """Replace one or two photos of a collage. Every other photo keeps its place.

    scene holds the photos, the shape (ratio) of each place and the places that still show their first photo.
    Returns the number of new photos, or 0 when it is time for a new collage.
    """
    photos,slots,left=scene['photos'],scene['slots'],scene['left']
    if len(photos)<2:return 0
    queue=cfg['_queue']
    # Laat geen losse foto over voor een nieuwe collage. / Leave no single photo behind for a new collage.
    few=len(queue)<3
    if few and not left:left=set(range(len(photos)))
    if not queue or not left:return 0
    options=queue.ahead(6 if '_prepare' in cfg else 30)
    if '_prepare' in cfg:
        ready=photos+options
        cfg['_prepare'](ready)
        kept={p['id'] for p in ready}
        for photo in options:
            if photo['id'] not in kept:
                queue.take(photo)
                queue.unused(photo)
        if not {p['id'] for p in photos}<=kept:return 0
        options=[p for p in options if p['id'] in kept]
    changed=[]
    for _ in range(random.randint(1,2) if len(photos)>3 else 1):
        # Zoek een foto die in een vrijgekomen plek past. / Find a photo that fits one of the places.
        fits=[]
        for place in left-set(changed):
            days={p['date'] for i,p in enumerate(photos) if i!=place and p['date']}
            for k,photo in enumerate(options):
                miss=abs(math.log(slots[place]/photo['ratio']))
                if few or miss<=.3:fits.append((miss+.01*k+.1*(photo['date'] in days),place,k))
        if not fits:break
        _,place,k=min(fits)
        photo=options.pop(k)
        photos[place]=photo
        queue.take(photo)
        changed.append(place)
    scene['left']=left-set(changed)
    if changed:last['ids']=[p['id'] for p in photos]
    return len(changed)

def pick_layout(cfg):
    if cfg['layout']!='Afwisselend':return cfg['layout']
    # Gebruik elke lay-out een keer voordat er een terugkomt. / Use every design before repeating one.
    bag=cfg.setdefault('_layouts',[])
    if not bag:
        bag.extend(random.sample(list(designs.DESIGNS),len(designs.DESIGNS)))
        # Nooit twee keer dezelfde achter elkaar. / Never the same one twice in a row.
        if bag[-1]==cfg.get('_layout'):bag.reverse()
    cfg['_layout']=bag.pop()
    return cfg['_layout']

def paint(plan,color,cfg,width=3840,layout=None,seed=None):
    layout=layout or pick_layout(cfg)
    if layout!='Strak':
        return designs.paint(layout,[photo for photo,_ in plan],color,cfg['gap'],width,seed)
    height=width*9//16
    gap=round(cfg['gap']*width/3840)
    canvas=Image.new('RGB',(width,height),color)
    for p,(x,y,r,b) in plan:
        left,top=round(gap/2+x*(width-gap)+gap/2),round(y*(height-gap)+gap)
        w,h=round(r*(width-gap))-left,round(b*(height-gap))-top
        with Image.open(p['path']) as raw:
            img=ImageOps.exif_transpose(raw).convert('RGB')
        keep=cfg['fit'] or abs(math.log((w/h)/p.get('shape',p['ratio'])))>.48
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
