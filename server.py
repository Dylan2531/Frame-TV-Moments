"""Lokaal beheer en planning / Local administration and scheduling."""
from gallery import *
import icloud,sessions,storage
import io,secrets,tempfile,traceback
from urllib.parse import parse_qs,urlsplit
import frame_tv
tv=frame_tv.Television()
catalog={}
pending={}
TV_ACTIONS=('show','duration','pair','preferences','disconnect','discover','testTV','poll')

from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

lock=threading.Lock()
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
        if ident in cfg['clouds']:
            cfg=shared_out({**cfg,'clouds':[i for i in cfg['clouds'] if i!=ident]})
            save(DATA/'settings.json',cfg)
            # Haal de foto's ook uit de reeks. / Take its photos out of the slideshow too.
            if cfg['source']=='icloud' and not state.get('guest'):return dict(action='albums')

def shared_out(values):
    """Give every chosen album a percentage. Without one for each, they share equally."""
    clouds,mix=values['clouds'],values['mix']
    known=all(i in mix for i in clouds)
    return {**values,'mix':spread({i:mix[i] if known else 1 for i in clouds}) if clouds else {}}

def album_hint():
    return 'Kies een gedeeld iCloud-album en sla de instellingen op.' if library else 'Voeg een gedeeld iCloud-album toe.'

def count_albums(skip=()):
    for ident,album in list(library.items()):
        if ident not in skip and counts.get(ident,-1)<0:
            step('count',name=album['name'])
            try:counts[ident]=len(icloud.listing(album['key'],'cloud'))
            except Exception:counts[ident]=-1

def cloud_photos(shares):
    """Combine albums. A photo that is in several albums counts once."""
    lists={};failed=[]
    for number,ident in enumerate(shares,1):
        step('album',number,len(shares),library[ident]['name'])
        try:lists[ident]=icloud.listing(library[ident]['key'],'cloud')
        except Exception:
            counts[ident]=-1
            failed.append(library[ident]['name'])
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
status=dict(result='',busy=False,step=None,message='',total=0,bad=0,albums=[])
trigger=threading.Event()

def step(key,number=0,total=0,name=''):
    """Tell the interface what the worker is doing now. The texts are in stepTexts in index.html."""
    status['step']=dict(key=key,number=number,total=total,name=name)
tv.report=step

guest_key=DATA/'guest-album.key'
thumb_slots=threading.BoundedSemaphore(2)

def log_error(e):
    # Alleen soort en plek, geen links of bestandsnamen. / Type and location only, never links or file names.
    spot=' < '.join(f'{Path(f.filename).name}:{f.lineno}' for f in reversed(traceback.extract_tb(e.__traceback__)))
    print(f'{type(e).__name__} {spot}',flush=True)

def glance(im):
    """A tiny version of a photo, to recognise the same photo in another album."""
    im.draft('RGB',(256,256))
    im.thumbnail((256,256))
    return ImageOps.exif_transpose(im).convert('RGB').resize((16,16),Image.Resampling.BOX).tobytes()

def alike(a,b):
    # Apple kan dezelfde foto per album anders opslaan. Alleen (bijna) gelijke beelden van dezelfde dag tellen.
    # Apple may store one photo differently per album. Only near-identical images of the same day match.
    return (a['group']!=b['group'] and a['date']==b['date'] and abs(a['ratio']/b['ratio']-1)<.02
            and sum(abs(x-y) for x,y in zip(a['look'],b['look']))<4*len(a['look']))

def prepare(group,broken,number,total,doubles=None,met=None):
    """Download and measure photos. With met, also drop photos that another album already brought in."""
    keep=set()
    def download(photo):
        step('download',number,total)
        return icloud.download(photo)
    for photo in group.copy():
        try:path=storage.materialize(photo,keep,download)
        except icloud.Unreadable as e:
            print(f'Foto overgeslagen / Photo skipped: {e}',flush=True)
            broken.add(photo['id'])
            group.remove(photo)
            continue
        with Image.open(path) as im:
            w,h=im.size
            if im.getexif().get(274) in (5,6,7,8):w,h=h,w
            photo.update(path=path,ratio=w/h)
            if met is None or photo['id'] in met:continue
            photo['look']=glance(im)
        first=next((p for p in met.values() if alike(p,photo)),None)
        if first:
            first['twins']+=[photo['id'],*photo['twins']]
            doubles.add(photo['id'])
            group.remove(photo)
        else:met[photo['id']]=photo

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


