"""Small standard-library-only network broker, started before any image codecs."""
import ctypes
import errno
import ipaddress
import json
import os
import re
import signal
import socket
import sys
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler, Request

PRIVATE=tuple(ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))
_control=None
_lock=threading.Lock()

def address(value):
    ip=ipaddress.IPv4Address(str(value))
    if not any(ip in net for net in PRIVATE):raise ValueError('local IPv4 required')
    return str(ip)

def album_url(url,post=False):
    u=urlsplit(url)
    if u.scheme!='https' or u.fragment or not re.fullmatch(r'[a-z0-9.-]+(?::443)?',u.netloc,re.I):
        raise ValueError('HTTPS only')
    host=u.hostname
    if post:
        if host=='photos.google.com' and u.path=='/_/PhotosUi/data/batchexecute' and not u.query:return
        if (re.fullmatch(r'(?:ckdatabasews|[a-z0-9-]+-ckdatabasews)\.icloud\.com',host)
            and u.path in ('/database/1/com.apple.photos.cloud/production/public/records/resolve',
                           '/database/1/com.apple.photos.cloud/production/shared/changes/zone')):
            return
        if (re.fullmatch(r'p[0-9]+-sharedstreams\.icloud\.com',host)
            and re.fullmatch(r'/[\w-]{6,160}/sharedstreams/(webstream|webasseturls)',u.path,re.ASCII)):
            return
    elif re.fullmatch(r'(?:[a-z0-9-]+\.)+icloud-content\.com|(?:[a-z0-9-]+-sharedstreams|[a-z0-9-]+-content|cdn)\.icloud\.com',host):
        return
    elif host=='photos.app.goo.gl' and re.fullmatch(r'/[\w-]{6,80}',u.path,re.ASCII) and not u.query:return
    elif host=='lh3.googleusercontent.com' and re.fullmatch(r'/(?:pw/)?[\w-]{20,}=[\w-]+',u.path,re.ASCII) and not u.query:return
    raise ValueError('destination not permitted')

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):return None

def album(url,body):
    album_url(url,body is not None)
    headers={'User-Agent':'Frame-TV-Moments/1.2'}
    if body is not None:
        headers['Content-Type']='application/json'
        if '/database/' in url:
            headers.update({'Content-Type':'text/plain;charset=UTF-8','Origin':'https://photos.icloud.com','Referer':'https://photos.icloud.com/'})
    google=body is not None and urlsplit(url).hostname=='photos.google.com'
    if google:headers['Content-Type']='application/x-www-form-urlencoded;charset=UTF-8'
    payload=None if body is None else json.dumps(body)
    if google:payload=urlencode({'f.req':payload})
    req=Request(url,None if payload is None else payload.encode(),headers)
    try:
        with build_opener(ProxyHandler({}),NoRedirect).open(req,timeout=25) as f:
            raw=f.read(40_000_001)
    except HTTPError as exc:
        # Een korte Google-link: geef het adres terug, volg het niet. / A short Google link: report the address, do not follow it.
        if exc.code in (301,302,303,307,308) and urlsplit(url).hostname=='photos.app.goo.gl':
            return {},(exc.headers.get('Location') or '').encode()
        if exc.code!=330:raise
        return dict(redirect=exc.headers.get('X-Apple-MMe-Host') or json.loads(exc.read(4096))['X-Apple-MMe-Host']),b''
    if len(raw)>40_000_000:raise ValueError('size')
    return {},raw

def discover():
    found=set()
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_TTL,2)
        sock.sendto(b'M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\nMX: 2\r\nST: urn:schemas-upnp-org:device:MediaRenderer:1\r\n\r\n',('239.255.255.250',1900))
        end=time.monotonic()+3
        while time.monotonic()<end:
            sock.settimeout(max(.01,end-time.monotonic()))
            try:reply,origin=sock.recvfrom(8192)
            except socket.timeout:break
            if b'samsung' in reply.lower():
                try:found.add(address(origin[0]))
                except ValueError:pass
    return sorted(found)

