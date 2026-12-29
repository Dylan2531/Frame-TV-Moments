"""Offline checks for the local protocol and the Linux container boundary."""
import base64
import hashlib
import io
import json
import socket
import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import local_net as net
import art_protocol as art

for url,post in [('https://example.org/a',False),('https://x.icloud.com.fake/a',False),
                 ('https://apple.com/a',False),('https://cvws.icloud-content.com@127.0.0.1/a',False),
                 ('https://cdn.icloud.com:8443/x',False),('http://cdn.icloud.com/',False),
                 ('https://ckdatabasews.icloud.com/other',True),('https://cdn.icloud.com/a',True)]:
    try:net.album_url(url,post);raise AssertionError(url)
    except ValueError:pass
net.album_url('https://ckdatabasews.icloud.com/database/1/com.apple.photos.cloud/production/public/records/resolve',True)
net.album_url('https://p11-sharedstreams.icloud.com/abc123/sharedstreams/webstream',True)
net.album_url('https://cvws.icloud-content.com/photo.jpg')
for url,post in [('https://photos.app.goo.gl/AbCdEf123456',False),('https://lh3.googleusercontent.com/pw/AP1Gcz_abcdefghijklmnop-Q=w4096-h4096-rj',False),
                 ('https://photos.google.com/_/PhotosUi/data/batchexecute',True)]:net.album_url(url,post)
for url,post in [('https://photos.google.com/share/abc?key=def',False),('https://photos.google.com/other',True),('https://lh3.googleusercontent.com.fake/pw/AP1Gcz_abcdefghijklmnop=s0',False),
                 ('https://photos.app.goo.gl/../x',False),('https://photos.app.goo.gl/AbCdEf123456',True),('https://www.google.com/',False)]:
    try:net.album_url(url,post);raise AssertionError(url)
    except ValueError:pass
# De echte aanvraag, met een nagebootste Google. / The real request against a stand-in for Google.
class Google:
    def open(self,req,timeout):
        if req.full_url.startswith('https://photos.app.goo.gl/'):
            raise net.HTTPError(req.full_url,302,'Found',{'Location':'https://photos.google.com/share/abc?key=def'},None)
        assert req.get_header('Content-type').startswith('application/x-www-form-urlencoded') and req.data==b'f.req=%5B%5B%5D%5D'
        return io.BytesIO(b'reply')
with patch.object(net,'build_opener',return_value=Google()):
    assert net.album('https://photos.app.goo.gl/AbCdEf123456',None)==({},b'https://photos.google.com/share/abc?key=def')
    assert net.album('https://photos.google.com/_/PhotosUi/data/batchexecute',[[]])==({},b'reply')
for host in ('127.0.0.1','example.org','169.254.169.254','1.1.1.1','::1'):
    try:net.address(host);raise AssertionError(host)
    except ValueError:pass

def incoming(sock):
    op,length=net.exact(sock,2)
    assert length&128
    length&=127
    if length>125:length=int.from_bytes(net.exact(sock,2 if length==126 else 8),'big')
    key=net.exact(sock,4)
    return bytes(x^key[i%4] for i,x in enumerate(net.exact(sock,length)))

def transmit(sock,fields):
    data=json.dumps(fields).encode()
    sock.sendall(b'\x81'+(bytes([len(data)]) if len(data)<126 else b'\x7e'+len(data).to_bytes(2,'big'))+data)

