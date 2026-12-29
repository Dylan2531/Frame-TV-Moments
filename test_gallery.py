import os,re,tempfile,random
from pathlib import Path
from unittest.mock import patch
sandbox=tempfile.TemporaryDirectory()
os.environ['ROOT']=sandbox.name
import server as s
import gallery as g
from PIL import Image
with patch.dict(os.environ,FRAME_DEFAULT_SOURCE='icloud'):
    s.cfg=s.read_settings()
    assert s.cfg['source']=='icloud'
    with patch.object(s.icloud,'listing') as listing:
        s.refresh()
        listing.assert_not_called()
        assert 'Nog geen album' in s.status['cloud']
s.cfg=g.DEFAULT.copy()
random.seed(123)
for i in range(600):
    Image.new('RGB',[(120,180),(200,140),(200,100),(125,125)][i%4],(i%255,i//255,93)).save(g.SRC/f'{i}.png')
(g.SRC/'copy.png').write_bytes((g.SRC/'1.png').read_bytes())
(g.SRC/'bad.jpg').write_bytes(b'wrong')
pool,_,bad=g.scan('')
assert len(pool)==600 and bad==1
last={}; seen=[];patterns=set();config=dict(g.DEFAULT,_queue=g.Queue(pool))
while config['_queue']:
    plan,last=g.choose(config,last)
    seen.extend(last['ids']);patterns.add(last['name'])
assert len(set(seen))==600==len(seen)
print('600 unieke beelden / 600 distinct images before reuse;',len(patterns),'layouts')
for n in range(1,7):
    for name,boxes in g.layouts(n):
        assert len(boxes)==n and abs(sum((r-x)*(b-y) for x,y,r,b in boxes)-1)<1e-6
        g.paint(list(zip(pool,boxes)),'white',dict(g.DEFAULT,layout='Strak'),320)
import designs
for seed in range(12):
    rng=random.Random(seed)
    ratios=[rng.choice([.4,.67,.75,1,1.33,1.5,1.78,2.6]) for _ in range(seed%6+1)]
    placed=designs.arrange(ratios,rng)
    boxes=[(x,y,*designs.bounds(area,ratio,angle)) for (x,y,area,angle),ratio in zip(placed,ratios)]
    for i,(x,y,w,h) in enumerate(boxes):
        assert w-.02<x<designs.WIDE-w+.02 and h-.02<y<1-h+.02
        assert all(designs.overlap(boxes[i],b)<.12*4*min(w*h,b[2]*b[3]) for b in boxes[:i])
odd=[]
for i,size in enumerate([(40,100),(260,100),(75,100),(100,100),(150,100),(178,100)]):
    path=g.DATA/f'odd-{i}.png';Image.new('RGB',size,(40*i,90,200)).save(path)
    odd.append(dict(path=path,ratio=size[0]/size[1],id=str(i),date=''))
for name in designs.DESIGNS:
    for n in range(1,7):
        for seed in range(3):
            random.Random(seed).shuffle(odd)
            with patch.object(designs,'load',wraps=designs.load) as loaded:
                assert designs.paint(name,odd[:n],'#191b1c',36*seed,320,seed).size==(320,180)
                assert {c.args[0]['id'] for c in loaded.call_args_list}=={p['id'] for p in odd[:n]}
mix=dict(g.DEFAULT,layout='Afwisselend')
with patch.object(designs,'paint') as drawn:
    for _ in designs.DESIGNS:g.paint([(pool[0],None)],'white',mix)
    assert sorted(c.args[0] for c in drawn.call_args_list)==sorted(designs.DESIGNS)
row=[g.pick_layout(mix) for _ in range(600)]
assert all(a!=b for a,b in zip(row,row[1:])) and set(row)==set(designs.DESIGNS)
# Een of twee foto's wisselen, de rest blijft op zijn plek. / One or two photos change, the rest stays put.
# De volgorde van bestanden verschilt per systeem, dus kies foto's op vorm. / File order differs per system, so pick by shape.
square=[p for p in pool if p['ratio']==1]
for choice in (square[:60],pool[:60]):
    config=dict(g.DEFAULT,counts=[5],_queue=g.Queue(choice))
    plan,recent=g.choose(config,{})
    group=[p for p,_ in plan]
    scene=dict(photos=group,slots=[p['ratio'] for p in group],left=set(range(5)))
    seen={p['id'] for p in group};steps=[]
    while True:
        before=group.copy()
        count=g.swap(config,scene,recent)
        if not count:break
        places=[i for i in range(5) if group[i] is not before[i]]
        assert len(places)==count and count in (1,2)
        for i in places:
            assert group[i]['id'] not in seen and abs(g.math.log(group[i]['ratio']/scene['slots'][i]))<=.3
            seen.add(group[i]['id'])
        assert recent['ids']==[p['id'] for p in group]
        steps.append(places)
    # Zonder passende foto volgt eerder een nieuwe collage. / Without a fitting photo a new collage follows sooner.
    done=sum(steps,[])
    assert len(done)==len(set(done)) and (len(done)==5 or any(p['ratio']!=1 for p in choice))
assert g.swap(dict(g.DEFAULT,_queue=g.Queue(pool)),dict(photos=pool[:1],slots=[1],left={0}),{})==0
from PIL import ImageChops
for name in designs.DESIGNS:
    first=[dict(p,shape=p['ratio']) for p in odd[1:6]]
    second=first.copy();second[2]=dict(odd[0],ratio=first[2]['ratio'],shape=odd[0]['ratio'])
    a,b=[designs.paint(name,photos,'#ffffff',36,320,7) for photos in (first,second)]
    changed=ImageChops.difference(a,b).convert('L').point(lambda v:255 if v>40 else 0).histogram()[255]/(320*180)
    assert .01<changed<(1 if name=='Blikvanger' else .7),(name,changed)
for p in odd:p['path'].unlink()
print('Foto voor foto wisselen OK / Changing photo by photo OK')
print(len(g.LAYOUTS),'lay-outs, elke foto zichtbaar / layouts, every photo used OK')
s.cfg.update(amount=4)
s.refresh()
assert len(s.state['slides'])==4
for file in g.OUT.glob('*.jpg'):
    with Image.open(file) as im:assert im.size==(3840,2160);im.verify()
stamp=s.state['stamp'];s.refresh();assert stamp==s.state['stamp']
s.cfg.update(amount=2)
s.refresh()
assert len(list(g.OUT.glob('*.jpg')))==2
s.cfg.update(album='absent')
s.refresh()
assert len(list(g.OUT.glob('*.jpg')))==2
print('Beeld, rotatie en opslag OK / 4K, output rotation, caching and empty directory OK')
import io,json
s.sessions.start('geheim-testwachtwoord')
session=s.sessions.cookie(False).split(';')[0]
class Socket:
    def __init__(self,body):
        self.body=io.BytesIO(body)
        self.out=io.BytesIO()
    def makefile(self,*args):return self.body
    def sendall(self,b):self.out.write(b)
def request(path,auth=True,post=None,extra=''):
    raw=('GET' if post is None else 'POST')+' '+path+' HTTP/1.0\r\n'
    if auth:raw+='Cookie: other=1; '+(session if auth is True else auth)+'\r\n'
    raw+=extra
    if post is not None:raw+='X-Frame: 1\r\nContent-Length: '+str(len(post))+'\r\n'
    sock=Socket((raw+'\r\n'+(post or '')).encode())
    s.App(sock,('127.0.0.1',1),None)
    return sock.out.getvalue()
assert b'303 See Other' in request('/',False) and b'Location: /login' in request('/',False)
assert b'401 Unauthorized' in request('/state',False) and b'WWW-Authenticate' not in request('/state',False)
page=request('/login',False)
assert b'200 OK' in page and b'type="password"' in page and b'id="hero"' not in page
manifest=json.loads(request('/app.webmanifest',False).split(b'\r\n\r\n',1)[1])
assert manifest['display']=='standalone'
for icon in manifest['icons']:
    with Image.open(io.BytesIO(request(icon['src'],False).split(b'\r\n\r\n',1)[1])) as im:assert '%dx%d'%im.size==icon['sizes']
assert b'text/javascript' in request('/sw.js',False)
signin=lambda word,extra='':request('/login',False,'username=frame&password='+word,extra)
answer=signin('geheim-testwachtwoord')
assert b'Location: /\r\n' in answer and b'HttpOnly; SameSite=Lax\r\n' in answer
fresh=answer.split(b'Set-Cookie: ')[1].split(b';')[0].decode()
assert b'200 OK' in request('/state',fresh)
assert b'; Secure' in signin('geheim-testwachtwoord','X-Forwarded-Proto: https\r\n')
assert b'Max-Age=0' in request('/logout',post='x') and b'401 Unauthorized' in request('/logout',False,'x')
expires=int(session.split('=')[1].split('.')[0])
for wrong in (session[:-1]+('0' if session[-1]!='0' else '1'),session.replace(str(expires),str(expires+1)),'frame_session=','frame_session=9.é'):
    assert b'401 Unauthorized' in request('/state',wrong)
with patch.object(s.sessions.time,'time',return_value=expires+1):assert not s.sessions.valid(session)
for n in range(5):assert b'error=wrong' in signin('onjuist%E9')
assert b'error=wait' in signin('geheim-testwachtwoord') and b'200 OK' in request('/state')
assert s.sessions.attempt('192.168.1.9','geheim-testwachtwoord')=='ok'
s.sessions.failures.clear()
s.sessions.start('ander-testwachtwoord')
assert b'401 Unauthorized' in request('/state')
s.sessions.start('geheim-testwachtwoord')
assert b'200 OK' in request('/state')
print('Aanmelden, afmelden en app-bestanden OK / Sign-in, sign-out and app files OK')
assert b'Frame TV Moments' in request('/')
assert b'200 OK' in request('/state')
assert b'image/jpeg' in request('/frame-001.jpg')
assert b'404 Not Found' in request('/../server.py')
s.cfg.update(album='')
s.refresh()
ids=list(s.catalog)[:2]
assert b'401 Unauthorized' in request('/photos',False)
assert b'image/jpeg' in request('/thumb/'+ids[0])
assert b'400 Bad Request' in request('/control',post=json.dumps(dict(action='guest',ids=['bad'])))
assert b'200 OK' in request('/control',post=json.dumps(dict(action='guest',ids=ids)))
s.run_job(s.making.jobs[-1].copy());s.making.jobs.clear()
assert s.state['guest']==ids and [x['n'] for x in s.state['slides']]==[1,1]
stamp=s.state['stamp'];s.refresh();assert stamp==s.state['stamp']
assert b'400 Bad Request' in request('/control',post='{"action":"show"}')
assert b'400 Bad Request' in request('/control',post=json.dumps(dict(action='guest',ids=ids,guestMax=7)))
selected=[key for key,p in s.catalog.items() if p['ratio']==1][:11]
assert b'200 OK' in request('/control',post=json.dumps(dict(action='guest',ids=selected,guestMax=5)))
with patch.object(s,'paint',wraps=g.paint) as rendered:
    s.run_job(s.making.jobs[-1].copy());s.making.jobs.clear()
    actual=[photo['id'] for call in rendered.call_args_list for photo,box in call.args[0]]
    assert set(actual)==set(selected) and s.state['used']==11
    fresh=sum(slide.get('changed',slide['n']) for slide in s.state['slides'])
    assert fresh==11 and any('changed' in slide for slide in s.state['slides'])
assert all(2<=slide['n']<=5 for slide in s.state['slides'])
stamp=s.state['stamp'];s.refresh();assert stamp==s.state['stamp'] and s.state['guestMax']==5
s.cfg.update(gradual=False)
s.run_job(dict(action='resume',ids=[]))
assert not s.state['guest'] and not any('changed' in slide for slide in s.state['slides']) and s.outcome['resume']=='local'
import hashlib
import frame_tv as ft
from unittest.mock import Mock
tv=s.tv
opts=dict(host='192.168.1.55',name='Keuken',automatic=True,shuffle=False,mac='021234567890')
assert b'400 Bad Request' in request('/control',post=json.dumps(dict(action='pair',options=dict(opts,host='127.0.0.1'))))
art=Mock(token='private-token',pin='test-pin')
art.get_artmode.return_value='on'
art.get_current.return_value={'content_id':'MY_PERSONAL'}
def select_image(cid,show):
    art.get_current.return_value=dict(content_id=cid)
art.select_image.side_effect=select_image
live={'MY_PERSONAL'}
art.available.side_effect=lambda:[dict(content_id=i) for i in live]
def upload(raw,**kw):
    cid='MY_'+str(len(live))
    live.add(cid)
    return cid
art.upload.side_effect=upload
art.get_thumbnail.side_effect=lambda cid:cid.encode()
art.delete.side_effect=lambda cid:live.remove(cid) is None
with patch.object(ft,'device',return_value=('testtv','on')) as info,patch.object(ft,'channel',return_value=art) as channel,patch.object(ft,'wake') as wake,patch.object(ft.time,'sleep'):
    s.run_job(dict(action='pair',options=opts))
    assert tv.config and b'private-token' not in request('/state')
    assert ft.Television().config['host']==opts['host'] and not ft.Television().config['shuffle']
    # Een eerder gekoppelde tv gaat eenmalig schudden. / A TV paired earlier starts shuffling, once.
    before=ft.CONFIG.read_bytes()
    ft.save(ft.CONFIG,{k:v for k,v in tv.config.items() if k!='shuffled'})
    older=ft.Television()
    assert older.config['shuffle']
    older.persist(shuffle=False)
    assert not ft.Television().config['shuffle']
    ft.CONFIG.write_bytes(before)
    for power in ('off','standby','unknown'):
        info.return_value=('testtv',power)
        for action in ('sync','poll','duration'):
            s.operate_tv(action,dict(duration='3min'))
    wake.assert_not_called()
    art.set_artmode.assert_not_called()
    art.upload.assert_not_called()
    info.return_value=('testtv','on')
    art.get_artmode.return_value='off'
    s.operate_tv('sync',{})
    art.upload.assert_not_called()
    art.get_artmode.return_value='on'
    s.operate_tv('sync',{})
    assert tv.notice=='sent' and art.upload.call_count==len(s.state['slides'])
    s.operate_tv('sync',{})
    assert art.upload.call_count==len(s.state['slides'])
    art.rotation.return_value=dict(value='3')
    s.run_job(dict(action='duration',duration='3min'))
    assert tv.config['duration']=='3min' and tv.wait()==ft.POLL
    assert b'400 Bad Request' in request('/control',post='{"action":"duration","duration":"10s"}')
    # 30 seconden en 1 minuut wisselt de app zelf. / The app itself drives 30 seconds and 1 minute.
    slides=[dict(file=f'frame-{i:03}.jpg',fileHash=f'd{i}') for i in range(1,5)]
    registry={f'MY_R{i}':dict(digest=f'd{i}',thumb='') for i in range(1,5)}
    real_load=ft.load
    clock=[1000.]
    with patch.object(ft,'load',side_effect=lambda p,d:registry if 'tv-art-' in p.name else real_load(p,d)),\
         patch.object(ft.time,'monotonic',side_effect=lambda:clock[0]),patch.object(tv,'sync'):
        art.rotation.reset_mock()
        art.rotation.return_value=dict(value='off')
        for value,seconds in (('30s',30),('1min',60)):
            s.run_job(dict(action='duration',duration=value))
            assert tv.config['duration']==value and tv.notice=='ownInterval'
            assert art.rotation.call_args.args[1]=='off'
            art.select_image.reset_mock()
            end=clock[0]+seconds*8
            shown=[]
            while clock[0]<end:
                before=art.select_image.call_count
                tv.run('poll',slides,{})
                if art.select_image.call_count>before:shown.append((clock[0],tv.current_id))
                assert 0<tv.wait()<=ft.POLL
                clock[0]+=tv.wait()
            assert len(shown)==8 and all(b[0]-a[0]==seconds for a,b in zip(shown,shown[1:]))
            assert [cid for _,cid in shown[:4]]==[cid for _,cid in shown[4:]] and len({cid for _,cid in shown[:4]})==4
        tv.config['shuffle']=True
        tv.queue=[]
        order=[]
        for _ in range(40):
            clock[0]+=60
            tv.run('poll',slides,{})
            order.append(tv.current_id)
        assert all(a!=b for a,b in zip(order,order[1:])) and set(order)==set(registry)
        tv.config['shuffle']=False
        # Bij geleidelijke collages bewaakt de app de volgorde, ook bij langere tijden.
        # With gradual collages the app keeps the order, at longer intervals too.
        steps=[dict(slide,changed=1) if i in (1,3) else slide for i,slide in enumerate(slides)]
        art.rotation.return_value=dict(value='3')
        s.run_job(dict(action='duration',duration='3min'))
        assert tv.config['driver']=='tv' and tv.own_interval() is None
        art.rotation.return_value=dict(value='off')
        for shuffle in (False,True):
            tv.config['shuffle']=shuffle
            tv.queue=[]
            order=[]
            for _ in range(24):
                clock[0]+=180
                tv.run('poll',steps,{})
                order.append(tv.current_id)
            assert tv.config['driver']=='app' and tv.own_interval()==180 and set(order)==set(registry)
            for a,b in zip(order,order[1:]):
                assert b not in ('MY_R2','MY_R4') or a=='MY_R'+str(int(b[-1])-1),order
        tv.config['shuffle']=False
        # Uitgezet: de tv neemt het weer over, tenzij hij weigert. / Turned off: the TV takes over again, unless it refuses.
        art.rotation.return_value=dict(value='off')
        tv.run('poll',slides,{})
        assert tv.config['driver']=='app' and tv.refused and tv.mode=='art'
        tv.refused=False
        art.rotation.return_value=dict(value='3')
        tv.run('poll',slides,{})
        assert tv.config['driver']=='tv' and tv.own_interval() is None
        # Een andere volgorde gaat vanzelf en één keer naar de tv. / A changed order reaches the TV by itself, once.
        for accepted in ('3','off'):
            tv.config['shuffle']=not tv.config['shuffle']
            art.rotation.reset_mock()
            art.rotation.return_value=dict(value=accepted)
            tv.run('poll',slides,{})
            asked=art.rotation.call_count
            assert asked and art.rotation.call_args.args[2]==tv.config['shuffle'] and tv.mode=='art'
            tv.run('poll',slides,{})
            assert art.rotation.call_count==asked and tv.config['driver']=='tv'
        tv.config['shuffle']=False
        art.rotation.return_value=dict(value='off')
        s.run_job(dict(action='duration',duration='1min'))
        # Nooit wisselen als er tv wordt gekeken. / Never change slides while someone is watching.
        clock[0]+=60
        art.select_image.reset_mock()
        art.get_artmode.return_value='off'
        tv.run('poll',slides,{})
        assert tv.wait()==ft.POLL
        art.get_artmode.side_effect=['on','off']
        s.state,normal_state=dict(s.state,slides=slides),s.state
        s.operate_tv('poll',{})
        s.state=normal_state
        art.select_image.assert_not_called()
        art.get_artmode.side_effect=None
        art.get_artmode.return_value='on'
    art.get_current.return_value={'content_id':'MY_PERSONAL'}
    art.rotation.return_value=dict(value='3')
    s.run_job(dict(action='duration',duration='3min'))
    assert tv.config['duration']=='3min' and tv.notice=='interval'
    wake.assert_not_called()
    info.side_effect=[('testtv','standby')]+[('testtv','on')]*20
    art.get_artmode.side_effect=['off']+['on']*20
    s.run_job(dict(action='show'))
    wake.assert_called_once()
    art.set_artmode.assert_called_once_with(True)
    assert art.select_image.called and tv.notice=='sent'
    info.side_effect=None
    art.get_artmode.side_effect=None
    assert len(s.state['slides'])>=2
    art.get_thumbnail.side_effect=lambda cid:b'changed'
    tv.run('sync',s.state['slides'][:1],{})
    assert tv.notice=='protected'
    art.delete.assert_not_called()
    art.get_thumbnail.side_effect=lambda cid:cid.encode()
    tv.run('sync',s.state['slides'][:1],{})
    assert art.delete.called and 'MY_PERSONAL' in live
    # Alles van de tv gewist: vraag het na en stuur de reeks opnieuw. / Everything wiped from the TV: ask again and resend the set.
    live.clear()
    art.open.reset_mock()
    tv.run('sync',s.state['slides'][:1],{})
    assert art.open.call_count==3 and live and tv.notice=='sent'
    live.add('MY_PERSONAL')
    # Eén mislukt beeld houdt de rest niet tegen. / One failed image does not hold up the rest.
    def fresh_set(names):
        slides=[]
        for i,name in enumerate(names):
            raw=name.encode()
            (g.OUT/f'frame-{900+i}.jpg').write_bytes(raw)
            slides.append(dict(file=f'frame-{900+i}.jpg',fileHash=hashlib.sha256(raw).hexdigest()))
        return slides
    registry=lambda:g.load(g.DATA/'tv-art-testtv.json',{})
    serial=iter(range(1000,2000))
    lost=[];arrives=False
    def flaky(raw):
        cid=f'MY_{next(serial)}'
        if raw in lost:
            if arrives:live.add(cid)
            raise TimeoutError()
        live.add(cid)
        return cid
    art.upload.side_effect=flaky
    slides=fresh_set(['een','twee','drie'])
    lost[:]=[b'twee']
    tv.run('sync',slides,{})
    assert tv.notice=='partial'
    assert {r['digest'] for r in registry().values()}>={slides[0]['fileHash'],slides[2]['fileHash']}
    lost.clear()
    tv.run('sync',slides,{})
    digests=[r['digest'] for r in registry().values()]
    assert all(digests.count(x['fileHash'])==1 for x in slides)
    # Toch aangekomen zonder bevestiging: niet dubbel sturen en nooit zelf verwijderen.
    # Arrived without confirmation: do not send twice and never delete it automatically.
    slides=fresh_set(['vier','vijf'])
    lost[:]=[b'vier'];arrives=True
    tv.run('sync',slides,{})
    kept=next(c for c,r in registry().items() if r['digest']==slides[0]['fileHash'])
    assert tv.notice!='partial' and registry()[kept]['thumb']==''
    calls=art.upload.call_count
    tv.run('sync',slides,{})
    assert art.upload.call_count==calls
    tv.run('sync',slides[1:],{})
    assert tv.notice=='protected' and kept in live
    # Lukt niets meer, dan stopt de ronde. / When nothing works any more the round stops.
    lost[:]=[b'zes',b'zeven',b'acht'];arrives=False
    calls=art.upload.call_count
    before=s.state
    s.state=dict(s.state,slides=fresh_set(['zes','zeven','acht']))
    s.operate_tv('sync',{})
    s.state=before
    assert art.upload.call_count==calls+2 and tv.notice=='failed' and tv.progress==''
    for i in range(3):(g.OUT/f'frame-{900+i}.jpg').unlink()
    info.return_value=('different','on')
    s.run_job(dict(action='show'))
    assert tv.notice=='failed' and wake.call_count==1
    s.run_job(dict(action='disconnect'))
    assert not tv.config
print('Lokale tv-koppeling, stand-by, upload en selectief opruimen OK')
assert b'400 Bad Request' in request('/make' ,post='{}')
assert b'200 OK' in request('/make',post=json.dumps(g.DEFAULT))
print('Aanmelding en invoer OK / HTTP authentication, preview, settings and input checks OK')
import icloud
from unittest.mock import Mock
from io import BytesIO
def photo(i,date):return dict(id=str(i),date=date,ratio=1)
assert g.shot_date({},'IMG_20261222.jpg')=='2026-12-22'
picks=[photo(1,'2020-12-21'),photo(2,'2017-01-03'),photo(3,'2018-02-11'),photo(4,'2019-07-14'),photo(5,'')]
ordered=g.season_order(picks,{'1':10},12)
assert {p['id'] for p in ordered[:3]}=={'1','2','3'} and ordered[2]['id']=='1'
assert g.season_order(picks,{},7)[0]['id']=='4'
# Elke reeks schudt opnieuw, zonder pas getoonde foto's meteen te herhalen.
# Every batch shuffles again, without repeating recently shown photos right away.
winter=[photo(i,f'20{i%20+10}-{(12,1,2)[i%3]:02}-10') for i in range(80)]
used={str(i):1+i//8 for i in range(80)}
orders=[[p['id'] for p in g.season_order(winter,used,12)] for _ in range(20)]
assert len({tuple(o) for o in orders})==20 and all(max(used[i] for i in o[:8])<=6 for o in orders)
fresh={k:v for k,v in used.items() if int(k)>=20}
assert all({p['id'] for p in g.season_order(winter,fresh,12)[:20]}=={str(i) for i in range(20)} for _ in range(5))
for maximum in range(1,7):
    previous={};sizes=[]
    for _ in range(20):
        plan,previous=g.choose(dict(g.DEFAULT,counts=[maximum],_queue=g.Queue(pool)),previous)
        sizes.append(len(plan))
    assert max(sizes)==maximum and min(sizes)>=(1 if maximum<=2 else 2)
    # Bij hooguit drie foto's blijft drie de norm. / With at most three photos, three stays the norm.
    if maximum in (2,4,5,6):assert all(a!=b for a,b in zip(sizes,sizes[1:]))
# Collages met twee foto's blijven zeldzaam. / Collages of two photos stay rare.
for maximum in range(3,7):
    recent={};sizes=[]
    for _ in range(1000):
        plan,recent=g.choose(dict(g.DEFAULT,counts=[maximum],_queue=g.Queue(pool[:60])),recent)
        sizes.append(len(plan))
    assert 0<sizes.count(2)<=110 and (2,2) not in zip(sizes,sizes[1:]),(maximum,sizes.count(2))
# Een klein album komt helemaal aan bod, zonder losse foto. / A small album is used up, without a lone photo.
for total in range(3,30):
    for maximum in range(3,7):
        config=dict(g.DEFAULT,counts=[maximum],gradual=False,_queue=g.Queue(pool[:total]));recent={};sizes=[]
        while config['_queue']:
            plan,recent=g.choose(config,recent)
            sizes.append(len(plan))
        assert sum(sizes)==total and min(sizes)>=2
plan,_=g.choose(dict(g.DEFAULT,counts=[4],_queue=g.Queue(ordered[:4],quarter=0)),{})
assert len(plan)==4 and sum(p['id'] in ('1','2','3') for p,b in plan)==3
assert {g.quarter(i) for i in [12,1,2]}=={0}
# Verdeling over albums, elke foto hooguit een keer. / Shares per album, every photo at most once.
assert g.spread(dict(a=80,b=20))==dict(a=80,b=20) and g.spread(dict(a=1,b=1,c=1))==dict(a=34,b=33,c=33)
assert g.spread(dict(a=999,b=1,c=1))==dict(a=98,b=1,c=1) and sum(g.spread({i:1 for i in range(30)}).values())==100
def mixed_set(sizes,shares,amount,days=lambda i:'',**options):
    """Photos per album in a set of collages, the way refresh() builds one."""
    photos=[dict(id=f'{k}{i}',group=k,ratio=[.75,1.33,1][i%3],date=days(i)) for k,n in sizes.items() for i in range(n)]
    random.shuffle(photos)
    config=dict(g.DEFAULT,_queue=g.Queue(photos,shares,**options));recent={};scene=None;shown=[]
    for _ in range(amount):
        if not config['_queue']:break
        before=scene and scene['photos'].copy()
        if scene and g.swap(config,scene,recent):shown+=[p for p in scene['photos'] if p not in before]
        else:
            plan,recent=g.choose(config,recent)
            group=[p for p,_ in plan];shown+=group
            scene=dict(photos=group,slots=[p['ratio'] for p in group],left=set(range(len(group))))
    ids=[p['id'] for p in shown]
    assert len(ids)==len(set(ids))
    return {k:sum(p['group']==k for p in shown) for k in sizes}
for shares in (dict(a=70,b=20,c=10),dict(a=34,b=33,c=33),dict(a=5,b=5,c=90)):
    # Ook als een album een enkele dag beslaat. / Also when an album covers a single day.
    for days in (lambda i:'',lambda i:'2025-07-01',lambda i:f'2025-{i%12+1:02}-11'):
        for quarter in (None,0):
            found=mixed_set(dict(a=900,b=300,c=400),shares,60,days,quarter=quarter);total=sum(found.values())
            assert total>60 and all(abs(found[k]*100/total-shares[k])<8 for k in shares),(shares,found)
# Een klein album is op zonder herhaling; de rest houdt de onderlinge verhouding.
# A small album runs out without repeats; the others keep their proportions.
found=mixed_set(dict(a=8,b=900,c=900),dict(a=50,b=40,c=10),60)
assert found['a']==8 and 2.5<found['b']/found['c']<6,found
print('Verdeling over albums zonder dubbele foto’s OK / Shares per album without repeats OK')
for url in ['https://localhost/','https://photos.icloud.com.fake/shared/album/abcdefg','https://icloud.com@127.0.0.1/photos/#abcdefg']:
    try: icloud.token(url);raise AssertionError()
    except ValueError:pass
t=icloud.token('https://photos.icloud.com/shared/album/ABCDEFGHIJKLMNOPQRSTUVWXYZ')
old=icloud.token('https://www.icloud.com/sharedalbum/#B12abcdefg')
record={'recordName':'a','recordType':'CPLMaster','fields':{'resJPEGMedRes':{'value':{'downloadURL':'https://cdn.icloud.com/test'}},'originalCreationDate':{'value':'2021-12-24'}}}
res={'results':[{'anonymousPublicAccess':{'token':'test','databasePartition':'https://p1.icloud.com'},'zoneID':{}}]}
pages=[res,{'zones':[{'records':[record],'moreComing':True,'syncToken':'more'}]},{'zones':[{'records':[]}]}]
buf=BytesIO();Image.new('RGB',(90,130)).save(buf,'JPEG')
with patch.object(icloud,'fetch',side_effect=pages) as call:
    normal=icloud.listing(t,'cloud')
    assert normal[0]['date']=='2021-12-24' and call.call_count==3
with patch.object(icloud,'fetch',side_effect=[{'photos':[{'photoGuid':'p','derivatives':{'x':{'checksum':'z','width':5,'height':5}}}]},{'items':{'z':{'url_location':{'url':'https://cdn.icloud.com/test'}}}}]):
    assert icloud.legacy(old)['p'][2].endswith('/test')
# De ene link van eerdere versies wordt een album met naam. / The single link of earlier versions becomes a named album.
g.save(g.DATA/'settings.json',{k:v for k,v in dict(g.DEFAULT,source='icloud').items() if k not in ('clouds','mix')})
(g.DATA/'album.key').write_text(t)
s.load_library();s.cfg=s.read_settings()
assert [(a['name'],a['key']) for a in s.library.values()]==[('Mijn iCloud-album',t)]
assert s.cfg['source']=='icloud' and s.cfg['clouds']==list(s.library) and not (g.DATA/'album.key').exists()
s.load_library();assert len(s.library)==1
main=s.cfg['clouds'][0]
s.making.jobs.clear()
assert b'200 OK' in request('/make',post=json.dumps(s.cfg))
assert t.encode() not in request('/state') and b'Mijn iCloud-album' in request('/state')
with patch.object(icloud,'fetch',side_effect=pages+[buf.getvalue()]):
    s.refresh()
    assert s.state['used']==1
with patch.object(icloud,'fetch',side_effect=TimeoutError()):
    stamp=s.state['stamp'];s.refresh();assert stamp==s.state['stamp']
# Google Foto's: korte en lange link, bladeren, geen video's. / Short and long link, paging, no videos.
import gphotos
for url in ['https://photos.google.com/album/abcdefghijkl','https://photos.google.com/share/AF1QipAbcdefgh','https://photos.app.goo.gl.fake/AbCdEf123456','https://photos.google.com.fake/share/AF1QipAbcdefgh?key=abcdefgh']:
    try: icloud.token(url);raise AssertionError(url)
    except ValueError:pass
android=icloud.token(' https://photos.app.goo.gl/AbCdEf123456 ')
assert android=='google:AbCdEf123456' and icloud.token('https://photos.google.com/share/AF1QipAbcdefgh?pli=1&key=Key_12345')=='google:AF1QipAbcdefgh:Key_12345'
def google_reply(items,after=''):
    return b")]}'\n\n"+json.dumps([['wrb.fr','snAcKc',json.dumps([None,items,after,['AF1QipAbcdefgh','Reis']]),None],['di',9]]).encode()
base='https://lh3.googleusercontent.com/pw/'
first=[['g1',[base+'one',4000,3000],1784930400000,'same1',7200000,1784930500000,{'1':[]}],['g2',[base+'film',1920,1080],1784930400000,'same2',0,0,{gphotos.VIDEO:[5000]}]]
later=[['g3',[base+'old',800,600],-86400000,'same3',0,0]]
calls=[]
def google_net(op,url,body):
    calls.append(body)
    if 'goo.gl' in url:return b'https://consent.google.com/m?continue=https%3A%2F%2Fphotos.google.com%2Fshare%2FAF1QipAbcdefgh%3Fkey%3DKey_12345'
    assert url==gphotos.PAGE
    return google_reply(later) if json.loads(body[0][0][1])[1] else google_reply(first,'next')
with patch.object(icloud.local_net,'request',side_effect=google_net):found=icloud.listing(android,'cloud')
assert [json.loads(c[0][0][1]) for c in calls[1:]]==[['AF1QipAbcdefgh',None,None,'Key_12345'],['AF1QipAbcdefgh','next',None,'Key_12345']]
assert [(p['date'],p['same'],p['url']) for p in found]==[('2026-07-24','same1',base+'one'+gphotos.SIZE),('1969-12-31','same3',base+'old'+gphotos.SIZE)]
# Een storing halverwege levert nooit een half album op. / A failure halfway never yields half an album.
with patch.object(icloud.local_net,'request',side_effect=[b'https://photos.google.com/share/AF1QipAbcdefgh?key=Key_12345',google_reply(first,'next'),b")]}'\n\n[[\"er\",null,null,null,null,400]]"]):
    try:icloud.listing(android,'cloud');raise AssertionError()
    except ValueError:pass
print('Google Foto’s OK / Google Photos OK')
print('Seizoen en iCloud OK / season, fallback, cloud pagination, cache, legacy, credential redaction and errors OK')

# A guest album must never replace the normal album credentials.
s.making.jobs.clear()
def guest_request(link):
    return request('/control',post=json.dumps(dict(action='guest',link=link,guestMax=5)))
assert b'400 Bad Request' in guest_request('https://example.com/album')
assert b'200 OK' in guest_request('https://www.icloud.com/sharedalbum/#'+old)
import storage as disk
def fixture(j,kind='guest'):
    return dict(id=g.hashlib.sha256(str(j).encode()).hexdigest(),same=str(j),album='fixture',kind=kind,
                date='',name=str(j)+'.jpg',url='https://cdn.icloud.com/test')
def demo(photo):
    stream=BytesIO()
    Image.new('RGB',(90,130),tuple(bytes.fromhex(photo['id'][:6]))).save(stream,'JPEG')
    return stream.getvalue()
guest_photos=[fixture(i) for i in range(8)]
s.counts[main]=1
with patch.object(icloud,'listing',return_value=guest_photos) as fetch,patch.object(icloud,'download',side_effect=demo) as download:
    s.run_job(s.making.jobs[-1].copy());s.making.jobs.clear()
    assert fetch.call_args.args[:2]==(old,'guest')
    assert s.state['guestCloud'] and s.state['guestAll'] and s.state['used']==8
    assert len(s.state['slides'])<8 and s.guest_key.read_text()==old
    assert old.encode() not in request('/state') and s.library[main]['key']==t
    guest_photos.append(fixture(8))
    s.run_job(dict(action='sync'))
    assert download.call_count==9
    assert s.state['used']==9 and fetch.call_args.args[0]==old
with patch.object(icloud,'listing',side_effect=TimeoutError()):
    stamp=s.state['stamp'];s.refresh(True,[],3,'unavailable')
    assert s.state['stamp']==stamp and s.guest_key.read_text()==old
with patch.object(icloud,'listing',return_value=normal) as fetch:
    s.run_job(dict(action='resume',ids=[]))
    assert fetch.call_args.args[0]==t and not s.state['guest'] and not s.guest_key.exists()
print('iCloud visitestand, nieuwe foto’s en herstel OK')
assert not disk.size(disk.ROOTS['guest'])
assert b'401 Unauthorized' in request('/storage',False)
assert b'200 OK' in request('/storage')
assert b'400 Bad Request' in request('/control',post=json.dumps(dict(action='storage',options=dict(disk.DEFAULTS,cloud=-1))))
baseline={p.name:p.read_bytes() for p in g.OUT.glob('*.jpg')}
original=g.SRC/'1.png'
original_bytes=original.read_bytes()
unknown=disk.ROOTS['guest']/'family.jpg'
unknown.write_bytes(original_bytes)
link=unknown.with_name('a'*64+'.cache')
link.symlink_to(original)
disk.configure(dict(disk.DEFAULTS,guest=1))
def large(photo):return b'x'*430000
first=disk.materialize(fixture(30),set(),large)
second=disk.materialize(fixture(31),set(),large)
disk.materialize(fixture(30),set(),large)
third=disk.materialize(fixture(32),set(),large)
assert first.exists() and not second.exists() and third.exists()
third.write_bytes(original_bytes)
disk.maintain(manual=True,clear=True)
assert not first.exists() and link.is_symlink() and third.read_bytes()==unknown.read_bytes()==original_bytes
assert original.read_bytes()==original_bytes and disk.report()['protected']>=len(original_bytes)*2
assert baseline=={p.name:p.read_bytes() for p in g.OUT.glob('*.jpg')}
disk.configure(dict(disk.DEFAULTS,auto=False,guest=1))
expired=disk.materialize(fixture(40),set(),large)
with patch.object(disk.time,'time',return_value=g.time.time()+86400*8):
    assert disk.maintain()==0 and expired.exists()
    assert disk.maintain(manual=True)==430000 and not expired.exists()
disk.configure(disk.DEFAULTS)
with patch.object(disk,'free',return_value=1):
    try:s.refresh(True);raise AssertionError()
    except disk.Full:pass
assert baseline=={p.name:p.read_bytes() for p in g.OUT.glob('*.jpg')}
with patch.object(icloud,'listing',return_value=[fixture(i,'cloud') for i in range(500)]),patch.object(icloud,'download',side_effect=demo) as get:
    s.cfg.update(amount=1,counts=[5])
    s.refresh(True)
    assert 2<=get.call_count==s.state['used']<=5
# Een iPhone-JPEG met extra beeld werkt; een kapotte foto houdt de rest niet tegen.
# Eén mislukte download stopt de reeks niet, een weggevallen verbinding wel. / One failed download does not stop the set, a lost connection does.
s.cfg.update(amount=2,counts=[2])
def patchy(url,body=None):
    if url=='801':raise ConnectionError()
    return demo(fixture(int(url)))
trip=[dict(fixture(j,'cloud'),url=str(j)) for j in range(800,806)]
with patch.object(icloud,'listing',return_value=trip),patch.object(icloud,'fetch',side_effect=patchy):s.refresh(True)
assert len(s.state['slides'])==2 and trip[1]['id'] not in s.state['ages']
stamp=s.state['stamp']
gone=[dict(fixture(j,'cloud'),url='801') for j in range(810,820)]
with patch.object(icloud,'listing',return_value=gone),patch.object(icloud,'fetch',side_effect=patchy) as get:
    try:s.refresh(True);raise AssertionError('no stop')
    except icloud.Unavailable:pass
    assert get.call_count==s.LOST and s.state['stamp']==stamp
# Een download die de index niet meer kent, blijft bewaard en blokkeert niets. / A download the index forgot is kept and blocks nothing.
for content,kept in ((b'other',1),(demo(fixture(830)),0)):
    lost=fixture(830,'cloud');place=disk.ROOTS['cloud']/(lost['id']+'.cache')
    index=disk.load(disk.INDEX,{});index.get('cloud',{}).pop(place.name,None);disk.save(disk.INDEX,index)
    place.write_bytes(content)
    assert disk.materialize(lost,set(),demo)==place and disk.cached(lost)==place
    aside=list(place.parent.glob(place.name+'.*.old'))
    assert len(aside)==kept and all(p.read_bytes()==b'other' for p in aside)
    for p in aside:p.unlink()
# Een kleurprofiel wordt omgezet naar sRGB, een kapot profiel houdt niets tegen. / A colour profile is converted to sRGB, a broken one stops nothing.
from PIL import ImageCms
def upright(profile,mode='RGB'):
    im=Image.new(mode,(8,8));im.paste(im.getpixel((0,0)) if mode=='P' else (200,60,60) if mode=='RGB' else 90,(0,0,8,8))
    im.info['icc_profile']=profile
    return g.designs.upright(im)
srgb=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
assert max(abs(a-b) for a,b in zip(upright(srgb).getpixel((0,0)),(200,60,60)))<=2
# Wissel de rode en groene kleur van het profiel om. / Swap the red and green primaries of the profile.
swapped=srgb.replace(b'rXYZ',b'tmpX').replace(b'gXYZ',b'rXYZ').replace(b'tmpX',b'gXYZ')
red,green,_=upright(swapped).getpixel((0,0))
assert green>red
for profile,mode in ((b'broken','RGB'),(srgb,'P'),(srgb,'L')):
    out=upright(profile,mode)
    assert out.mode=='RGB' and 'icc_profile' not in out.info
# An iPhone JPEG with an extra image works; a broken photo never stops the others.
def mpo():
    stream=BytesIO();im=Image.new('RGB',(90,130),'red')
    im.save(stream,'MPO',save_all=True,append_images=[im.resize((45,65))])
    return stream.getvalue()
album=[dict(fixture(j,'cloud'),url=str(j)) for j in range(700,711)]
def body(url):
    return b'broken' if url in ('700','705') else mpo() if url=='703' else demo(fixture(int(url)))
for seasonal in (True,False):
    for limit in (1,5):
        s.cfg.update(amount=16,counts=[limit],seasonal=seasonal,layout='Zwevend')
        with patch.object(icloud,'listing',return_value=album),patch.object(icloud,'fetch',side_effect=body):s.refresh(True)
        assert s.state['used']==9 and s.status['bad']==2 and not s.status['message']
        assert sum(x['n'] for x in s.state['slides'])>=9 and all(x['n'] for x in s.state['slides'])
stamp=s.state['stamp']
broken=[dict(fixture(j,'cloud'),url='700') for j in range(720,725)]
with patch.object(icloud,'listing',return_value=broken),patch.object(icloud,'fetch',side_effect=body):s.refresh(True)
assert s.state['stamp']==stamp and 'Geen leesbare' in s.status['message']
s.cfg.update(amount=1,counts=[5],seasonal=True,layout='Strak')
print('Opslaglimieten, selectieve downloads, bronbescherming en opruimen OK')
# Meerdere albums op naam / Several named albums
def album(action,**kw):
    s.making.jobs.clear()
    return request('/control',post=json.dumps(dict(action=action,**kw)))
state_now=lambda:json.loads(request('/state').split(b'\r\n\r\n',1)[1])
kids='https://www.icloud.com/sharedalbum/#'+old
for bad,reason in [(dict(name=' ',link=kids),b'name'),(dict(name='mijn ICLOUD-album',link=kids),b'taken'),(dict(name='Kids',link='https://example.com/'),b'link'),
                   (dict(name='Kids'),b'link'),(dict(name='Kids',link='https://photos.icloud.com/shared/album/'+t),b'known')]:
    answer=album('albumAdd',**bad)
    assert b'400 Bad Request' in answer and answer.endswith(b'\r\n\r\n'+reason),reason
assert b'401 Unauthorized' in request('/control',False,json.dumps(dict(action='albumAdd',name='Kids',link=kids)))
assert b'200 OK' in album('albumAdd',name='Android',link='https://photos.app.goo.gl/AbCdEf123456')
third=list(s.library)[-1]
shown=next(a for a in state_now()['clouds'] if a['id']==third)
assert shown['google'] and s.library[third]['key']==android and b'AbCdEf123456' not in request('/state')
assert b'200 OK' in album('albumRemove',id=third)
assert b'200 OK' in album('albumAdd',name=' Kids  2026 ',link=kids) and s.making.jobs[-1]['action']=='count'
second=next(i for i in s.library if i!=main)
assert g.load(s.ALBUMS,{})[second]==dict(name='Kids 2026',key=old) and s.cfg['clouds']==[main]
shared=[dict(fixture(j,'cloud')) for j in (800,801,802)]
# Dezelfde foto in twee albums telt een keer. / A photo in two albums counts once.
albums={t:shared,old:[dict(fixture(803,'cloud')),dict(shared[0],id='f'*64)]}
stamp=s.state['stamp']
with patch.object(icloud,'listing',side_effect=lambda key,kind:albums[key]) as fetch,patch.object(icloud,'download',side_effect=demo):
    s.run_job(s.making.jobs[-1].copy())
    assert s.counts[second]==2 and s.state['stamp']==stamp and [c.args[0] for c in fetch.call_args_list]==[old]
    assert {a['name']:a['photos'] for a in state_now()['clouds']}['Kids 2026']==2
    s.making.jobs.clear()
    for wrong in ([],['onbekend'],[main,main],'x'):
        assert b'400 Bad Request' in request('/make',post=json.dumps(dict(s.cfg,clouds=wrong,mix={i:100 for i in wrong if i!=main} if wrong!=[main,main] else {main:100})))
    for wrong in ({},{main:100},{main:60,second:60},{main:100,second:0},{main:50.0,second:50},[50,50]):
        assert b'400 Bad Request' in request('/make',post=json.dumps(dict(s.cfg,clouds=[main,second],mix=wrong)))
    assert b'200 OK' in request('/make',post=json.dumps(dict(s.cfg,amount=16,clouds=[second,main],mix={second:25,main:75})))
    assert s.cfg['clouds']==[main,second] and list(s.cfg['mix'].items())==[(main,75),(second,25)]
    s.run_job(s.making.jobs[-1].copy())
    assert s.status['total']==4 and s.state['used']==4
    # De gedeelde foto telt bij het album dat hem het hardst nodig heeft. / The shared photo counts for the album that needs it most.
    assert state_now()['mixed']=={main:2,second:2} or state_now()['mixed']=={main:3,second:1},state_now()['mixed']
    assert {'f'*64,shared[0]['id']}<=set(s.state['ages'])
    stamp=s.state['stamp'];s.refresh();assert s.state['stamp']==stamp
    s.cfg['mix']={main:60,second:40};s.refresh();assert s.state['stamp']>stamp
    assert b'200 OK' in album('albumRename',id=second,name='Jarig') and s.library[second]['name']=='Jarig'
    assert b'400 Bad Request' in album('albumRename',id='onbekend',name='x') and b'400 Bad Request' in album('albumRemove',id=[])
    # Een onbereikbaar album laat de reeks staan, behalve bij een nieuwe opdracht.
    # An unreachable album keeps the slideshow, unless a new one is requested.
    stamp=s.state['stamp'];kept=albums.pop(old)
    s.refresh();assert s.state['stamp']==stamp and 'Jarig' in s.status['message'] and s.counts[second]==-1 and len(s.catalog)==3
    s.refresh(True);assert s.state['stamp']>stamp and s.state['used']==3 and not s.status['message']
    albums[old]=kept
    s.refresh();assert s.state['used']==4
    # Verwijderen haalt alleen dat album weg. / Removing takes away that album only.
    assert b'200 OK' in album('albumRemove',id=second) and s.making.jobs[-1]['action']=='albums'
    assert list(s.library)==[main]==s.cfg['clouds'] and s.read_settings()['clouds']==[main] and s.cfg['mix']=={main:100}
    s.run_job(s.making.jobs[-1].copy())
    assert s.state['used']==3 and old.encode() not in s.ALBUMS.read_bytes()
    stamp=s.state['stamp']
    album('albumRemove',id=main);s.run_job(s.making.jobs[-1].copy())
    assert s.state['stamp']==stamp and s.status['message'].startswith('Voeg') and not s.library
    album('albumAdd',name='Reizen',link='https://photos.icloud.com/shared/album/'+t);s.run_job(s.making.jobs[-1].copy())
    assert s.status['message'].startswith('Kies') and s.state['stamp']==stamp
    s.making.jobs.clear();s.cfg=s.shared_out(dict(s.cfg,amount=1,clouds=list(s.library)))
# Zonder bewaarde verdeling krijgt elk album evenveel. / Without saved shares every album gets the same.
assert s.shared_out(dict(clouds=['a','b'],mix={}))['mix']==dict(a=50,b=50) and s.shared_out(dict(clouds=[],mix=dict(a=100)))['mix']=={}
from PIL import ImageDraw
# Dezelfde foto, door Apple per album anders opgeslagen, verschijnt een keer. Een foto die erop lijkt blijft.
# The same photo, stored differently per album, appears once. A photo that merely resembles it stays.
def scenery(shift,size,quality):
    im=Image.linear_gradient('L').resize((600,400)).convert('RGB')
    ImageDraw.Draw(im).ellipse((100+shift,80,300+shift,280),fill='orange')
    stream=BytesIO();im.resize(size).save(stream,'JPEG',quality=quality);return stream.getvalue()
files={'900':scenery(0,(600,400),95),'901':scenery(0,(300,200),60),'902':scenery(60,(600,400),95)}
taken=lambda j:dict(fixture(j,'cloud'),date='2025-07-01',url=str(j))
folders={'key-a':[taken(900)],'key-b':[taken(901),taken(902)]}
with patch.dict(s.library,{'a':dict(name='A',key='key-a'),'b':dict(name='B',key='key-b')},clear=True),patch.object(icloud,'listing',side_effect=lambda key,kind:folders[key]),patch.object(icloud,'download',side_effect=lambda p:files[p['url']]):
    before=s.cfg;s.cfg=dict(before,amount=16,clouds=['a','b'],mix=dict(a=50,b=50))
    s.refresh(True)
    assert s.state['used']==2 and s.status['bad']==0 and sum(s.state['mixed'].values())==2,s.state
    assert {taken(j)['id'] for j in (900,901,902)}<=set(s.state['ages'])
    s.cfg=before
print('Meerdere albums, namen, samenvoegen en verwijderen OK / Several albums OK')
# De volgende reeks komt rustig vooraf klaar te staan. / The next set is prepared calmly, well ahead.
s.cfg=dict(g.DEFAULT,amount=6,hours=24,counts=[4])
local=[dict(p) for p in pool[:80]]
current_photos=local.copy()
real_time=g.time.time
shift=[0.]
def digests():return [g.hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(g.OUT.glob('frame-*.jpg'))]
def waiting():return sorted(p.name for root in (g.OUT,g.DATA) for p in root.glob('.next-*'))
def restart():
    s.queue=g.load(s.QUEUE,None);s.queue_ready=False;s.catalog={}
def fill(limit=20):
    steps=0
    while s.queue_delay() is not None:
        assert steps<limit
        shift[0]+=s.queue_delay()
        s.run_job(dict(action='queue'));steps+=1
    return steps
with patch.object(s,'scan',side_effect=lambda *a,**k:([dict(p) for p in current_photos],[],0)),\
     patch.object(s.time,'time',side_effect=lambda:real_time()+shift[0]):
    for seasonal,layout in ((True,'Speels'),(False,'Afwisselend')):
        s.cfg.update(seasonal=seasonal,layout=layout)
        s.run_job(dict(action='make'))
        shown=digests();stamp=s.state['stamp']
        assert len(shown)==6 and state_now()['next']==dict(ready=0,total=6,done=False)
        # Twee uur tussen de collages, dus na twaalf uur klaar. / Two hours apart, so ready after twelve hours.
        assert 7100<s.queue_delay()<=7200
        shift[0]+=s.queue_delay()
        s.run_job(dict(action='queue'))
        assert digests()==shown and s.state['stamp']==stamp and len(waiting())==2 and 7100<s.queue_delay()<=7200
        # Een herstart gaat verder waar de app was. / A restart continues where the app was.
        restart();assert s.queue_delay() is None
        s.run_job({});assert len(s.queue['run']['slides'])==1
        with patch.object(s,'paint',wraps=g.paint) as painted:
            assert fill()==5 and painted.call_count==5
            assert 11.9*3600<s.time.time()-stamp<12.1*3600
            assert state_now()['next']['done'] and digests()==shown and len(waiting())==12
            s.run_job({});assert s.state['stamp']==stamp
            ready=[x['fileHash'] for x in s.queue['run']['slides']]
            shift[0]+=12.1*3600
            s.run_job({})
            # Omschakelen maakt geen enkele collage. / The changeover makes no collage at all.
            assert painted.call_count==5
        assert digests()==ready==[x['fileHash'] for x in s.state['slides']] and ready!=shown
        assert not waiting() and s.state['stamp']>stamp and s.state['signature'] and not s.queue['done']
        assert all((x.get('changed') is None or 1<=x['changed']<=2) for x in s.state['slides'])
    # Extra foto's: de reeks blijft staan tot de nieuwe compleet is. / Extra photos: the set stays until the new one is complete.
    s.run_job(dict(action='queue'));shown=digests();stamp=s.state['stamp']
    current_photos.extend(dict(p) for p in pool[80:84])
    s.run_job({})
    assert s.queue['changed'] and not s.queue['run']['slides'] and not waiting() and digests()==shown and s.queue_delay()<=s.REST
    s.run_job(dict(action='queue'))
    current_photos.append(dict(pool[84]))
    s.run_job({});assert len(s.queue['run']['slides'])==1
    fill();assert digests()==shown
    s.run_job({});assert digests()!=shown and s.state['stamp']>stamp and s.queue['changed']
    # Een verwijderde foto verdwijnt ook uit wat klaarstaat. / A removed photo leaves the prepared set too.
    s.run_job(dict(action='queue'));gone=s.queue['run']['used'][0]
    current_photos[:]=[p for p in current_photos if p['id']!=gone]
    s.run_job({});assert gone not in s.queue['ids'] and not waiting()
    fill();s.run_job({});assert not s.queue['changed']
    # Aangepaste bestanden komen nooit op de tv. / Files that were changed never reach the TV.
    fill();shown=digests();(g.OUT/'.next-002').write_bytes(b'other')
    shift[0]+=86400
    s.run_job({});assert digests()==shown and not s.queue['done'] and s.queue_delay()<=s.REST
    # Onderbroken omschakelen wordt afgemaakt. / An interrupted changeover is completed.
    fill();ready=[x['fileHash'] for x in s.queue['run']['slides']]
    for number in (1,2):(g.OUT/f'.next-{number:03}').replace(g.OUT/f'frame-{number:03}.jpg')
    restart();s.run_job({});assert digests()==ready
    # Een mislukte collage wacht op de volgende controle. / A failed collage waits for the next check.
    before=json.dumps(s.queue)
    with patch.object(s,'paint',side_effect=OSError()):
        try:s.run_job(dict(action='queue'));raise AssertionError()
        except OSError:pass
    assert json.dumps(s.queue)==before and s.queue_delay() is None and not list(g.OUT.glob('.render-*'))
    s.run_job({});assert s.queue_delay() is not None
    # Nieuwe instellingen of visite gooien de wachtrij weg. / New settings or guests discard the queue.
    s.run_job(dict(action='queue'));assert waiting()
    s.cfg.update(amount=1)
    s.run_job(dict(action='make'));assert not waiting() and s.queue['run']['c']['amount']==1
    s.run_job(dict(action='queue'));assert waiting()
    s.run_job(dict(action='guest',ids=[current_photos[0]['id']]));assert not waiting() and s.queue is None and state_now()['next'] is None
    s.run_job({});assert s.queue is None
    s.run_job(dict(action='resume',ids=[]));assert s.queue and not s.state['guest']
    # Nieuwe foto's gaan voor, ook buiten het seizoen. / New photos come first, also outside the season.
    s.state['ages']={}
    s.ARRIVALS.unlink(missing_ok=True);s.arrivals=dict(known={},new=[])
    month=s.datetime.now().month
    off=f'2020-{(month+5)%12+1:02}-10';now_=f'2020-{month:02}-10'
    base=[dict(p,date=now_) for p in pool[100:300]]
    added=[dict(p,date=off) for p in pool[300:320]]
    for seasonal in (True,False):
        current_photos[:]=base
        s.cfg=dict(g.DEFAULT,amount=3,counts=[4],seasonal=seasonal,album=str(seasonal))
        s.run_job(dict(action='make'));assert not s.arrivals['new']
        current_photos[:]=base+added
        s.run_job({});assert len(s.arrivals['new'])==20
        restart();s.arrivals=g.load(s.ARRIVALS,None);s.run_job({})
        fill();s.run_job({})
        ids={p['id'] for p in added};shown_ids=set(s.state['ages'])
        first_used=shown_ids&ids
        assert first_used and s.state['used']==len(first_used),(s.state['used'],len(first_used))
        # De rest volgt in de volgende reeks, daarna is alles weer gewoon. / The rest follow, then everything is normal again.
        for _ in range(9):
            fill();shift[0]+=86400;s.run_job({})
        assert ids<=set(s.state['ages']) and not s.newcomers(current_photos)
        s.run_job({});assert not s.arrivals['new']
        added=[dict(p,date=off) for p in pool[320:340]]
# Ook met iCloud, waar links steeds veranderen en het album kan wegvallen.
# With iCloud too, where links keep changing and the album may be unreachable.
g.save(s.ALBUMS,{'a':dict(name='A',key=t)});s.load_library()
s.cfg=s.shared_out(dict(g.DEFAULT,source='icloud',clouds=['a'],amount=3,counts=[3]))
round_=[0]
def fresh_links(key,kind):
    round_[0]+=1
    return [dict(fixture(j,'cloud'),url=str(round_[0])) for j in range(900,940)]
def expiring(photo):
    assert photo['url']==str(round_[0])
    return demo(photo)
with patch.object(icloud,'listing',side_effect=fresh_links) as listed,patch.object(icloud,'download',side_effect=expiring),\
     patch.object(s.time,'time',side_effect=lambda:real_time()+shift[0]):
    s.run_job(dict(action='make'))
    while not s.queue['done']:
        s.run_job(dict(action='queue'));s.run_job({})
    ready=[x['fileHash'] for x in s.queue['run']['slides']]
    shift[0]+=86400;listed.side_effect=TimeoutError()
    s.run_job({});assert digests()==ready
# Ook een klaargezette reeks houdt de verdeling en toont geen foto dubbel, na elke herstart.
# A prepared set keeps the shares too and never repeats a photo, across restarts.
g.save(s.ALBUMS,{'a':dict(name='A',key='key-a'),'b':dict(name='B',key='key-b')});s.load_library()
s.cfg=dict(g.DEFAULT,source='icloud',clouds=['a','b'],mix=dict(a=75,b=25),amount=12,counts=[4])
def pair(key,kind):
    # De helft van b staat ook in a, met een ander kenmerk. / Half of b is in a as well, under another checksum.
    numbers=range(1000,1060) if key=='key-a' else range(1045,1075)
    return [dict(fixture(f'{key}{j}','cloud'),url=str(j)) for j in numbers]
def vivid(photo):
    stream=BytesIO();Image.frombytes('RGB',(4,4),random.Random(photo['url']).randbytes(48)).resize((120,120),0).save(stream,'JPEG')
    return stream.getvalue()
with patch.object(icloud,'listing',side_effect=pair) as listed,patch.object(icloud,'download',side_effect=vivid),\
     patch.object(s.time,'time',side_effect=lambda:real_time()+shift[0]):
    s.run_job(dict(action='make'))
    number={fixture(f'{key}{j}')['id']:j for key in ('key-a','key-b') for j in range(1000,1075)}
    def check(run,mixed):
        assert len({number[i] for i in run['used']})==len(run['used'])==sum(mixed.values())
        assert abs(mixed['a']/len(run['used'])-.75)<.12,mixed
    while not s.queue['done']:
        restart();s.run_job({});s.run_job(dict(action='queue'))
    run=s.queue['run'];check(run,run['mixed'])
    shift[0]+=86400;listed.side_effect=TimeoutError()
    s.run_job({});assert s.state['mixed']==run['mixed'] and state_now()['mixed']==run['mixed']
    # Een andere verdeling maakt wat klaarstond ongeldig. / Other shares make the prepared set outdated.
    listed.side_effect=pair;s.run_job({});s.run_job(dict(action='queue'));assert waiting()
    s.cfg=dict(s.cfg,mix=dict(a=20,b=80))
    s.run_job({});assert not waiting() and s.queue['run']['c']['mix']==dict(a=20,b=80)
def shared_photo(j,group):return dict(fixture(j,'cloud'),group=group,twins=[])
s.state['ages']={};s.arrivals=dict(known={},new=[])
s.note_arrivals([shared_photo(1,'a'),shared_photo(2,'a')],['a','b']);assert not s.arrivals['new']
# Een ander album met dezelfde foto levert niets nieuws op, een eerste keuze evenmin.
# Another album with the same photo brings nothing new, nor does an album chosen for the first time.
s.note_arrivals([shared_photo(1,'b'),shared_photo(5,'c')],['b','c']);assert not s.arrivals['new']
s.note_arrivals([shared_photo(1,'a'),shared_photo(3,'b')],['a','b']);assert s.arrivals['new']==['3']
s.drop_queue()
print('Wachtrij: vooraf maken, omschakelen, herstart en wijzigingen OK / Queue OK')
# An oversized replacement never touches current output, even after staging starts.
baseline={p.name:p.read_bytes() for p in g.OUT.glob('*.jpg')}
disk.configure(dict(disk.DEFAULTS,total=1))
with patch.object(icloud,'listing',return_value=normal),patch.object(icloud,'download',side_effect=demo),patch.object(s,'render_bytes',side_effect=[b'x'*200000,b'y'*1100000]):
    try:s.refresh(True);raise AssertionError()
    except disk.Full:pass
assert baseline=={p.name:p.read_bytes() for p in g.OUT.glob('*.jpg')}
assert not list(g.OUT.glob('.render-*')) and not list(g.DATA.glob('.render-*'))
disk.configure(disk.DEFAULTS)
temp=disk.Batch()
temp.add(g.OUT/'frame-001.jpg',b'staged')
foreign=g.OUT/'.render-unknown'
foreign.write_bytes(original_bytes)
assert disk.maintain(manual=True)>=6 and foreign.read_bytes()==original_bytes
assert not temp.items[0][0].exists()
print('Totaalbudget en herstel na afgebroken reeks OK')
for folder in ('#recycle','@eaDir','Vakantie/@eaDir/IMG.jpg','#zomer'):
    (g.SRC/folder).mkdir(parents=True,exist_ok=True)
    Image.new('RGB',(50,40),(len(folder),200,9)).save(g.SRC/folder/'weg.jpg')
found,albums,_=g.scan('')
assert '#zomer' in albums and not {'#recycle','@eaDir','Vakantie'}&set(albums)
assert {p['path'].parent.name for p in found if p['path'].name=='weg.jpg'}=={'#zomer'}
print('Prullenbak en systeemmappen overgeslagen / Recycle bin and system folders skipped OK')
# Beide werkers lopen los van elkaar en opdrachten wachten netjes. / Both workers run apart and commands wait their turn.
import threading,time
state_now=lambda:json.loads(request('/state').split(b'\r\n\r\n',1)[1])
def until(check):
    end=time.monotonic()+90
    while not check():
        assert time.monotonic()<end,state_now()
        time.sleep(.005)
class Stop(BaseException):pass
def start(*targets):
    """Run the workers until close() is called."""
    ended=[]
    def quiet(target):
        try:target()
        except Stop:pass
    def pause(wait):
        def waiting(timeout=None):
            # Wacht echt, zodat een gemiste opdracht opvalt. / Really wait, so a missed job shows up.
            end=time.monotonic()+(float('inf') if timeout is None else timeout)
            while not wait(.01) and time.monotonic()<end:
                if ended:raise Stop
            if ended:raise Stop
        return waiting
    patches=[patch.object(lane.trigger,'wait',side_effect=pause(lane.trigger.wait)) for lane in (s.making,s.sending)]
    for change in patches:change.start()
    threads=[threading.Thread(target=quiet,args=(target,),daemon=True) for target in targets]
    for thread in threads:thread.start()
    def close():
        ended.append(1)
        for thread in threads:
            thread.join(90);assert not thread.is_alive()
        for change in patches:change.stop()
        s.making.running=s.sending.running=None
        s.making.stop=False
    return close
def control(action,**kw):
    answer=request('/control',post=json.dumps(dict(action=action,**kw)))
    assert b'200 OK' in answer,(action,answer)
# Een kleine bron, zodat een trage testserver niet op het inlezen wacht. / A small source, so a slow test server does not wait for the scan.
def few(*a,**k):return [dict(p) for p in pool[:80]],[],0
def make(**kw):
    answer=request('/make',post=json.dumps({**g.DEFAULT,**kw}))
    assert b'200 OK' in answer,answer
s.making.jobs.clear();s.sending.jobs.clear();s.outcome.clear();s.drop_queue()
s.cfg=dict(g.DEFAULT,amount=3);s.state.update(guest=[],guestAll=False,guestCloud=False)
gate=threading.Semaphore(0);painted=[];real_paint=g.paint
def slow_paint(plan,color,c,**kw):
    painted.append(c['amount']);assert gate.acquire(timeout=90)
    return real_paint(plan,color,c,**kw)
done=[]
with patch.object(s,'scan',few),patch.object(s.tv,'config',{}),patch.object(s,'paint',side_effect=slow_paint),patch.object(s,'queue_due',return_value=False),\
     patch.object(s,'count_albums',side_effect=lambda skip=():done.append('count')),patch.object(s.storage,'maintain',side_effect=lambda **k:done.append('clean' if k.get('manual') else 'auto') or 0):
    close=start(s.make_sets,s.serve_tv)
    until(lambda:s.making.running is None)
    painted.clear();done.clear();stamp=s.state['stamp'];before=s.state['slides']
    make(amount=5)
    until(lambda:painted==[5])
    # Tijdens het maken blijft alles bereikbaar. / Everything stays available while a set is made.
    now=state_now()
    assert now['busy'] and now['jobs']==['make'] and not now['waiting'] and not now['tvBusy'] and now['step']['key']=='collage'
    assert len(json.loads(request('/photos').split(b'\r\n\r\n',1)[1]))==80 and b'image/jpeg' in request('/'+before[0]['file'])
    control('clean');control('sync');control('sync')
    assert state_now()['waiting']==['clean','sync'] and state_now()['jobs']==['make','clean','sync']
    control('albumAdd',name='Tussendoor',link='https://www.icloud.com/sharedalbum/#B12tussendoor')
    done.clear();gate.release()
    # Een nieuw album telt tussen twee collages, opruimen wacht op de reeks. / A new album is counted between two slides, cleaning waits.
    until(lambda:len(painted)==2)
    assert done==['count'] and state_now()['waiting']==['clean','sync']
    # Een nieuwe reeks vervangt de lopende; de tv-opdracht blijft staan. / A new set replaces the current one; the TV sync is kept.
    make(amount=2)
    assert state_now()['waiting']==['clean','make'] and s.making.jobs[-1]['push']
    gate.release()
    until(lambda:painted==[5,5,2])
    assert s.state['stamp']==stamp and s.state['slides'] is before and not [p for p in g.OUT.glob('.render-*') if p!=foreign]
    assert state_now()['outcome']=={'clean':'clean'}
    for _ in range(9):gate.release()
    until(lambda:not state_now()['busy'])
    assert len(s.state['slides'])==2 and state_now()['outcome']=={'clean':'clean','make':'local'} and not s.status['message']
    # Visite, hervatten en een nieuwe reeks: de laatste keuze telt. / Guests, resume and a new set: the last choice counts.
    while gate.acquire(blocking=False):pass
    painted.clear();stamp=s.state['stamp']
    ids=list(s.catalog)[:3]
    control('guest',ids=ids);until(lambda:len(painted)==1)
    make(amount=1);gate.release()
    until(lambda:len(painted)==2);gate.release()
    until(lambda:not state_now()['busy'])
    assert not s.state['guest'] and len(s.state['slides'])==1 and 'guest' not in state_now()['outcome']
    # Een mislukte opdracht houdt de volgende niet tegen. / A failed job does not hold up the next one.
    with patch.object(s,'refresh',side_effect=OSError()):
        control('sync');until(lambda:not state_now()['busy'])
        assert 'mislukt' in state_now()['message'] and 'sync' not in state_now()['outcome']
    with patch.object(s.storage,'maintain',side_effect=OSError()):
        control('clean');until(lambda:not state_now()['busy']);assert 'clean' not in state_now()['outcome']
    close()
for ident in [i for i,a in s.library.items() if a['name']=='Tussendoor']:control('albumRemove',id=ident)
# Een album verwijderen terwijl een andere keuze nog loopt. / Removing an album while another choice is still running.
for running,expected in ((None,'albums'),('make','albums'),('resume','resume'),('guest',None)):
    s.making.jobs.clear();s.making.running=running and dict(action=running)
    with patch.dict(s.library,{'x':dict(name='X',key='key-x')}):
        s.cfg=dict(g.DEFAULT,source='icloud',clouds=['x'],mix={'x':100})
        control('albumRemove',id='x')
    assert [j['action'] for j in s.making.jobs]==([expected] if expected else []),(running,s.making.jobs)
    assert s.making.stop==bool(expected and running)
    s.making.stop=False
s.making.jobs.clear();s.making.running=None;s.load_library();s.cfg=dict(g.DEFAULT,amount=4)
print('Opdrachten tijdens het maken van een reeks OK / Commands while a set is made OK')
# Een lange upload maakt ruimte voor opdrachten en voor een nieuwere reeks. / A long upload makes way for commands and a newer set.
class FakeTV:
    """Remembers what it receives, and holds every upload until it is let through."""
    token=pin='x'
    def __init__(self):self.images={};self.shown='';self.log=[];self.gate=threading.Semaphore(0);self.waiting=0
    def open(self):pass
    def close(self):pass
    def get_artmode(self):return 'on'
    def available(self):return [dict(content_id=c) for c in list(self.images)]
    def get_current(self):return dict(content_id=self.shown)
    def upload(self,raw):
        self.waiting+=1;assert self.gate.acquire(timeout=90);self.waiting-=1
        cid=f'MY_{len(self.log)}';self.images[cid]=raw;self.log.append('upload');return cid
    def get_thumbnail(self,cid):return cid.encode()
    def delete(self,cid):del self.images[cid];self.log.append('delete');return True
    def select_image(self,cid,show):self.shown=cid;self.log.append('show')
    def rotation(self,key,value,shuffle):self.log.append('duration');return dict(value=str(value))
box=FakeTV()
linked=dict(id='tweede',host='192.168.1.55',name='Tv',mac='',automatic=True,shuffle=False,shuffled=False,duration='15min',driver='tv',token='x',pin='x')
s.cfg=dict(g.DEFAULT,amount=4,counts=[1])
with patch.object(s,'scan',few):s.refresh(True)
s.outcome.clear()
with patch.object(s,'scan',few),patch.object(s.tv,'config',linked),patch.object(ft,'save'),patch.object(ft,'device',return_value=('tweede','on')),patch.object(ft,'channel',return_value=box),\
     patch.object(ft.time,'sleep'),patch.object(s,'queue_due',return_value=False):
    registry=g.DATA/'tv-art-tweede.json'
    with patch.object(ft,'save',side_effect=lambda path,data:g.save(path,data) if path==registry else None):
        s.tv.next_sync=float('inf');s.tv.next_change=0
        close=start(s.make_sets,s.serve_tv)
        until(lambda:not state_now()['busy'])
        control('sync')
        until(lambda:box.waiting)
        now=state_now()
        # De fotokant is vrij terwijl de tv nog ontvangt. / The photo side is free while the TV is still receiving.
        assert not now['busy'] and now['tvBusy'] and now['tvJobs']==['sync'] and now['tvStep']['key']=='upload' and now['step'] is None
        assert now['outcome']=={'sync':'local'}
        control('duration',duration='5min')
        assert state_now()['waiting']==['duration']
        box.gate.release()
        until(lambda:'duration' in state_now()['outcome'])
        assert state_now()['outcome']['duration']=='interval' and s.tv.config['duration']=='5min'
        assert box.log==['upload','duration'],box.log
        until(lambda:box.waiting)
        # Een nieuwe reeks tijdens de upload: de rest van de oude gaat niet meer mee. / A new set during the upload: the rest of the old one is skipped.
        old_set=s.state['slides'];make(amount=3,counts=[1])
        until(lambda:s.state['slides'] is not old_set)
        control('show')
        assert 'show' in state_now()['waiting']+state_now()['tvJobs']
        for _ in range(20):box.gate.release()
        until(lambda:not state_now()['tvBusy'] and not state_now()['busy'])
        assert box.log.count('upload')==2+3 and 'show' in box.log and s.tv.notice=='sent',(box.log,s.tv.notice)
        assert sorted(g.hashlib.sha256(raw).hexdigest() for raw in box.images.values())==sorted(x['fileHash'] for x in s.state['slides'])
        close()
        # Een hervatte opdracht zet de tv niet opnieuw aan. / A resumed command does not turn the TV on again.
        with patch.object(ft,'device',return_value=('tweede','standby')),patch.object(ft,'wake') as waking,patch.dict(s.tv.config,mac='021234567890'):
            s.operate_tv('show',dict(action='show',again=True));waking.assert_not_called()
s.sending.jobs.clear();s.making.jobs.clear();s.cfg=g.DEFAULT.copy()
# Onderbroken tonen gaat voor op de nieuwe upload. / An interrupted show outranks the new upload.
def interrupted(*a):
    s.sending.add(dict(action='sync'));raise ft.Paused()
with patch.object(s.tv,'run',side_effect=interrupted):s.operate_tv('show',dict(action='show'))
assert s.sending.jobs==[dict(action='show',again=True)]
s.sending.jobs.clear()
print('Opdrachten tijdens een tv-upload OK / Commands during a TV upload OK')
# De app meldt welke stap loopt. / The app reports the current step.
steps=[]
def follow(key,number=0,total=0,name=''):steps.append((key,number,total,name))
with patch.object(s,'step',follow),patch.object(s,'state',{**s.state,'guest':[],'guestCloud':False}):
    s.cfg={**g.DEFAULT,'amount':2}
    s.refresh(True)
    keys=[key for key,*_ in steps]
    assert keys[0]=='scan' and keys[-1]=='save' and ('collage',2,2,'') in steps
    assert max(number for key,number,*_ in steps if key=='scan')>1
    steps.clear()
    ids=list(s.library)[:2]
    with patch.object(s.icloud,'listing',return_value=[]):s.cloud_photos(dict.fromkeys(ids,50))
    assert steps==[('album',i,2,s.library[ident]['name']) for i,ident in enumerate(ids,1)]
page=Path('index.html').read_text()
shown=set(re.findall(r"^ (\w+):\['",page.split('const stepTexts={')[1].split('\n}')[0],re.M))
sent=set(re.findall(r"(?:\bstep|self\.report)\('(\w+)'",Path('server.py').read_text()+Path('frame_tv.py').read_text()))
assert sent==shown-{'scanned'}
print('Lopende stap zichtbaar / Current step reported OK')
# Stilstand is te zien. / A standstill is visible.
s.step('upload',32,60)
s.status['step']['at']-=130
assert state_now()['step']=={'key':'upload','number':32,'total':60,'name':'','age':130}
s.status['step']=None
assert state_now()['step'] is None
print('Stilstand zichtbaar / Standstill reported OK')
# Een voorbeeld van een lay-out laat de reeks met rust. / A layout sample leaves the slideshow alone.
def sample(turn=5,**kw):
    values=dict(layout='Zwevend',style='Klei',season=0,fit=0,gap=36,count=6,turn=turn)
    with patch.object(s,'paint',wraps=s.paint) as painted:
        reply=request('/sample?'+'&'.join(f'{k}={v}' for k,v in {**values,**kw}.items()))
    drawn=painted.call_args
    return reply,drawn and {p['id'] for p,_ in drawn.args[0]},drawn and drawn.args[4]
def stored():return {p:p.read_bytes() for root in (g.OUT,g.DATA) for p in root.rglob('*') if p.is_file()}
assert b' 401 ' in request('/sample?turn=1',auth=False).split(b'\r\n')[0]
with patch.object(s,'catalog',{p['id']:p for p in pool[:40]}):
    before,kept,jobs=stored(),json.dumps(s.state),(s.making.jobs.copy(),s.sending.jobs.copy())
    groups=set()
    for name in g.LAYOUTS:
        reply,ids,layout=sample(layout=name)
        with Image.open(io.BytesIO(reply.split(b'\r\n\r\n',1)[1])) as im:assert im.format=='JPEG' and im.size==(1280,720)
        assert layout in designs.DESIGNS if name=='Afwisselend' else layout==name
        groups.add(frozenset(ids))
    # Elke lay-out toont dezelfde foto's, tot je om andere vraagt. / Every layout shows the same photos until you ask for others.
    assert len(groups)==1 and sample(6)[1] not in groups
    # Alleen het beeld vergelijken: de kop bevat de tijd. / Compare the image only: the header holds the time.
    picture=lambda **kw:sample(**kw)[0].split(b'\r\n\r\n',1)[1]
    assert picture()==picture()!=picture(style='Galerie')
    for count in range(1,7):assert min(count,3)<=len(sample(count=count)[1])<=count
    assert len({sample(turn,layout='Afwisselend')[2] for turn in range(6)})==6
    for wrong in (dict(layout='Anders'),dict(style='red'),dict(gap=121),dict(count=7),dict(count=0),dict(turn=-1),dict(turn='x')):
        assert b' 400 ' in sample(**wrong)[0].split(b'\r\n')[0]
    assert stored()==before and json.dumps(s.state)==kept and (s.making.jobs,s.sending.jobs)==jobs
# Eerst wat al gedownload is; een onleesbare foto valt af. / Downloaded photos first; an unreadable photo drops out.
def some(photo):
    if photo['same']=='300':raise OSError()
    return demo(photo)
shared={p['id']:p for p in (fixture(j,'cloud') for j in range(300,304))}
ready=list(shared)[1]
with patch.object(s,'catalog',shared),patch.object(s.icloud,'download',side_effect=some) as fetched:
    before=stored()
    assert sample()[1]==set(shared)-{fixture(300,'cloud')['id']} and fetched.call_count==4
    s.reduced.clear()
    with patch.object(s,'load',return_value={'cloud':{ready+'.cache':{}}}):assert sample(count=1)[1]=={ready}
    assert stored()==before
with patch.object(s,'catalog',{}):assert b' 404 ' in sample()[0].split(b'\r\n')[0]
print('Voorbeeld van een lay-out OK / Layout sample OK')
