"""Lokaal beheer en planning / Local administration and scheduling."""
from gallery import *
import icloud
import base64,hmac,io
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit

lock=threading.Lock()
state=load(DATA/'state.json',dict(history={},last={},stamp=0,slides=[],note=''))
cfg={**DEFAULT,**load(DATA/'settings.json',{})}
status=dict(busy=False,message='',total=0,bad=0,albums=[])
trigger=threading.Event()
def refresh(force=False):
    global state
    c=cfg.copy()
    if c['source']=='icloud':
        status.update(message='iCloud-album ophalen…',cloud='Bezig met verbinden')
        try:
            folder,failed=icloud.sync((DATA/'album.key').read_text(),DATA/'icloud',lambda msg: status.update(message=msg))
        except Exception:
            status.update(cloud='Album leeg of niet bereikbaar',message='Controleer de openbare link. De vorige reeks blijft staan.',total=0)
            return
        photos,_,bad=scan('',folder)
        albums=status['albums']
        status['cloud']=f'{len(photos)} foto’s · {failed} downloads mislukt'
    else:
        status['cloud']=''
        photos,albums,bad=scan(c['album'])
    month=datetime.now().month
    q=quarter(month)
    matching={p['id'] for p in photos if p['date'] and quarter(int(p['date'][5:7]))==q}
    status.update(matched=len(matching),seasonName=['Winter','Lente','Zomer','Herfst'][q])
    status.update(total=len(photos),albums=albums,bad=bad)
    if not photos:
        status['message']='Geen leesbare foto’s in deze selectie. Bestaande collages blijven staan.'
        return
    signature=hashlib.sha256(json.dumps([sorted((p['id'],p['date']) for p in photos),c,month if c['seasonal'] or c['season'] else 0],sort_keys=True).encode()).hexdigest()
    if not force and state.get('signature')==signature and time.time()-state['stamp']<3600*c['hours'] and all((OUT/s['file']).exists() for s in state['slides']):
        status['message']=''
        return
    hist=state['history'].copy();last=state['last']
    ages=state.get('ages',{}).copy()
    if c['seasonal']:
        c.update(_queue=season_order(photos,ages,month),_quarter=q)
    color,note=palette(c); slides=[]
    stage=DATA/'staging';stage.mkdir(exist_ok=True)
    used=set()
    for i in range(c['amount']):
        status['message']=f'Collage {i+1} wordt gemaakt…'
        plan,last=choose(photos,hist,c,last)
        pic=paint(plan,color,c)
        filename=f'frame-{i+1:03}.jpg'
        pic.save(stage/filename,'JPEG',quality=91,subsampling=2,optimize=True)
        pic.thumbnail((1104,621))
        pic.save(stage/('preview-'+filename),'JPEG',quality=86)
        slides.append(dict(file=filename,n=len(plan)))
        used.update(last['ids'])
        if len(used)==len(photos):break
    for s in slides:
        file=s['file']
        tmp=OUT/('.'+file+'.tmp')
        tmp.write_bytes((stage/file).read_bytes())
        tmp.replace(OUT/file)
        (stage/file).unlink()
        (stage/('preview-'+file)).replace(DATA/file)
    for old in state['slides'][len(slides):]:
        if re.fullmatch('frame-[0-9]{3}\\.jpg',old['file']):
            (OUT/old['file']).unlink(missing_ok=True)
            (DATA/old['file']).unlink(missing_ok=True)
    if c['seasonal']:
        now=time.time()
        for ident in used:ages[ident]=now
    newer=dict(ages=ages,inSeason=len(matching & used),history=hist,last=last,stamp=time.time(),slides=slides,note=note,signature=signature,used=len(used))
    save(DATA/'state.json',newer)
    state=newer
    status['message']=''

