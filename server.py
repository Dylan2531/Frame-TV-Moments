"""Lokaal beheer en planning / Local administration and scheduling."""
from gallery import *
import gphotos,icloud,sessions,storage
import io,secrets,tempfile,traceback
from urllib.parse import parse_qs,urlsplit
import frame_tv
tv=frame_tv.Television()
catalog={}
TV_ACTIONS=('show','duration','pair','preferences','disconnect','discover','testTV','poll')

from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

lock=threading.Lock()
# Bezet zolang bestanden van plaats wisselen. / Held while a new set replaces the files.
publishing=threading.Lock()

class Lane:
    """Jobs for one background worker, in order of arrival. Change jobs and running only while holding lock."""
    def __init__(self):
        self.jobs=[]
        self.running=None
        self.stop=False
        self.trigger=threading.Event()

    def add(self,job):
        # Een nieuwe opdracht van dezelfde soort vervangt de vorige. / A new job of the same kind replaces the last one.
        self.jobs=[j for j in self.jobs if j['action']!=job['action']]+[job]
        self.trigger.set()

    def names(self):
        """Running and waiting jobs that somebody asked for, or that make a set."""
        running=self.running
        return [j.get('action') for j in ([running] if running is not None else [])+self.jobs if j.get('action') not in BACKGROUND]

# Foto's en collages lopen los van de tv, zodat een lange upload niets ophoudt.
# Photos and collages run apart from the TV, so a long upload holds up nothing.
making,sending=Lane(),Lane()
BACKGROUND=('count','queue','poll')
# Opdrachten die bepalen welke reeks er komt. De laatste telt. / Jobs that decide which set is made. The last one counts.
SETS=('make','guest','resume','albums')
# Uitkomst per opdracht, zodat de pagina weet hoe die afliep. / Result per job, so the page knows how it ended.
outcome={}

class Superseded(Exception):
    """A newer request makes the current work pointless."""

def upcoming():
    """The requested set that is still being made or waiting."""
    return next((j for j in (*reversed(making.jobs),making.running or {}) if j.get('action') in SETS),{})

def order(job):
    """Hand a job to the right worker. Call this while holding lock."""
    outcome.pop(job['action'],None)
    if job['action'] in TV_ACTIONS:return sending.add(job)
    if job['action'] in SETS:
        current=making.running or {}
        # Nieuwe foto's naar de tv sturen blijft staan als opdracht. / A requested TV sync is still carried out.
        if any(j.get('action')=='sync' or j.get('push') for j in [current,*making.jobs]):job['push']=True
        making.jobs=[j for j in making.jobs if j['action'] not in (*SETS,'sync')]
        if making.running is not None and current.get('action') not in ('storage','clean','clear'):making.stop=True
    making.add(job)

state=load(DATA/'state.json',dict(last={},stamp=0,slides=[],note=''))
# Gedeelde albums op naam. De link is geheim en gaat nooit naar de browser. / Named shared albums. Links never reach the browser.
ALBUMS=DATA/'albums.json'
MAX_ALBUMS=30
library={}
# Aantal foto's per album, -1 als ophalen mislukte. / Photos per album, -1 when fetching failed.
counts={}

class Refused(ValueError):
    """The interface explains this reason to the user."""

def load_library():
    library.clear()
    library.update(load(ALBUMS,{}))
    # Neem de enkele link van eerdere versies over. / Adopt the single link of earlier versions.
    old=DATA/'album.key'
    if not old.is_file():return
    key=old.read_text().strip()
    ident=next((i for i,a in library.items() if a['key']==key),None)
    if key and not ident:
        ident=secrets.token_hex(6)
        library[ident]=dict(name='Mijn iCloud-album',key=key)
        save(ALBUMS,library)
    if key:
        stored=load(DATA/'settings.json',{})
        if ident not in stored.get('clouds',[]):
            save(DATA/'settings.json',{**stored,'clouds':[*stored.get('clouds',[]),ident]})
    old.unlink()

def album_name(value,ident=None):
    if not isinstance(value,str):raise Refused('name')
    name=' '.join(value.split())
    if not 1<=len(name)<=60 or not name.isprintable():raise Refused('name')
    if any(a['name'].casefold()==name.casefold() for i,a in library.items() if i!=ident):raise Refused('taken')
    return name

def change_albums(d):
    """Add, rename or remove one album. Returns the follow-up job, if any."""
    global cfg
    action,ident=d['action'],d.get('id')
    changed=library.copy()
    if action=='albumAdd':
        if len(library)>=MAX_ALBUMS:raise Refused('full')
        name=album_name(d.get('name'))
        try:key=icloud.token(d['link'])
        except Exception:raise Refused('link')
        if any(a['key']==key for a in library.values()):raise Refused('known')
        ident=secrets.token_hex(6)
        changed[ident]=dict(name=name,key=key)
    else:
        require(isinstance(ident,str) and ident in library)
        if action=='albumRename':changed[ident]=dict(library[ident],name=album_name(d.get('name'),ident))
        else:del changed[ident]
    save(ALBUMS,changed)
    library.clear();library.update(changed)
    if action=='albumAdd':return dict(action='count')
    if action=='albumRemove':
        counts.pop(ident,None)
        soon=upcoming().get('action')
        if ident in cfg['clouds']:
            cfg=shared_out({**cfg,'clouds':[i for i in cfg['clouds'] if i!=ident]})
            save(DATA/'settings.json',cfg)
            # Haal de foto's ook uit de reeks. / Take its photos out of the slideshow too.
            if cfg['source']=='icloud' and soon=='resume':return dict(action='resume',ids=[])
            if cfg['source']=='icloud' and soon!='guest' and not state.get('guest'):return dict(action='albums')

def shared_out(values):
    """Give every chosen album a percentage. Without one for each, they share equally."""
    clouds,mix=values['clouds'],values['mix']
    known=all(i in mix for i in clouds)
    return {**values,'mix':spread({i:mix[i] if known else 1 for i in clouds}) if clouds else {}}