def fake_frame(peer,transfer):
    with peer,transfer:
        head=b''
        while not head.endswith(b'\r\n\r\n'):head+=net.exact(peer,1)
        key=head.split(b'Sec-WebSocket-Key: ')[1].split(b'\r\n')[0]
        accept=base64.b64encode(hashlib.sha1(key+b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest())
        peer.sendall(b'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: '+accept+b'\r\n\r\n')
        transmit(peer,dict(event='ms.channel.connect',data=dict(token='local-demo')))
        transmit(peer,dict(event='ms.channel.ready'))
        for command in ('get_artmode_status','api_version','send_image','get_content_list','get_thumbnail_list','get_thumbnail_list','delete_image_list'):
            request=json.loads(json.loads(incoming(peer))['params']['data'])
            assert request['request']==command
            def ack(**fields):
                data=json.dumps(dict(fields,request_id=request['id']))
                transmit(peer,dict(event='d2d_service_message',data=data))
            if command=='get_artmode_status':ack(value='on')
            elif command=='api_version':ack(version='4.0')
            elif command=='send_image':
                ack(event='ready_to_use',conn_info={'ip':'192.168.1.50','port':51000,'key':'fixture'})
                h=json.loads(net.exact(transfer,int.from_bytes(net.exact(transfer,4),'big')))
                assert net.exact(transfer,h['fileLength'])==b'jpeg-data' and h['secKey']=='fixture'
                ack(event='image_added',content_id='MY_1')
            elif command=='get_content_list':ack(content_list=json.dumps([dict(content_id='MY_1')]))
            elif command=='get_thumbnail_list':
                assert request['content_id_list']==[dict(content_id='MY_1')] and 'content_id' not in request
                thumbs.append(1)
                if len(thumbs)==1:ack(conn_info=json.dumps({'ip':'192.168.1.50','port':51001}))
                else:ack(conn_info={'ip':'192.168.1.51','port':51001})
            else:ack(content_id_list=request['content_id_list'])
        passed.append(True)

passed=[];thumbs=[]
client,peer=socket.socketpair()
data,transfer=socket.socketpair()
small,feed=socket.socketpair()
head=json.dumps(dict(fileLength='5',num=0,total=1)).encode()
feed.sendall(len(head).to_bytes(4,'big')+head+b'thumb')
client.settimeout(4)
class DemoSocket:
    def getpeercert(self,**kw):return b'demo'
    def __getattr__(self,key):return getattr(client,key)

thread=threading.Thread(target=fake_frame,args=(peer,transfer),daemon=True)
thread.start()
with patch.object(art,'tcp',side_effect=[client,data,small]),patch.object(art,'tls',return_value=DemoSocket()):
    session=art.ArtSession(dict(host='192.168.1.50'))
    session.open()
    assert session.token=='local-demo' and session.get_artmode()=='on'
    assert session.upload(b'jpeg-data')=='MY_1' and session.available()==[dict(content_id='MY_1')]
    assert session.get_thumbnail('MY_1')==b'thumb'
    try:session.get_thumbnail('MY_1');raise AssertionError('redirect')
    except ValueError:pass
    assert session.delete('MY_1')
    session.close()
thread.join(2)
assert passed
print('Frame protocol and local transfer checks OK',flush=True)

# Een Frame uit 2021 kent alleen de enkele opdracht. / A 2021 Frame only knows the single request.
older=art.ArtSession(dict(host='192.168.1.50'))
older.version='2.03'
with patch.object(older,'emit') as emit,patch.object(older,'reply',return_value={'_tail':b'thumb'}):
    assert older.get_thumbnail('MY_1')==b'thumb'
    emit.assert_called_once_with('get_thumbnail',dict(content_id='MY_1'),transfer=True)

# Een tv die alleen pings stuurt, houdt het wachten niet vast. / A TV that only pings cannot stall a reply.
client,peer=socket.socketpair()
stop=threading.Event()
def pinging():
    while not stop.wait(.1):peer.sendall(b'\x89\x00')
pinger=threading.Thread(target=pinging,daemon=True)
session=art.ArtSession(dict(host='192.168.1.50'),.5)
session.sock=client
client.settimeout(.5)
started=time.monotonic()
pinger.start()
try:session.reply('missing','image_added');raise AssertionError('no timeout')
except TimeoutError:pass
assert .4<time.monotonic()-started<2 and client.gettimeout()==.5
stop.set();pinger.join(2)
client.close();peer.close()
print('Upload timeout with pings OK',flush=True)

if sys.platform=='linux':
    # No external service is contacted. Only inject test endpoints in this test process.
    real_dispatch=net.dispatch
    def fixture(task):
        if task['op']=='tcp' and task['host']=='192.168.1.25':
            a,b=socket.socketpair()
            b.sendall(b'local')
            b.close()
            return {},b'',a
        if task['op']=='album' and task['url']=='https://cdn.icloud.com/image':
            return {},b'fixture',None
        return real_dispatch(task)
    net.dispatch=fixture
    listener=net.start()
    try:socket.socket();raise AssertionError('missing filter')
    except PermissionError:pass
    try:listener.connect(('127.0.0.1',1));raise AssertionError('connect permitted')
    except PermissionError:pass
    try:net.request('album',url='https://example.org/',body=None);raise AssertionError('bad destination')
    except ConnectionError:pass
    assert net.request('album',url='https://cdn.icloud.com/image',body=None)==b'fixture'
    with net.tcp('192.168.1.25',8002,2) as stream:assert stream.recv(5)==b'local'
    print('Linux network isolation and descriptor passing OK',flush=True)