def refresh(force=False,selection=None,guest_max=None,album_key=None):
    global state,catalog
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
    catalog={}
    c=cfg.copy()
    clouds,mix=c.pop('clouds'),c.pop('mix')
    shares=None
    failed=[]
    if guest_cloud or c['source']=='icloud':
        if not guest_cloud and not clouds:
            status.update(message=album_hint(),cloud='Nog geen album gekozen',total=0)
            return
        status.update(cloud='Bezig met verbinden')
        try:
            if guest_cloud:
                step('guestAlbum')
                photos=icloud.listing(album_key,'guest')
            else:
                photos,failed=cloud_photos(mix)
                if len(clouds)>1:shares=mix
                if not photos:raise ValueError('no album available')
        except Exception:
            status.update(cloud='Album leeg of niet bereikbaar',message='Controleer de openbare link. De vorige reeks blijft staan.',total=0)
            return
        bad=0
        albums=status['albums']
        status['cloud']=f'{len(photos)} foto’s'
        if failed and state['slides'] and not force and time.time()-state['stamp']<3600*c['hours']:
            catalog={p['id']:p for p in photos}
            # Een storing bij Apple mag de reeks niet halveren. / A hiccup at Apple must not halve the slideshow.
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
    if whole_album:
        # Keep the newest photos when the album exceeds the guest limit.
        selection=[p['id'] for p in sorted(photos,key=lambda p:(p['date'],p['id']),reverse=True)[:60]]
    if selection:
        if not all(key in catalog for key in selection):
            status['message']='Een gekozen foto ontbreekt. Kies opnieuw of hervat de normale reeks.'
            return
        photos=[catalog[key] for key in selection]
        c.update(counts=[guest_max],amount=len(photos),seasonal=False,guest=selection)
        shares=None
    if shares:c['mix']=shares
    signature=hashlib.sha256(json.dumps([sorted((p['id'],p['date']) for p in photos),c,month if c['seasonal'] or c['season'] else 0],sort_keys=True).encode()).hexdigest()
    if not force and state.get('signature')==signature and (selection or time.time()-state['stamp']<3600*c['hours']) and all((OUT/s['file']).exists() for s in state['slides']):
        status['message']=''
        return
    last=state['last']
    ages=state.get('ages',{}).copy()
    # Eerdere versies hielden de getoonde foto's apart bij. / Earlier versions kept shown photos in a second list.
    for ident,turn in state.get('history',{}).items():ages.setdefault(ident,turn+1)
    if selection:
        queue=Queue(photos)
        last={}
    else:queue=Queue(season_order(photos,ages,month if c['seasonal'] else None),shares,q if c['seasonal'] else None)
    c['_queue']=queue
    color,note=palette(c); slides=[]
    broken=set();doubles=set()
    met={} if shares else None
    scene=None
    if 'kind' in photos[0]:c['_prepare']=lambda group:prepare(group,broken,len(slides)+1,c['amount'],doubles,met)
    batch=storage.Batch()
    previous={slide['file']:slide for slide in state['slides']}
    used=set()
    try:
        while len(slides)<c['amount'] and queue:
            i=len(slides)
            step('collage',i+1,c['amount'])
            changed=0
            if scene:
                changed=swap(c,scene,last)
                status['bad']=bad+len(broken)
                if not changed:
                    scene=None
                    continue
            else:
                plan,last=choose(c,last)
                status['bad']=bad+len(broken)
                if not plan:continue
                group=[p for p,_ in plan]
                scene=dict(photos=group,boxes=[b for _,b in plan],slots=[p['ratio'] for p in group],
                           left=set(range(len(group))),layout=pick_layout(c),seed=random.getrandbits(32))
            # Zelfde plekken en zelfde toeval, dus alleen de nieuwe foto's vallen op.
            # Same places and same randomness, so only the new photos stand out.
            plan=[(dict(p,ratio=slot,shape=p['ratio']),box) for p,slot,box in zip(scene['photos'],scene['slots'],scene['boxes'])]
            step('collage',i+1,c['amount'])
            pic=paint(plan,color,c,layout=scene['layout'],seed=scene['seed'])
            if not c['gradual']:scene=None
            filename=f'frame-{i+1:03}.jpg'
            raw=render_bytes(pic,91)
            batch.add(OUT/filename,raw)
            pic.thumbnail((1104,621))
            preview=render_bytes(pic,86)
            batch.add(DATA/filename,preview)
            slides.append(dict(file=filename,n=len(plan),**(dict(changed=changed) if changed else {}),fileHash=hashlib.sha256(raw).hexdigest(),
                               previewHash=hashlib.sha256(preview).hexdigest()))
            used.update(last['ids'])
        if not slides:
            status['message']='Geen leesbare foto’s in deze selectie. Bestaande collages blijven staan.'
            return
        step('save')
        for _,path in batch.items:verify_slide(path,previous.get(path.name))
        obsolete=[]
        for old in state['slides'][len(slides):]:
            if re.fullmatch(r'frame-[0-9]{3}\.jpg',old['file']):
                for root in (OUT,DATA):
                    path=root/old['file']
                    verify_slide(path,old)
                    obsolete.append(path)
        mixed={}
        if selection:last=state['last']
        else:
            now=time.time()
            for ident in used:
                photo=catalog[ident]
                for i in (ident,*photo.get('twins',())):ages[i]=now
                if shares:mixed[photo['group']]=mixed.get(photo['group'],0)+1
        newer=dict(guestCloud=guest_cloud,guestAll=whole_album,guest=selection,guestMax=guest_max,
                   ages=ages,inSeason=len(matching & used),mixed=mixed,last=last,stamp=time.time(),
                   slides=slides,note=note,signature=signature,used=len(used))
        if guest_cloud and (not guest_key.exists() or guest_key.read_text()!=album_key):
            batch.add(guest_key,album_key.encode())
        batch.add(DATA/'state.json',json.dumps(newer).encode())
        storage.guard(DATA)
        storage.guard(OUT)
        for tmp,path in batch.items:tmp.replace(path)
        for path in obsolete:path.unlink(missing_ok=True)
    finally:batch.close()
    was_guest=state.get('guestCloud')
    state=newer
    if not guest_cloud:guest_key.unlink(missing_ok=True)
    if storage.options['clearGuest']:
        if guest_cloud:storage.clean('guest',album=photos[0]['album'])
        elif was_guest:storage.clean('guest',clear=True)
    status['message']=''