def album_hint():
    return 'Kies een gedeeld album en sla de instellingen op.' if library else 'Voeg een gedeeld album toe.'

def count_albums(skip=()):
    for ident,album in list(library.items()):
        if ident not in skip and counts.get(ident,-1)<0:
            step('count',name=album['name'])
            try:counts[ident]=len(icloud.listing(album['key'],'cloud'))
            except Exception:counts[ident]=-1

def cloud_photos(shares):
    """Combine albums. A photo that is in several albums counts once."""
    lists={};failed=[]
    # Een album kan intussen gewijzigd of verwijderd worden. / An album may be renamed or removed meanwhile.
    albums=library.copy()
    shares={i:n for i,n in shares.items() if i in albums}
    for number,ident in enumerate(shares,1):
        step('album',number,len(shares),albums[ident]['name'])
        try:lists[ident]=icloud.listing(albums[ident]['key'],'cloud')
        except Exception:
            counts[ident]=-1
            failed.append(albums[ident]['name'])
            continue
        counts[ident]=len(lists[ident])
    photos={}
    # Een gedeelde foto hoort bij het album dat hem het hardst nodig heeft voor zijn deel. Anders houdt een
    # reis naast 'Alle reizen' niets over. / A photo in several albums goes to the one that needs it most.
    for ident in sorted(lists,key=lambda i:len(lists[i])/shares[i]):
        for photo in lists[ident]:
            first=photos.setdefault(photo['same'],dict(photo,group=ident,twins=[]))
            if first['id']!=photo['id']:first['twins'].append(photo['id'])
    return list(photos.values()),failed

def read_settings():
    first_source='icloud' if os.getenv('FRAME_DEFAULT_SOURCE')=='icloud' else 'nas'
    stored=load(DATA/'settings.json',{})
    values={**DEFAULT,'source':first_source,**{k:v for k,v in stored.items() if k in DEFAULT}}
    values['clouds']=[i for i in library if i in values['clouds']]
    return shared_out(values)

load_library()
cfg=read_settings()
status=dict(step=None,tvStep=None,message='',total=0,bad=0,albums=[])

def step(key,number=0,total=0,name=''):
    """Tell the interface what is being done with the photos now. The texts are in stepTexts in index.html."""
    if making.stop:raise Superseded()
    status['step']=dict(key=key,number=number,total=total,name=name,at=time.monotonic())

def tv_step(key,number=0,total=0,name=''):
    """The same for the TV, which may be busy at the same time."""
    status['tvStep']=dict(key=key,number=number,total=total,name=name,at=time.monotonic())
tv.report=tv_step

def public_step(which):
    """The current step and how many seconds ago it last moved."""
    now=status[which]
    if now:return dict({k:v for k,v in now.items() if k!='at'},age=int(time.monotonic()-now['at']))

guest_key=DATA/'guest-album.key'
thumb_slots=threading.BoundedSemaphore(2)

def original(photo):
    """The bytes of a photo from the source, without storing a download."""
    if 'kind' in photo:
        with thumb_slots:
            file=storage.cached(photo)
            return file.read_bytes() if file else icloud.download(photo)
    file=photo['path']
    if file.is_symlink() or hashlib.sha256(raw:=file.read_bytes()).hexdigest()!=photo['id']:raise ValueError()
    return raw

# Proefcollage voor de lay-outkeuze. Die raakt de reeks, de wachtrij en de tv niet, en niets komt op schijf.
# Sample collage for choosing a layout. It never touches the set, the queue or the TV, and nothing is written to disk.
SAMPLE_WIDTH=1280
# Eén tegelijk, zodat proberen de NAS niet belast. / One at a time, so trying things out does not strain the NAS.
sampling=threading.Lock()
# Verkleinde foto's van de laatste voorbeelden. / Reduced photos of the latest samples.
reduced={}

def reduce(photo):
    """A small copy in memory, so the next layout shows the same photos at once."""
    small=reduced.pop(photo['id'],None)
    if small is None:
        with Image.open(io.BytesIO(original(photo))) as im:
            im.draft('RGB',(SAMPLE_WIDTH,SAMPLE_WIDTH))
            im.thumbnail((SAMPLE_WIDTH,SAMPLE_WIDTH))
            pic=designs.upright(im)
        small=dict(id=photo['id'],date=photo['date'],ratio=pic.width/pic.height,raw=render_bytes(pic,90))
    reduced[photo['id']]=small
    while len(reduced)>18:del reduced[next(iter(reduced))]
    return dict(id=small['id'],date=small['date'],ratio=small['ratio'],path=io.BytesIO(small['raw']))

def sample_choice(query):
    """Settings that shape a collage, from the address. turn selects the photos."""
    q={k:v[0] for k,v in parse_qs(query).items()}
    c=dict(layout=q['layout'],style=q['style'],season=q['season']=='1',fit=q['fit']=='1',gap=int(q['gap']),counts=[int(q['count'])])
    turn=int(q['turn'])
    require(c['layout'] in LAYOUTS and c['style'] in COLORS and 0<=c['gap']<=120 and 1<=c['counts'][0]<=6 and 0<=turn<10**9)
    return c,turn

def sample(c,turn):
    """One collage with photos from the source. The same turn gives the same photos in every layout."""
    with sampling:
        photos=list(catalog.values())
        saved=load(storage.INDEX,{})
        def order(p):
            # Wat al gedownload is gaat voor, dat scheelt wachten. / Downloaded photos first, which saves waiting.
            absent='kind' in p and p['id']+'.cache' not in saved.get(p['kind'],{})
            return absent,hashlib.sha256(f'{turn} {p["id"]}'.encode()).digest()
        photos.sort(key=order)
        rng=random.Random(turn)
        top=min(c['counts'][0],len(photos))
        n=rng.randint(3,top) if top>3 else top
        group=[]
        for photo in photos[:n+6]:
            if len(group)==n:break
            try:group.append(reduce(photo))
            except Exception as e:log_error(e)
        if not group:return None
        plan,_=choose(dict(c,counts=[len(group)],_queue=Queue(group)),{})
        names=list(designs.DESIGNS)
        layout=names[turn%len(names)] if c['layout']=='Afwisselend' else c['layout']
        return render_bytes(paint(plan,palette(c)[0],c,SAMPLE_WIDTH,layout,turn),86)