def worker():
    while True:
        with lock:
            status['busy']=True
            force=trigger.is_set();trigger.clear()
        try:refresh(force)
        except Exception as e:
            status['message']='Verwerking mislukt. Controleer fotomappen en schrijfrechten. '+type(e).__name__
        finally:status['busy']=False
        trigger.wait(900)

def require(condition):
    if not condition:raise ValueError()

def validate(d):
    require(d['source'] in ('nas','icloud'))
    require(set(d)==set(DEFAULT))
    require(d['style'] in COLORS and d['album'] in ['']+status['albums'])
    require(isinstance(d['counts'],list) and 1<=len(d['counts'])<=6 and all(type(i)==int and 1<=i<=6 for i in d['counts']))
    for k in ('fit','season','weather','seasonal'):require(type(d[k])==bool)
    for k,m,M in [('gap',0,120),('amount',1,60),('hours',1,168)]:require(type(d[k])==int and m<=d[k]<=M)

class App(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def respond(self,body=b'',kind='text/plain',code=200):
        self.send_response(code)
        if code==401:self.send_header('WWW-Authenticate','Basic realm="Frame TV Moments"')
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def auth(self):
        return hmac.compare_digest(self.headers.get('Authorization','').encode(),auth)
    def do_GET(self):
        if self.path=='/health' and self.client_address[0]=='127.0.0.1' and worker_thread.is_alive():
            return self.respond(b'ok')
        if not self.auth():return self.respond(code=401)
        path=urlsplit(self.path).path
        if path=='/':return self.respond(Path('index.html').read_bytes(),'text/html; charset=utf-8')
        if path=='/state':return self.respond(json.dumps(dict(**{**status,'busy':status['busy'] or trigger.is_set()},linked=(DATA/'album.key').exists(),config=cfg,**{k:v for k,v in state.items() if k not in ('history','last','signature','ages')})).encode(),'application/json')
        if path[1:] in [s['file'] for s in state['slides']]:
            try:return self.respond((DATA/path[1:]).read_bytes(),'image/jpeg')
            except OSError:pass
        self.respond(code=404)
    def do_POST(self):
        global cfg
        if not self.auth():return self.respond(code=401)
        if self.path!='/make' or self.headers.get('X-Frame')!='1':return self.respond(code=403)
        with lock:
            if status['busy'] or trigger.is_set():return self.respond(code=409)
            try:
                size=int(self.headers['Content-Length'])
                if not 0<size<4096:raise ValueError()
                d=json.loads(self.rfile.read(size))
                link=d.pop('link','').strip()
                forget=d.pop('forget',False)
                require(type(forget)==bool)
                validate(d)
                secret=DATA/'album.key'
                if link and d['source']=='icloud':
                    value=icloud.token(link)
                    tmp=DATA/'.key.tmp'
                    tmp.write_text(value);tmp.chmod(0o600);tmp.replace(secret)
                if d['source']=='icloud' and not secret.exists():raise ValueError()
                if forget and d['source']=='nas':secret.unlink(missing_ok=True)
            except Exception:return self.respond(code=400)
            save(DATA/'settings.json',d);cfg=d;trigger.set()
        self.respond(b'ok')
if __name__=='__main__':
    password=os.getenv('FRAME_PASSWORD','')
    if len(password)<14 or not password.isascii():raise SystemExit('Kies minstens 14 ASCII-tekens voor FRAME_PASSWORD / Use at least 14 ASCII characters for FRAME_PASSWORD.')
    auth=b'Basic '+base64.b64encode(('frame:'+password).encode())
    import tempfile
    for folder in (DATA,OUT):
        with tempfile.TemporaryFile(dir=folder):pass
    if not os.access(SRC,os.R_OK|os.X_OK):
        raise SystemExit('Geen leestoegang tot photos / Cannot read photos')
    worker_thread=threading.Thread(target=worker,daemon=True)
    worker_thread.start()
    ThreadingHTTPServer((os.getenv('HOST','127.0.0.1'),8080),App).serve_forever()