def run_job(job):
    action=job.get('action')
    if action in ('storage','clean','clear'):
        step('clean')
        if action=='storage':storage.configure(job['options'])
        removed=storage.maintain(manual=action!='storage',clear=action=='clear')
        status.update(result=action,removed=removed)
        return
    if action in TV_ACTIONS:
        operate_tv(action,job)
        return
    if action=='count':
        count_albums()
        if cfg['source']=='icloud' and not cfg['clouds'] and not state.get('guest'):status['message']=album_hint()
        return
    step('clean')
    storage.maintain()
    refresh(action in ('make','guest','resume'),job.get('ids'),job.get('guestMax'),job.get('albumKey'))
    if action and not status['message']:
        status['result']='local'
        if tv.config and (action=='sync' or tv.config['automatic']):
            operate_tv('sync',job)
    count_albums(skip=cfg['clouds'] if cfg['source']=='icloud' and not state.get('guest') else ())

def operate_tv(action,job):
    try:
        if action!='poll':status['result']=''
        tv.run(action,state['slides'],job)
    except Exception as e:
        # Een tv die uitstaat is geen storing. / A TV that is off is not a fault.
        if action!='poll' or tv.progress:log_error(e)
        tv.mode='unknown'
        if action!='poll' or tv.progress:tv.notice='failed'
    finally:tv.progress=''