def log_error(e):
    # Alleen soort en plek, geen links of bestandsnamen. / Type and location only, never links or file names.
    spot=' < '.join(f'{Path(f.filename).name}:{f.lineno}' for f in reversed(traceback.extract_tb(e.__traceback__)))
    print(f'{type(e).__name__} {spot}',flush=True)

def glance(im):
    """A tiny version of a photo, to recognise the same photo in another album."""
    im.draft('RGB',(256,256))
    im.thumbnail((256,256))
    return ImageOps.exif_transpose(im).convert('RGB').resize((10,10),Image.Resampling.BOX).tobytes().hex()

def alike(a,b):
    # Apple kan dezelfde foto per album anders opslaan. Alleen (bijna) gelijke beelden van dezelfde dag tellen.
    # Apple may store one photo differently per album. Only near-identical images of the same day match.
    if a['group']==b['group'] or a['date']!=b['date'] or abs(a['ratio']/b['ratio']-1)>=.02:return False
    x,y=bytes.fromhex(a['look']),bytes.fromhex(b['look'])
    return sum(abs(i-j) for i,j in zip(x,y))<4*len(x)

# Zoveel mislukte downloads na elkaar stoppen de reeks. / This many failed downloads in a row stop the set.
LOST=5

def prepare(group,run,number):
    """Download and measure photos. With several albums, also drop photos that another album already brought in."""
    keep=set()
    met=run['met'] if 'mix' in run['c'] else None
    def download(photo):
        step('download',number,run['c']['amount'])
        return icloud.download(photo)
    for photo in group.copy():
        try:path=storage.materialize(photo,keep,download)
        except icloud.Unreadable as e:
            # Komt er niets meer binnen, dan ligt het aan de verbinding en niet aan één foto.
            # When nothing arrives any more, the connection is at fault and not a single photo.
            run['lost']=run.get('lost',0)+1 if isinstance(e,icloud.Unavailable) else 0
            if run['lost']>=LOST:raise
            print(f'Foto overgeslagen / Photo skipped: {e}',flush=True)
            run['broken'].add(photo['id'])
            group.remove(photo)
            continue
        run['lost']=0
        with Image.open(path) as im:
            w,h=im.size
            if im.getexif().get(274) in (5,6,7,8):w,h=h,w
            photo.update(path=path,ratio=w/h)
            if met is None or photo['id'] in met:continue
            seen=dict(group=photo['group'],date=photo['date'],ratio=w/h,look=glance(im))
        first=next((ident for ident,other in met.items() if alike(other,seen)),None)
        if first:
            run['twins'].setdefault(first,[]).extend([photo['id'],*photo['twins']])
            group.remove(photo)
        else:met[photo['id']]=seen

def render_bytes(pic,quality):
    buf=io.BytesIO()
    pic.save(buf,'JPEG',quality=quality,subsampling=2,optimize=quality>90)
    return buf.getvalue()

def verify_slide(path,old):
    if path.is_symlink():raise ValueError('link')
    if not path.exists():return
    if not old or not path.is_file() or path.stat().st_nlink!=1:raise ValueError('foreign file')
    digest=old.get('previewHash' if path.parent==DATA else 'fileHash')
    if digest:
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('changed file')
    else:
        # Legacy slides registered by the prior generator.
        with Image.open(path) as im:
            if im.format!='JPEG' or im.size!=((1104,621) if path.parent==DATA else (3840,2160)):
                raise ValueError('unexpected image')


def shown_before():
    ages=state.get('ages',{}).copy()
    # Eerdere versies hielden de getoonde foto's apart bij. / Earlier versions kept shown photos in a second list.
    for ident,turn in state.get('history',{}).items():ages.setdefault(ident,turn+1)
    return ages

def shown_after(run):
    """Mark the photos of this set as shown, including their copies in other albums."""
    ages=shown_before();now=time.time()
    for ident in run['used']:
        for i in (ident,*run.get('twins',{}).get(ident,())):ages[i]=now
    return ages

# Wat eerder in elke bron stond en wat er sindsdien bij kwam. / What each source held before and what was added since.
ARRIVALS=DATA/'arrivals.json'
arrivals=load(ARRIVALS,dict(known={},new=[]))

def mark(photo):
    # Apple's kenmerk is in elk album gelijk, het foto-ID niet. / Apple's checksum is the same in every album, the photo id is not.
    return photo.get('same') or photo['id']

def note_arrivals(photos,sources):
    """Remember which photos were added to a source. A source that is new itself only sets the starting point."""
    global arrivals
    known={k:set(v) for k,v in arrivals['known'].items()}
    before=set().union(*known.values())
    shown=shown_before()
    new=set(arrivals['new'])-{mark(p) for p in photos if p['id'] in shown}
    found={k:set() for k in sources}
    for photo in photos:
        source=photo.get('group',sources[0])
        found[source].add(mark(photo))
        if source in known and mark(photo) not in before:new.add(mark(photo))
    for source,marks in found.items():known[source]=known.get(source,set())|marks
    updated=dict(known={k:sorted(v) for k,v in known.items()},new=sorted(new))
    if updated!=arrivals:
        save(ARRIVALS,updated)
        arrivals=updated

def newcomers(photos):
    """Added photos that were not in a slideshow yet."""
    new=set(arrivals['new']);shown=shown_before()
    return {p['id'] for p in photos if mark(p) in new and p['id'] not in shown}

def begin_run(photos,c,month,guest=False):
    """Everything needed to make a set, one collage at a time."""
    c=c.copy()
    last=state['last']
    if guest:
        c['_queue']=Queue(photos)
        last={}
    else:
        season=month if c['seasonal'] else None
        new=newcomers(photos)
        c['_queue']=Queue(season_order(photos,shown_before(),season,new),c.get('mix'),quarter(month) if season else None,new)
    color,note=palette(c)
    # met: foto's die al bekeken zijn, twins: dezelfde foto in een ander album, mixed: aantal per album.
    # met: photos already looked at, twins: the same photo in another album, mixed: number per album.
    return dict(c=c,last=last,color=color,note=note,scene=None,used=set(),broken=set(),slides=[],met={},twins={},mixed={})

