import os,tempfile,random
from pathlib import Path
from unittest.mock import patch
sandbox=tempfile.TemporaryDirectory()
os.environ['ROOT']=sandbox.name
import server as s
import gallery as g
from PIL import Image
random.seed(123)
for i in range(600):
    Image.new('RGB',[(120,180),(200,140),(200,100),(125,125)][i%4],(i%255,i//255,93)).save(g.SRC/f'{i}.png')
(g.SRC/'copy.png').write_bytes((g.SRC/'1.png').read_bytes())
(g.SRC/'bad.jpg').write_bytes(b'wrong')
pool,_,bad=g.scan('')
assert len(pool)==600 and bad==1
hist={};last={}; seen=[];patterns=set()
while len(seen)<600:
    plan,last=g.choose(pool,hist,g.DEFAULT,last)
    assert not set(seen).intersection(last['ids']) or len(seen)==599
    seen.extend(last['ids']);patterns.add(last['name'])
assert len(set(seen))==600 and len(seen)-len(set(seen))<=1
print('600 unieke beelden / 600 distinct images before reuse;',len(patterns),'layouts')
for n in range(1,7):
    for name,boxes in g.layouts(n):
        assert len(boxes)==n and abs(sum((r-x)*(b-y) for x,y,r,b in boxes)-1)<1e-6
        g.paint(list(zip(pool,boxes)),'white',g.DEFAULT,320)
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
with patch('urllib.request.urlopen',side_effect=TimeoutError()):
    assert 'onbereikbaar' in g.palette(dict(g.DEFAULT,weather=True))[1]
print('Beeld, rotatie en opslag OK / 4K, output rotation, caching, failed weather and empty directory OK')
import io,json
s.auth=b'Basic abc'
class Socket:
    def __init__(self,body):
        self.body=io.BytesIO(body)
        self.out=io.BytesIO()
    def makefile(self,*args):return self.body
    def sendall(self,b):self.out.write(b)
def request(path,auth=True,post=None):
    raw=('GET' if post is None else 'POST')+' '+path+' HTTP/1.0\r\n'
    if auth:raw+='Authorization: Basic abc\r\n'
    if post is not None:raw+='X-Frame: 1\r\nContent-Length: '+str(len(post))+'\r\n'
    sock=Socket((raw+'\r\n'+(post or '')).encode())
    s.App(sock,('127.0.0.1',1),None)
    return sock.out.getvalue()
assert b'401 Unauthorized' in request('/',False)
assert b'Frame TV Moments' in request('/')
assert b'200 OK' in request('/state')
assert b'image/jpeg' in request('/frame-001.jpg')
assert b'404 Not Found' in request('/../server.py')
assert b'400 Bad Request' in request('/make',post='{}')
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
plan,_=g.choose(picks,{},dict(g.DEFAULT,counts=[4],_queue=ordered,_quarter=0),{})
assert len(plan)==4 and sum(p['id'] in ('1','2','3') for p,b in plan)==3
assert {g.quarter(i) for i in [12,1,2]}=={0}
for url in ['https://localhost/','https://photos.icloud.com.fake/shared/album/abcdefg','https://icloud.com@127.0.0.1/photos/#abcdefg']:
    try: icloud.token(url);raise AssertionError()
    except ValueError:pass
t=icloud.token('https://photos.icloud.com/shared/album/ABCDEFGHIJKLMNOPQRSTUVWXYZ')
old=icloud.token('https://www.icloud.com/sharedalbum/#B12abcdefg')
record={'recordName':'a','recordType':'CPLMaster','fields':{'resJPEGMedRes':{'value':{'downloadURL':'https://cdn.icloud.com/test'}},'originalCreationDate':{'value':'2021-12-24'}}}
res={'results':[{'anonymousPublicAccess':{'token':'test','databasePartition':'https://p1.icloud.com'},'zoneID':{}}]}
pages=[res,{'zones':[{'records':[record],'moreComing':True,'syncToken':'more'}]},{'zones':[{'records':[]}]}]
buf=BytesIO();Image.new('RGB',(90,130)).save(buf,'JPEG')
with patch.object(icloud,'fetch',side_effect=pages+[buf.getvalue()]) as call:
    folder,failed=icloud.sync(t,g.DATA/'icloud',lambda x:None)
    assert not failed and g.scan('',folder)[0][0]['date']=='2021-12-24'
with patch.object(icloud,'fetch',side_effect=pages):
    assert icloud.sync(t,g.DATA/'icloud',lambda x:None)==(folder,0)
with patch.object(icloud,'fetch',side_effect=[{'photos':[{'photoGuid':'p','derivatives':{'x':{'checksum':'z','width':5,'height':5}}}]},{'items':{'z':{'url_location':{'url':'https://cdn.icloud.com/test'}}}}]):
    assert icloud.legacy(old)['p'][2].endswith('/test')
s.trigger.clear()
assert b'200 OK' in request('/make',post=json.dumps(dict(g.DEFAULT,source='icloud',link='https://photos.icloud.com/shared/album/'+t)))
assert t.encode() not in request('/state')
with patch.object(icloud,'fetch',side_effect=pages):
    s.refresh()
    assert s.state['used']==1
with patch.object(icloud,'fetch',side_effect=TimeoutError()):
    stamp=s.state['stamp'];s.refresh();assert stamp==s.state['stamp']
print('Seizoen en iCloud OK / season, fallback, cloud pagination, cache, legacy, credential redaction and errors OK')
