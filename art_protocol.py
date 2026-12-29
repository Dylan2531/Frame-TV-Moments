"""Frame Art Mode client. Python standard library, no remote-control SDK."""
import base64
import hashlib
import json
import secrets
import ssl
import time
import uuid
from contextlib import closing
from datetime import datetime
from urllib.parse import urlencode

from local_net import address, exact, tcp

MAX_PACKET=16*1024*1024
# Een 4K-beeld versturen en verwerken duurt langer dan een gewone opdracht.
# Sending and processing a 4K image takes longer than a plain command.
UPLOAD_TIMEOUT=45

def encode(value):
    return json.dumps(value,separators=(',',':')).encode()

def unpack(value):
    return json.loads(value) if isinstance(value,str) else value

def tls(sock):
    # Frames issue their own certificates. The control certificate is pinned
    # after pairing. iCloud uses a separate, fully verified HTTPS connection.
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname=False
    ctx.verify_mode=ssl.CERT_NONE
    return ctx.wrap_socket(sock)

def handshake(sock,host,token):
    key=base64.b64encode(secrets.token_bytes(16)).decode()
    query={'name':base64.b64encode(b'Frame TV Moments').decode()}
    if token:query['token']=token
    target='/api/v2/channels/com.samsung.art-app?'+urlencode(query)
    sock.sendall((f'GET {target} HTTP/1.1\r\nHost: {host}:8002\r\nUpgrade: websocket\r\n'
                  f'Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
    header=bytearray()
    while not header.endswith(b'\r\n\r\n'):
        if len(header)>16384:raise ValueError('oversized response')
        header.extend(exact(sock,1))
    lines=header.decode('latin1').split('\r\n')
    fields={k.lower():v.strip() for k,v in (line.split(':',1) for line in lines[1:] if ':' in line)}
    expected=hashlib.sha1((key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()
    if (lines[0].split()[1]!='101' or fields.get('upgrade','').lower()!='websocket'
        or fields.get('sec-websocket-accept')!=base64.b64encode(expected).decode()):
        raise ConnectionError('WebSocket handshake failed')

def send(sock,payload,opcode=1):
    length=len(payload)
    if length<126:prefix=bytes([length|128])
    elif length<=65535:prefix=b'\xfe'+length.to_bytes(2,'big')
    else:prefix=b'\xff'+length.to_bytes(8,'big')
    mask=secrets.token_bytes(4)
    masked=bytearray(payload)
    for i,m in enumerate(mask):
        masked[i::4]=masked[i::4].translate(bytes(x^m for x in range(256)))
    sock.sendall(bytes([128|opcode])+prefix+mask)
    sock.sendall(masked)

def receive(sock,deadline=None):
    # Een tv die alleen pings stuurt, mag het wachten niet eindeloos verlengen.
    # A TV that only sends pings must not extend the wait forever.
    result=bytearray()
    started=False
    for _ in range(1024):
        flags,size=exact(sock,2,deadline)
        op=flags&15
        if flags&112 or size&128:raise ValueError('invalid frame')
        if size>=126:size=int.from_bytes(exact(sock,2 if size==126 else 8,deadline),'big')
        if size+len(result)>MAX_PACKET:raise ValueError('packet too large')
        block=exact(sock,size,deadline)
        if op>=8:
            if size>125 or not flags&128:raise ValueError('control frame')
            if op==8:raise ConnectionError('closed')
            if op==9:send(sock,block,10)
            elif op!=10:raise ValueError('unknown control')
            continue
        if op not in ((0,) if started else (1,2)):raise ValueError('fragment')
        started=True
        result.extend(block)
        if flags&128:return bytes(result)
    raise ValueError('too many fragments')

def split_packet(raw):
    if raw.startswith(b'{'):
        # Some sets append the thumbnail to their JSON response.
        text=raw.decode('utf-8','surrogateescape')
        packet,end=json.JSONDecoder().raw_decode(text)
        return packet,text[end:].encode('utf-8','surrogateescape')
    end=2+int.from_bytes(raw[:2],'big')
    return json.loads(raw[2:end]),raw[end:]

class ArtSession:
    def __init__(self,config,timeout=10):
        self.host=address(config['host'])
        self.timeout=timeout
        self.token=config.get('token')
        self.pin=config.get('pin')
        self.sock=None
        self.version=None

    def close(self):
        if self.sock:
            self.sock.close()
            self.sock=None

    def open(self):
        self.sock=tls(tcp(self.host,8002,self.timeout))
        fingerprint=hashlib.sha256(self.sock.getpeercert(binary_form=True)).hexdigest()
        if self.pin and self.pin!=fingerprint:raise PermissionError('pairing changed')
        self.pin=fingerprint
        handshake(self.sock,self.host,self.token)
        connected=ready=False
        deadline=time.monotonic()+self.timeout
        for _ in range(32):
            frame,_=split_packet(self.packet(deadline))
            event=frame.get('event')
            if event in ('ms.channel.unauthorized','ms.error'):raise PermissionError('pairing refused')
            if event=='ms.channel.connect':
                connected=True
                self.token=frame.get('data',{}).get('token') or self.token
            if event=='ms.channel.ready':ready=True
            if ready and connected:return
        raise ConnectionError('channel not ready')

    def emit(self,verb,fields=None,*,transfer=False,image=None):
        tag=str(uuid.uuid4())
        spec=dict(fields or {},request=verb,id=tag,request_id=tag)
        if transfer:
            spec['conn_info']=dict(id=tag,connection_id=secrets.randbits(32),d2d_mode='socket')
        params=dict(event='art_app_request',to='host',data=encode(spec).decode())
        request=encode(dict(method='ms.channel.emit',params=params))
        if image is None:send(self.sock,request)
        else:send(self.sock,len(request).to_bytes(2,'big')+request+image,2)
        return tag

    def packet(self,deadline):
        try:return receive(self.sock,deadline)
        finally:self.sock.settimeout(self.timeout)

    def reply(self,tag,expected=None,timeout=None):
        deadline=time.monotonic()+(timeout or self.timeout)
        while time.monotonic()<deadline:
            event,tail=split_packet(self.packet(deadline))
            if event.get('event')!='d2d_service_message':continue
            data=unpack(event['data'])
            ref=data.get('request_id') or data.get('id')
            if ref!=tag and not (expected=='image_added' and not ref):continue
            if data.get('event')=='error':raise ValueError('TV rejected command')
            if expected and data.get('event')!=expected:continue
            if tail:data['_tail']=tail
            return data
        raise TimeoutError()

    def ask(self,command,**fields):
        return self.reply(self.emit(command,fields))

    def get_artmode(self):return self.ask('get_artmode_status')['value']
    def set_artmode(self,active):return self.ask('set_artmode_status',value='on' if active else 'off')
    def get_current(self):return self.ask('get_current_artwork')
    def available(self):return unpack(self.ask('get_content_list',category=None)['content_list'])
    def select_image(self,cid,show=True):return self.ask('select_image',content_id=cid,show=show,category_id='MY-C0002')
    def delete(self,cid):
        ids=[dict(content_id=cid)]
        return unpack(self.ask('delete_image_list',content_id_list=ids).get('content_id_list'))==ids

    def rotation(self,key,value,shuffle):
        if key not in ('slideshow','auto_rotation'):raise ValueError()
        self.ask('set_'+key+'_status',category_id='MY-C0002',value=str(value),
                 type='shuffleslideshow' if shuffle else 'slideshow')
        return self.ask('get_'+key+'_status')

    def transfer_socket(self,info):
        if info['ip']!=self.host:raise ValueError('transfer address mismatch')
        stream=tcp(self.host,int(info['port']),self.timeout)
        return tls(stream) if str(info.get('secured')).lower() in ('true','1') else stream

    def know_version(self):
        if self.version is None:
            for verb in ('api_version','get_api_version'):
                try:
                    self.version=self.ask(verb)['version']
                    break
                except (ValueError,KeyError,TimeoutError):pass
        return self.version

    def get_thumbnail(self,cid):
        # Frames vanaf 2022 (versie 4) geven op get_thumbnail geen antwoord. / Frames from 2022 (version 4) never answer get_thumbnail.
        major=str(self.know_version()).split('.')[0]
        if major.isdigit() and int(major)>=4:verb,fields='get_thumbnail_list',dict(content_id_list=[dict(content_id=cid)])
        else:verb,fields='get_thumbnail',dict(content_id=cid)
        answer=self.reply(self.emit(verb,fields,transfer=True))
        if answer.get('_tail'):return answer['_tail']
        with closing(self.transfer_socket(unpack(answer['conn_info']))) as f:
            deadline=time.monotonic()+self.timeout
            length=int.from_bytes(exact(f,4,deadline),'big')
            if not 0<length<=65536:raise ValueError('thumbnail header')
            size=int(json.loads(exact(f,length,deadline))['fileLength'])
            if not 0<size<=MAX_PACKET:raise ValueError('thumbnail size')
            return exact(f,size,deadline)

    def upload(self,raw):
        if self.know_version()=='0.97':
            tag=self.emit('send_image',dict(file_type='JPEG',matte_id='none'),image=raw)
        else:
            fields=dict(file_type='jpg',file_size=len(raw),matte_id='none',portrait_matte_id='none',
                        image_date=datetime.now().strftime('%Y:%m:%d %H:%M:%S'))
            tag=self.emit('send_image',fields,transfer=True)
            detail=unpack(self.reply(tag,'ready_to_use')['conn_info'])
            header=encode(dict(version='0.0.1',num=0,total=1,fileType='jpg',fileName='image',
                               fileLength=len(raw),secKey=detail['key']))
            with closing(self.transfer_socket(detail)) as f:
                f.settimeout(UPLOAD_TIMEOUT)
                f.sendall(len(header).to_bytes(4,'big')+header)
                f.sendall(raw)
        return self.reply(tag,'image_added',UPLOAD_TIMEOUT)['content_id']