def finished(run):
    return len(run['slides'])>=run['c']['amount'] or not run['c']['_queue']

def next_slide(run,photos,batch,place):
    """Make one collage and stage it. place gives the final paths of the image and its preview."""
    c=run['c']
    number=len(run['slides'])+1
    if 'kind' in photos[0]:c['_prepare']=lambda group:prepare(group,run,number)
    def making():
        if place is waiting_place:step('queue',number,c['amount'])
        else:step('collage',number,c['amount'])
    while not finished(run):
        making()
        changed=0
        if run['scene']:
            changed=swap(c,run['scene'],run['last'])
            if not changed:
                run['scene']=None
                continue
        else:
            plan,run['last']=choose(c,run['last'])
            if not plan:continue
            group=[p for p,_ in plan]
            run['scene']=dict(photos=group,boxes=[b for _,b in plan],slots=[p['ratio'] for p in group],
                              left=set(range(len(group))),layout=pick_layout(c),seed=random.getrandbits(32))
        # Zelfde plekken en zelfde toeval, dus alleen de nieuwe foto's vallen op.
        # Same places and same randomness, so only the new photos stand out.
        scene=run['scene']
        plan=[(dict(p,ratio=slot,shape=p['ratio']),box) for p,slot,box in zip(scene['photos'],scene['slots'],scene['boxes'])]
        making()
        pic=paint(plan,run['color'],c,layout=scene['layout'],seed=scene['seed'])
        if not c['gradual']:run['scene']=None
        image,small=place(number)
        raw=render_bytes(pic,91)
        batch.add(image,raw)
        pic.thumbnail((1104,621))
        preview=render_bytes(pic,86)
        batch.add(small,preview)
        run['slides'].append(dict(file=f'frame-{number:03}.jpg',n=len(plan),**(dict(changed=changed) if changed else {}),
                                  fileHash=hashlib.sha256(raw).hexdigest(),previewHash=hashlib.sha256(preview).hexdigest()))
        for photo in scene['photos']:
            if photo['id'] in run['used']:continue
            run['used'].add(photo['id'])
            if 'mix' in c:
                run['mixed'][photo['group']]=run['mixed'].get(photo['group'],0)+1
                if photo['twins']:run['twins'].setdefault(photo['id'],[]).extend(photo['twins'])
        return

def publish(slides,batch,moves,values,arrived=()):
    """Replace the current set in one go. moves holds (staged file, final path) for every image."""
    global state
    previous={slide['file']:slide for slide in state['slides']}
    for _,path in moves:
        if path not in arrived:verify_slide(path,previous.get(path.name))
    obsolete=[]
    for old in state['slides'][len(slides):]:
        if re.fullmatch(r'frame-[0-9]{3}\.jpg',old['file']):
            for root in (OUT,DATA):
                path=root/old['file']
                verify_slide(path,old)
                obsolete.append(path)
    newer=dict(values,stamp=time.time(),slides=slides)
    batch.add(DATA/'state.json',json.dumps(newer).encode())
    storage.guard(DATA)
    storage.guard(OUT)
    with publishing:
        for tmp,path in moves:
            if path not in arrived:tmp.replace(path)
        for tmp,path in batch.items:
            if (tmp,path) not in moves:tmp.replace(path)
        for path in obsolete:path.unlink(missing_ok=True)
        state=newer

# De volgende reeks komt ruim van tevoren klaar te staan, één collage tegelijk met rust ertussen.
# The next set is prepared well ahead, one collage at a time with a rest in between.
QUEUE=storage.QUEUE
REST=20
# Een wachtrij van een oudere versie wordt opnieuw gemaakt. / A queue from an older version is started again.
QUEUE_FORMAT=3
queue=load(QUEUE,None)
# Pas na een geslaagde controle van de bron. / Only after the source was checked successfully.
queue_ready=False

def waiting_place(number):
    # Zelfde schijf als het eindbeeld, zodat klaarzetten en wisselen los van elkaar staan.
    # Same volume as the final image, so the changeover only renames files.
    return OUT/f'.next-{number:03}',DATA/f'.next-{number:03}'

def waiting_files():
    """Each prepared image with its final path and digest."""
    for number,slide in enumerate(queue['run']['slides'],1):
        for path,root,key in zip(waiting_place(number),(OUT,DATA),('fileHash','previewHash')):
            yield path,root/slide['file'],slide[key]

def drop_queue():
    global queue
    if queue:
        for path,_,digest in waiting_files():
            if storage.intact(path,digest):path.unlink()
    queue=None
    QUEUE.unlink(missing_ok=True)

def pack_run(run):
    c={k:v for k,v in run['c'].items() if k!='_prepare'}
    c['_queue']=c['_queue'].pack()
    scene=run['scene'] and dict(run['scene'],photos=[p['id'] for p in run['scene']['photos']],left=sorted(run['scene']['left']))
    return dict(run,c=c,scene=scene,used=sorted(run['used']),broken=sorted(run['broken']))

def unpack_run(saved):
    run=json.loads(json.dumps(saved))
    run['c']['_queue']=Queue.unpack(run['c']['_queue'],catalog,run['c'].get('mix'))
    if run['scene']:run['scene'].update(photos=[catalog[i] for i in run['scene']['photos']],left=set(run['scene']['left']))
    run.update(used=set(run['used']),broken=set(run['broken']))
    return run