def dispatch(task):
    op=task['op']
    if op=='album':
        meta,raw=album(task['url'],task['body'])
        return meta,raw,None
    if op=='discover':return {'found':discover()},b'',None
    host=address(task['host'])
    if op=='tcp':
        port=task['port']
        if type(port)!=int or not 1024<=port<=65535:raise ValueError()
        return {},b'',socket.create_connection((host,port),timeout=4)
    if op=='wake' and re.fullmatch('[0-9A-F]{12}',task['mac']):
        packet=b'\xff'*6+bytes.fromhex(task['mac'])*16
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
            for dst in (host,'255.255.255.255'):sock.sendto(packet,(dst,9))
        return {},b'',None
    raise ValueError()

def exact(sock,n,deadline=None):
    buf=bytearray()
    while len(buf)<n:
        if deadline is not None:
            left=deadline-time.monotonic()
            if left<=0:raise TimeoutError()
            sock.settimeout(left)
        chunk=sock.recv(min(65536,n-len(buf)))
        if not chunk:raise EOFError()
        buf.extend(chunk)
    return bytes(buf)

def serve(pipe):
    while True:
        try:length=int.from_bytes(exact(pipe,4),'big')
        except EOFError:return
        if not 0<length<=512000:return
        payload=exact(pipe,length)
        try:meta,raw,stream=dispatch(json.loads(payload))
        except Exception:meta,raw,stream={'error':True},b'',None
        try:
            head=json.dumps(dict(meta,length=len(raw))).encode()
            socket.send_fds(pipe,[len(head).to_bytes(4,'big')],[stream.fileno()] if stream else [])
            pipe.sendall(head)
            if raw:pipe.sendall(raw)
        finally:
            if stream:stream.close()

def request(op,**args):
    if _control is None:raise RuntimeError('start via run_local.py')
    msg=json.dumps(dict(op=op,**args)).encode()
    if len(msg)>512000:raise ValueError()
    with _lock:
        _control.sendall(len(msg).to_bytes(4,'big')+msg)
        header,fds,_,_=socket.recv_fds(_control,4,1)
        if not header:raise ConnectionError('broker stopped')
        header+=exact(_control,4-len(header))
        meta=json.loads(exact(_control,int.from_bytes(header,'big')))
        raw=exact(_control,meta['length'])
    if meta.get('error'):raise ConnectionError('network request refused or failed')
    if fds:return socket.socket(fileno=fds[0])
    if meta.get('redirect'):raise HTTPError(args['url'],330,'album host',{'X-Apple-MMe-Host':meta['redirect']},None)
    if op=='album':return raw
    return meta

def tcp(host,port,timeout):
    conn=request('tcp',host=address(host),port=port)
    conn.settimeout(timeout)
    return conn

def restrict():
    # Keep accepted web connections and broker-supplied descriptors. No new
    # network endpoints, outbound connects or asynchronous I/O rings.
    lib=ctypes.CDLL('libseccomp.so.2')
    lib.seccomp_init.restype=ctypes.c_void_p
    ctx=ctypes.c_void_p(lib.seccomp_init(0x7fff0000))
    if not ctx:raise RuntimeError('seccomp init failed')
    try:
        for name in (b'socket',b'connect',b'io_uring_setup',b'io_uring_enter',b'io_uring_register',
                     b'ptrace',b'process_vm_writev',b'pidfd_getfd'):
            nr=lib.seccomp_syscall_resolve_name(name)
            if nr<0 or lib.seccomp_rule_add(ctx,0x50000|errno.EPERM,nr,0):
                raise RuntimeError('seccomp rule unavailable')
        if lib.seccomp_load(ctx):raise RuntimeError('seccomp unavailable')
    finally:lib.seccomp_release(ctx)

def start():
    global _control
    # Provision just one listening socket. Do not import site packages before
    # the network filter is installed.
    listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    parent,child=socket.socketpair()
    pid=os.fork()
    if pid:
        listener.close()
        child.close()
        def shutdown(*_):
            try:os.kill(pid,signal.SIGTERM)
            except ProcessLookupError:pass
        signal.signal(signal.SIGTERM,shutdown)
        try:serve(parent)
        except Exception:
            shutdown()
            raise
        _,code=os.waitpid(pid,0)
        sys.exit(os.waitstatus_to_exitcode(code))
    parent.close()
    _control=child
    restrict()
    return listener