def worker():
    next_check=next_tv=0
    while True:
        with lock:
            job=pending.copy()
            if not job and time.monotonic()<next_check and tv.config:
                job=dict(action='poll')
            # De tv-controle blokkeert de knoppen niet. Een opdracht wacht op de controle.
            # A background TV check never locks the controls. New jobs queue behind it.
            # Albums tellen gebeurt ook op de achtergrond. / Counting albums runs in the background too.
            status['busy']=job.get('action') not in ('poll','count')
            status['step']=None
            pending.clear();trigger.clear()
        try:run_job(job)
        except storage.Full:
            status.update(result='full',message='Opslaglimiet bereikt. De vorige reeks blijft staan.')
        except Exception as e:
            log_error(e)
            hint='Controleer fotomappen en schrijfrechten.' if isinstance(e,PermissionError) else 'Details staan in het Docker-logboek.'
            status['message']='Verwerking mislukt. '+hint+' '+type(e).__name__
        finally:status.update(busy=False,step=None)
        now=time.monotonic()
        if job.get('action') not in TV_ACTIONS+('storage','clean','clear','count'):
            next_check=now+900
        if job.get('action')=='poll' or next_tv<=now:next_tv=now+tv.wait()
        deadline=min(next_check,next_tv) if tv.config else next_check
        trigger.wait(max(0,deadline-now))

def occupied():
    return status['busy'] or (trigger.is_set() and pending.get('action')!='count')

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
        if self.path=='/health' and self.client_address[0]=='127.0.0.1' and worker_thread.is_alive():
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
                if 'kind' in photo:
                    with thumb_slots:
                        file=storage.cached(photo)
                        raw=file.read_bytes() if file else icloud.download(photo)
                else:
                    file=photo['path']
                    if file.is_symlink() or hashlib.sha256(raw:=file.read_bytes()).hexdigest()!=photo['id']:raise ValueError()
                with Image.open(io.BytesIO(raw)) as im:
                    im.thumbnail((260,260))
                    buf=io.BytesIO()
                    ImageOps.exif_transpose(im).convert('RGB').save(buf,'JPEG')
                    return self.respond(buf.getvalue(),'image/jpeg')
            except Exception:return self.respond(code=404)
        if path=='/state':return self.respond(json.dumps(dict(**tv.public(),**{**status,'busy':occupied()},clouds=[dict(id=i,name=a['name'],photos=counts.get(i)) for i,a in list(library.items())],config=cfg,**{k:v for k,v in state.items() if k not in ('history','last','signature','ages')})).encode(),'application/json')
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
        with lock:
            if occupied():return self.respond(code=409)
            try:
                size=int(self.headers['Content-Length'])
                if not 0<size<8192:raise ValueError()
                d=json.loads(self.rfile.read(size))
                if self.path=='/control':
                    action=d['action']
                    if action in ('albumAdd','albumRename','albumRemove'):
                        job=change_albums(d)
                        if job:
                            pending.update(job);status.update(result='');trigger.set()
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
                        link=d.get('link','').strip()
                        ids=d.get('ids',[])
                        require(isinstance(ids,list) and len(ids)<=60 and len(set(ids))==len(ids))
                        if link:
                            require(not ids)
                            job['albumKey']=icloud.token(link)
                        else:
                            require(all(k in catalog for k in ids))
                            if state.get('guestCloud'):job['albumKey']=guest_key.read_text()
                            else:require(ids)
                        maximum=d.get('guestMax',1)
                        require(type(maximum)==int and 1<=maximum<=6)
                        job.update(ids=ids,guestMax=maximum)
                    if action=='resume':job.update(ids=[])
                    if action=='duration':
                        require(d['duration'] in {**frame_tv.INTERVALS,**frame_tv.OWN_INTERVALS})
                        job.update(duration=d['duration'])
                    pending.update(job);status.update(result='',message='');trigger.set()
                    return self.respond(b'ok')
                require(not state.get('guest'))
                validate(d)
                require(d['source']=='nas' or d['clouds'])
                d['clouds']=[i for i in library if i in d['clouds']]
                d['mix']={i:d['mix'][i] for i in d['clouds']}
            except Refused as e:return self.respond(str(e).encode(),code=400)
            except Exception:return self.respond(code=400)
            save(DATA/'settings.json',d);cfg=d;pending.update(action='make');status.update(result='');trigger.set()
        self.respond(b'ok')
def main(listener):
    global worker_thread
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
    worker_thread=threading.Thread(target=worker,daemon=True)
    worker_thread.start()
    LocalHTTP().serve_forever()

if __name__=='__main__':
    raise SystemExit('Use python -I -S run_local.py in Docker')