def plan_queue(photos,c,month,signature,rest,changed):
    """Keep the prepared collages when they still fit the source and settings, otherwise start over."""
    global queue,queue_ready
    # Komen er tijdens het inhalen weer foto's bij, dan gaan die mee in de reeks daarna.
    # Photos added while catching up join the set after this one.
    keep=(queue and queue['base']==state['stamp'] and queue['rest']==rest and
          (queue['signature']==signature or queue['changed'] and set(queue['ids'])<={p['id'] for p in photos}))
    if not keep:
        drop_queue()
        queue=dict(base=state['stamp'],signature=signature,rest=rest,changed=changed,done=False,at=time.time(),
                   ids=[p['id'] for p in photos],run=pack_run(begin_run(photos,c,month)))
        save(QUEUE,queue)
    queue_ready=True

def fill_queue():
    """Make the next collage of the coming set."""
    global queue,queue_ready
    if not queue or queue['done'] or not queue_ready:return
    # Mislukt het, probeer dan pas na de volgende controle weer. / After a failure, retry only after the next check.
    queue_ready=False
    photos=[catalog[i] for i in queue['ids']]
    run=unpack_run(queue['run'])
    storage.check_paths()
    storage.guard(DATA)
    storage.guard(OUT)
    batch=storage.Batch()
    try:
        next_slide(run,photos,batch,waiting_place)
        matching=sum(p['id'] in run['used'] and bool(p['date']) and quarter(int(p['date'][5:7]))==queue['rest'][1] for p in photos)
        filled=dict(queue,at=time.time(),done=finished(run),inSeason=matching,run=pack_run(run))
        for tmp,path in batch.items:tmp.replace(path)
        save(QUEUE,filled)
    finally:batch.close()
    queue=filled
    queue_ready=True

def set_due():
    return time.time()-state['stamp']>=3600*cfg['hours']

def queue_delay():
    """Seconds until the next collage may be made, None when there is nothing to prepare."""
    if not queue or queue['done'] or not queue_ready:return None
    pause=REST
    if not queue['changed']:
        # Halverwege de looptijd staat alles klaar. / Everything is ready halfway through the current set.
        left=queue['run']['c']['amount']-len(queue['run']['slides'])
        pause=max(REST,(state['stamp']+1800*cfg['hours']-queue['at'])/max(1,left))
    return min(pause,max(0,queue['at']+pause-time.time()))

def queue_due():
    delay=queue_delay()
    return delay is not None and delay<.5

def queue_progress():
    prepared=queue
    if not prepared or state.get('guest'):return None
    return dict(ready=len(prepared['run']['slides']),total=prepared['run']['c']['amount'],done=prepared['done'])

def use_queue():
    """Show the prepared set. Returns False when it is incomplete or its files were changed."""
    if not queue or not queue['done'] or queue['base']!=state['stamp']:return False
    slides=queue['run']['slides']
    moves=[];arrived=set()
    for path,target,digest in waiting_files():
        # Na een onderbroken wissel staat een deel al op zijn plek. / After an interrupted changeover some files are in place already.
        if storage.intact(target,digest):arrived.add(target)
        elif not storage.intact(path,digest):
            drop_queue()
            return False
        moves.append((path,target))
    if not slides:
        drop_queue()
        return False
    run=queue['run']
    batch=storage.Batch()
    try:
        publish(slides,batch,moves,dict(guestCloud=False,guestAll=False,guest=[],guestMax=1,ages=shown_after(run),inSeason=queue['inSeason'],
                mixed=run.get('mixed',{}),last=run['last'],note=run['note'],signature=queue['signature'],used=len(run['used'])),arrived)
    finally:batch.close()
    drop_queue()
    return True

def refresh(force=False,selection=None,guest_max=None,album_key=None,calm=False):
    """calm: the periodic check. It never makes a whole set at once while there is still one to show."""
    global catalog,queue_ready
    queue_ready=False
    storage.check_paths()
    storage.guard(DATA)
    storage.guard(OUT)
    if selection is None:
        selection=[] if state.get('guestAll') else state.get('guest',[])
        guest_max=state.get('guestMax',1)
        if state.get('guestCloud'):album_key=guest_key.read_text()
    guest_cloud=bool(album_key)
    whole_album=guest_cloud and not selection
    guest_max=(guest_max or 1) if selection or guest_cloud else 1
    c=cfg.copy()
    clouds,mix=c.pop('clouds'),c.pop('mix')
    failed=[]
    if guest_cloud or c['source']=='icloud':
        if not guest_cloud and not clouds:
            catalog={}
            status.update(message=album_hint(),cloud='Nog geen album gekozen',total=0)
            return
        status.update(cloud='Bezig met verbinden')
        try:
            if guest_cloud:
                step('guestAlbum')
                photos=icloud.listing(album_key,'guest')
            else:
                photos,failed=cloud_photos(mix)
                # Bij één album valt er niets te verdelen. / A single album leaves nothing to divide.
                if len(clouds)>1 and not selection:c['mix']=mix
                if not photos:raise ValueError('no album available')
        except Superseded:raise
        except Exception:
            catalog={}
            # Wat al klaarstaat heeft het album niet nodig. / A prepared set does not need the album.
            if calm and not guest_cloud and set_due():use_queue()
            status.update(cloud='Album leeg of niet bereikbaar',message='Controleer de openbare link. De vorige reeks blijft staan.',total=0)
            return
        bad=0
        albums=status['albums']
        status['cloud']=f'{len(photos)} foto’s'
        if failed and state['slides'] and not force and (not set_due() or calm and use_queue()):
            catalog={p['id']:p for p in photos}
            # Een storing bij Apple of Google mag de reeks niet halveren. / A hiccup at Apple or Google must not halve the slideshow.
            status.update(message=f'Album niet bereikbaar: {", ".join(failed)}. De vorige reeks blijft staan.',total=len(photos))
            return
    else:
        status['cloud']=''
        step('scan')
        photos,albums,bad=scan(c['album'],cache_fits=storage.cache_fits,report=lambda number:step('scan',number))
    catalog={p["id"]:p for p in photos}
    month=datetime.now().month
    q=quarter(month)
    matching={p['id'] for p in photos if p['date'] and quarter(int(p['date'][5:7]))==q}
    status.update(matched=len(matching),seasonName=['Winter','Lente','Zomer','Herfst'][q])
    status.update(total=len(photos),albums=albums,bad=bad)
    if not photos:
        status['message']='Geen leesbare foto’s in deze selectie. Bestaande collages blijven staan.'
        return
    if not guest_cloud:
        note_arrivals(photos,list(dict.fromkeys(p['group'] for p in photos)|dict.fromkeys(i for i in clouds if counts.get(i,-1)>=0))
                      if c['source']=='icloud' else ['nas:'+c['album']])
    if whole_album:
        # Keep the newest photos when the album exceeds the guest limit.
        selection=[p['id'] for p in sorted(photos,key=lambda p:(p['date'],p['id']),reverse=True)[:60]]
    if selection:
        if not all(key in catalog for key in selection):
            status['message']='Een gekozen foto ontbreekt. Kies opnieuw of hervat de normale reeks.'
            return
        photos=[catalog[key] for key in selection]
        c.update(counts=[guest_max],amount=len(photos),seasonal=False,guest=selection)
    rest=[c,q,month if c['seasonal'] or c['season'] else 0,QUEUE_FORMAT]
    signature=hashlib.sha256(json.dumps([sorted((p['id'],p['date']) for p in photos),c,rest[2]],sort_keys=True).encode()).hexdigest()
    current=state.get('signature')==signature
    if not force and state['slides'] and all((OUT/s['file']).exists() for s in state['slides']):
        if selection:
            if current:
                status['message']=''
                return
        elif current or calm:
            status['message']=''
            plan_queue(photos,c,month,signature,rest,not current)
            if not current or set_due():
                if use_queue():
                    # Begin meteen rustig aan de reeks daarna. / Start calmly on the set after this one.
                    plan_queue(photos,c,month,signature,rest,state['signature']!=signature)
                elif not queue:plan_queue(photos,c,month,signature,rest,not current)
            return
    # Een nieuwe reeks op verzoek vervangt ook wat al klaarstond. / A set made on request replaces the prepared one too.
    drop_queue()
    run=begin_run(photos,c,month,bool(selection))
    batch=storage.Batch()
    try:
        while not finished(run):
            count_between()
            next_slide(run,photos,batch,lambda number:(OUT/f'frame-{number:03}.jpg',DATA/f'frame-{number:03}.jpg'))
            status['bad']=bad+len(run['broken'])
        slides,used=run['slides'],run['used']
        if not slides:
            status['message']='Geen leesbare foto’s in deze selectie. Bestaande collages blijven staan.'
            return
        ages,last=(shown_before(),state['last']) if selection else (shown_after(run),run['last'])
        step('save')
        moves=batch.items.copy()
        if guest_cloud and (not guest_key.exists() or guest_key.read_text()!=album_key):
            batch.add(guest_key,album_key.encode())
        was_guest=state.get('guestCloud')
        publish(slides,batch,moves,dict(guestCloud=guest_cloud,guestAll=whole_album,guest=selection,guestMax=guest_max,
                ages=ages,inSeason=len(matching & used),mixed=run['mixed'],last=last,note=run['note'],signature=signature,used=len(used)))
    finally:batch.close()
    if not guest_cloud:guest_key.unlink(missing_ok=True)
    if storage.options['clearGuest']:
        if guest_cloud:storage.clean('guest',album=photos[0]['album'])
        elif was_guest:storage.clean('guest',clear=True)
    status['message']=''
    if not selection:plan_queue(photos,c,month,signature,rest,False)

def count_between():
    """Count a newly added album right away instead of after the whole set."""
    with lock:
        waiting=[j for j in making.jobs if j['action']=='count']
        for job in waiting:making.jobs.remove(job)
    if waiting:count_albums()

def run_job(job):
    action=job.get('action')
    if action in ('storage','clean','clear'):
        step('clean')
        if action=='storage':storage.configure(job['options'])
        status['removed']=storage.maintain(manual=action!='storage',clear=action=='clear')
        outcome[action]=action
        return
    if action in TV_ACTIONS:
        operate_tv(action,job)
        return
    if action=='count':
        count_albums()
        if cfg['source']=='icloud' and not cfg['clouds'] and not state.get('guest'):status['message']=album_hint()
        return
    if action=='queue':
        fill_queue()
        return
    step('clean')
    storage.maintain()
    refresh(action in ('make','guest','resume'),job.get('ids'),job.get('guestMax'),job.get('albumKey'),calm=not action)
    if action and not status['message']:
        outcome[action]='local'
        if tv.config and (action=='sync' or job.get('push') or tv.config['automatic']):
            with lock:sending.add(dict(action='sync'))
    count_albums(skip=cfg['clouds'] if cfg['source']=='icloud' and not state.get('guest') else ())

def operate_tv(action,job):
    slides=state['slides']
    # Tussen twee uploads gaat een nieuwe opdracht voor, en een nieuwere reeks ook.
    # Between two uploads a new command goes first, and so does a newer set.
    tv.pause=lambda:bool(sending.jobs) or state['slides'] is not slides
    again=False
    try:tv.run(action,slides,job)
    except frame_tv.Paused:again=True
    except Exception as e:
        # Vervangt een nieuwe reeks net de bestanden, dan is dit geen storing. / Not a fault when a new set is just replacing the files.
        with publishing:again=action in ('sync','show','poll') and state['slides'] is not slides
        if not again:
            # Een tv die uitstaat is geen storing. / A TV that is off is not a fault.
            if action!='poll' or tv.progress:log_error(e)
            tv.mode='unknown'
            if action!='poll' or tv.progress:tv.notice='failed'
    finally:tv.progress=''
    if not again:
        # Een hervatte upload mag deze melding niet overschrijven. / A resumed upload must not overwrite this message.
        if action not in ('sync','poll'):outcome[action]=tv.notice
        return
    if action=='poll':tv.next_sync=0
    else:
        with lock:
            # Ga verder waar de upload was. / Continue where the upload was.
            waiting={j['action'] for j in sending.jobs}
            if 'show' not in waiting and (action=='show' or 'sync' not in waiting):
                # Tonen stuurt de reeks ook mee. / Showing sends the set as well.
                sending.jobs=[j for j in sending.jobs if j['action']!='sync']
                sending.add(dict(job,action=action,again=True))

def make_sets():
    """Background worker for photos, collages and storage."""
    next_check=0
    while True:
        with lock:
            making.stop=False
            if making.jobs:job=making.jobs.pop(0)
            elif time.monotonic()>=next_check:job={}
            else:job=dict(action='queue') if queue_due() else None
            making.running=job
            # Wachten er nog opdrachten, dan gaat de werker straks meteen door. / With more jobs waiting, the worker carries on at once.
            if not making.jobs:making.trigger.clear()
        if job is not None:
            action=job.get('action')
            try:run_job(job)
            except Superseded:pass
            except storage.Full:
                outcome[action]='full'
                status['message']='Opslaglimiet bereikt. De vorige reeks blijft staan.'
            except Exception as e:
                log_error(e)
                hint='Controleer fotomappen en schrijfrechten.' if isinstance(e,PermissionError) else 'Details staan in het Docker-logboek.'
                status['message']='Verwerking mislukt. '+hint+' '+type(e).__name__
            with lock:
                making.running=None
                status['step']=None
            if action not in ('storage','clean','clear','count','queue'):next_check=time.monotonic()+900
            if action=='queue' and queue and queue['done'] and (queue['changed'] or set_due()):
                # Hier werd op gewacht, dus toon de reeks meteen. / This set was awaited, so show it right away.
                next_check=0
        deadline=max(0,next_check-time.monotonic())
        delay=queue_delay()
        making.trigger.wait(deadline if delay is None else min(deadline,delay))

def serve_tv():
    """Background worker for everything on the TV."""
    next_look=0
    while True:
        with lock:
            if sending.jobs:job=sending.jobs.pop(0)
            else:job=dict(action='poll') if tv.config and time.monotonic()>=next_look else None
            sending.running=job
            # Wachten er nog opdrachten, dan gaat de werker straks meteen door. / With more jobs waiting, the worker carries on at once.
            if not sending.jobs:sending.trigger.clear()
        if job is not None:
            operate_tv(job['action'],job)
            with lock:
                sending.running=None
                status['tvStep']=None
            next_look=time.monotonic()+tv.wait()
        sending.trigger.wait(max(0,next_look-time.monotonic()) if tv.config else None)

def activity():
    """What runs and waits, for the interface."""
    with lock:
        photos,screen=making.names(),sending.names()
        waiting=[j['action'] for j in making.jobs if j['action'] not in BACKGROUND]
        waiting+=['tvSync' if j['action']=='sync' else j['action'] for j in sending.jobs]
        return dict(busy=bool(photos),tvBusy=bool(screen),jobs=photos,tvJobs=screen,waiting=waiting,outcome=outcome.copy(),
                    **{**status,'step':public_step('step'),'tvStep':public_step('tvStep')})

def require(condition):
    if not condition:raise ValueError()

def validate(d):
    require(d['source'] in ('nas','icloud'))
    require(set(d)==set(DEFAULT))
    require(d['style'] in COLORS and d['album'] in ['']+status['albums'])
    require(isinstance(d['counts'],list) and 1<=len(d['counts'])<=6 and all(type(i)==int and 1<=i<=6 for i in d['counts']))
    require(d['layout'] in LAYOUTS)
    require(isinstance(d['clouds'],list) and all(isinstance(i,str) and i in library for i in d['clouds']) and len(set(d['clouds']))==len(d['clouds']))
    # Elk gekozen album heeft een deel, samen 100 procent. / Every chosen album has a share, 100 percent in total.
    require(isinstance(d['mix'],dict) and set(d['mix'])==set(d['clouds']) and all(type(v)==int and v>0 for v in d['mix'].values()))
    require(sum(d['mix'].values())==(100 if d['clouds'] else 0))
    for k in ('fit','season','seasonal','gradual'):require(type(d[k])==bool)
    for k,m,M in [('gap',0,120),('amount',1,60),('hours',1,168)]:require(type(d[k])==int and m<=d[k]<=M)

# Zonder aanmelding bereikbaar, bevat geen eigen gegevens. / Served without sign-in, contains no private data.
PUBLIC={
    '/app.webmanifest':'application/manifest+json',
    '/sw.js':'text/javascript; charset=utf-8',
    '/icon-192.png':'image/png',
    '/icon-512.png':'image/png',
}

class App(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def respond(self,body=b'',kind='text/plain',code=200,headers=()):
        self.send_response(code)
        for name,value in headers:self.send_header(name,value)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def auth(self):
        return sessions.valid(self.headers.get('Cookie',''))
    def cookie(self,clear=False):
        # Een HTTPS-proxy meldt zich via deze header. / Set by an HTTPS reverse proxy.
        return 'Set-Cookie',sessions.cookie(self.headers.get('X-Forwarded-Proto')=='https',clear)
    def go(self,path,*headers):
        self.respond(code=303,headers=[('Location',path),*headers])
    def login(self):
        try:
            size=int(self.headers['Content-Length'])
            require(0<size<4096)
            given=parse_qs(self.rfile.read(size).decode())['password'][0]
        except Exception:return self.go('/login?error=wrong')
        result=sessions.attempt(self.client_address[0],given)
        if result=='ok':return self.go('/',self.cookie())
        self.go('/login?error='+result)
    def do_GET(self):
        if self.path=='/health' and self.client_address[0]=='127.0.0.1' and all(t.is_alive() for t in workers):
            return self.respond(b'ok')
        path=urlsplit(self.path).path
        if path in PUBLIC:return self.respond(Path(path[1:]).read_bytes(),PUBLIC[path])
        if path=='/login':
            if self.auth():return self.go('/')
            return self.respond(Path('login.html').read_bytes(),'text/html; charset=utf-8')
        if not self.auth():return self.go('/login') if path=='/' else self.respond(code=401)
        # Elk bezoek verlengt de aanmelding. / Every visit renews the sign-in.
        if path=='/':return self.respond(Path('index.html').read_bytes(),'text/html; charset=utf-8',headers=[self.cookie()])
        if path=='/storage':return self.respond(json.dumps(storage.report()).encode(),'application/json')
        if path=='/photos':
            return self.respond(json.dumps([[k,p['name'] if 'kind' in p else p['path'].name] for k,p in catalog.items()]).encode(),'application/json')
        if path.startswith('/thumb/'):
            photo=catalog.get(path[7:])
            if not photo:return self.respond(code=404)
            try:
                with Image.open(io.BytesIO(original(photo))) as im:
                    im.thumbnail((260,260))
                    buf=io.BytesIO()
                    designs.upright(im).save(buf,'JPEG')
                    return self.respond(buf.getvalue(),'image/jpeg')
            except Exception:return self.respond(code=404)
        if path=='/sample':
            try:choice=sample_choice(urlsplit(self.path).query)
            except Exception:return self.respond(code=400)
            try:raw=sample(*choice)
            except Exception as e:
                log_error(e)
                return self.respond(code=500)
            return self.respond(raw,'image/jpeg') if raw else self.respond(code=404)
        if path=='/state':return self.respond(json.dumps(dict(**tv.public(),**activity(),next=queue_progress(),clouds=[dict(id=i,name=a['name'],google=gphotos.is_google(a['key']),photos=counts.get(i)) for i,a in list(library.items())],config=cfg,**{k:v for k,v in state.items() if k not in ('history','last','signature','ages')})).encode(),'application/json')
        if path[1:] in [s['file'] for s in state['slides']]:
            try:return self.respond((DATA/path[1:]).read_bytes(),'image/jpeg')
            except OSError:pass
        self.respond(code=404)
    def do_POST(self):
        global cfg
        if self.path=='/login':return self.login()
        if not self.auth():return self.respond(code=401)
        if self.path=='/logout' and self.headers.get('X-Frame')=='1':
            return self.respond(b'ok',headers=[self.cookie(clear=True)])
        if self.path not in ('/make','/control') or self.headers.get('X-Frame')!='1':return self.respond(code=403)
        try:
            size=int(self.headers['Content-Length'])
            require(0<size<8192)
            d=json.loads(self.rfile.read(size))
        except Exception:return self.respond(code=400)
        with lock:
            try:
                if self.path=='/control':
                    action=d['action']
                    if action in ('albumAdd','albumRename','albumRemove'):
                        job=change_albums(d)
                        if job:order(job)
                        return self.respond(b'ok')
                    require(action in ('sync','guest','resume','storage','clean','clear')+TV_ACTIONS and action!='poll')
                    if action=='show':require(state['slides'])
                    if action in TV_ACTIONS and action not in ('discover','pair'):require(tv.config)
                    job=dict(action=action)
                    if action in ('pair','preferences'):
                        job['options']=frame_tv.settings(d['options'])
                        if action=='preferences':require(job['options']['host']==tv.config['host'])
                    if action=='storage':
                        storage.validate(d['options'])
                        job.update(options=d['options'])
                    if action=='guest':
                        soon=upcoming()
                        link=d.get('link','').strip()
                        ids=d.get('ids',[])
                        require(isinstance(ids,list) and len(ids)<=60 and len(set(ids))==len(ids))
                        if link:
                            require(not ids)
                            job['albumKey']=icloud.token(link)
                        else:
                            require(all(k in catalog for k in ids))
                            # Een visitealbum dat nog wordt klaargezet telt ook. / A guest album still in the making counts too.
                            if soon.get('action')=='guest' and soon.get('albumKey'):job['albumKey']=soon['albumKey']
                            elif soon.get('action')!='guest' and state.get('guestCloud'):job['albumKey']=guest_key.read_text()
                            else:require(ids)
                        maximum=d.get('guestMax',1)
                        require(type(maximum)==int and 1<=maximum<=6)
                        job.update(ids=ids,guestMax=maximum)
                    if action=='resume':job.update(ids=[])
                    if action=='duration':
                        require(d['duration'] in {**frame_tv.INTERVALS,**frame_tv.OWN_INTERVALS})
                        job.update(duration=d['duration'])
                    if action not in TV_ACTIONS:status['message']=''
                    order(job)
                    return self.respond(b'ok')
                require(not state.get('guest'))
                validate(d)
                require(d['source']=='nas' or d['clouds'])
                d['clouds']=[i for i in library if i in d['clouds']]
                d['mix']={i:d['mix'][i] for i in d['clouds']}
            except Refused as e:return self.respond(str(e).encode(),code=400)
            except Exception:return self.respond(code=400)
            save(DATA/'settings.json',d);cfg=d;order(dict(action='make',ids=[]))
        self.respond(b'ok')
def main(listener):
    global workers
    from socketserver import BaseServer
    class LocalHTTP(ThreadingHTTPServer):
        def __init__(self):
            endpoint=(os.getenv('HOST','127.0.0.1'),8080)
            BaseServer.__init__(self,endpoint,App)
            self.socket=listener
            self.server_name,self.server_port=endpoint
            self.server_bind_local()
            self.server_activate()

        def server_bind_local(self):
            import socket
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            self.socket.bind(self.server_address)

    password=os.getenv('FRAME_PASSWORD','')
    if len(password)<14 or not password.isascii():raise SystemExit('Kies minstens 14 ASCII-tekens voor FRAME_PASSWORD / Use at least 14 ASCII characters for FRAME_PASSWORD.')
    for folder in (DATA,OUT):
        with tempfile.TemporaryFile(dir=folder):pass
    sessions.start(password)
    if not os.access(SRC,os.R_OK|os.X_OK):
        raise SystemExit('Geen leestoegang tot photos / Cannot read photos')
    workers=[threading.Thread(target=target,daemon=True) for target in (make_sets,serve_tv)]
    for thread in workers:thread.start()
    LocalHTTP().serve_forever()

if __name__=='__main__':
    raise SystemExit('Use python -I -S run_local.py in Docker')
