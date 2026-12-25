"""Openbaar album zonder Apple ID. / Public album reader. No Apple ID, cookies, or local filenames from the network."""
import hashlib, json, os, re, string, uuid
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlencode
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.error import HTTPError
from PIL import Image

def token(link):
    m=re.fullmatch(r'https://(?:(?:www\.)?icloud\.com/(?:sharedalbum|photos)/#?|photos\.icloud\.com/shared/album/)([\w-]{6,160})(?:[?#/].*)?',link.strip(),re.ASCII)
    if not m: raise ValueError('link')
    return m[1]

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args): return None

def fetch(url,body=None):
    u=urlsplit(url)
    if u.scheme!='https' or not re.fullmatch(r'(?:[a-zA-Z0-9-]+\.)+(?:icloud\.com|icloud-content\.com|apple\.com)(?::443)?',u.netloc):
        raise ValueError('host')
    headers={'User-Agent':'Mozilla/5.0 Frame-TV-Moments/1.2'}
    if body is not None:
        headers.update({'Content-Type':'application/json'})
        if '/database/' in url:
            headers.update({'Content-Type':'text/plain;charset=UTF-8','Origin':'https://photos.icloud.com','Referer':'https://photos.icloud.com/'})
    req=Request(url,None if body is None else json.dumps(body).encode(),headers)
    with build_opener(NoRedirect).open(req,timeout=25) as f:
        buf=f.read(40_000_001)
    if len(buf)>40_000_000: raise ValueError('size')
    return json.loads(buf) if body is not None else buf

def modern(key):
    api='/database/1/com.apple.photos.cloud/production/'
    q=dict(sharing_url_key=key,remapEnums='true',getCurrentSyncToken='true',clientBuildNumber='2634BuildBeta18',clientMasteringNumber='2634BuildBeta18')
    meta=fetch('https://ckdatabasews.icloud.com'+api+'public/records/resolve?'+urlencode(q),{'shortGUIDs':[{'value':key}]})['results'][0]
    access=meta['anonymousPublicAccess']
    q.update(clientId=str(uuid.uuid4()),publicAccessAuthToken=access['token'])
    url=access['databasePartition'].rstrip('/')+api+'shared/changes/zone?'+urlencode(q)
    zone={'zoneID':meta['zoneID']}
    items={}
    for _ in range(100):
        page=fetch(url,{'zones':[zone]})['zones'][0]
        for rec in page['records']:
            if rec.get('recordType')!='CPLMaster' or rec.get('deleted'):continue
            fields={k:v.get('value') for k,v in rec.get('fields',{}).items() if isinstance(v,dict)}
            kind=fields.get('resOriginalFileType','')
            if kind in ('com.apple.quicktime-movie','public.mpeg-4'):continue
            for field in ['resOriginalRes','resJPEGFullRes','resJPEGMedRes','resJPEGThumbRes']:
                if field=='resOriginalRes' and kind not in ('public.jpeg','public.png','public.heic','public.heif'):continue
                asset=fields.get(field) or {}
                if asset.get('downloadURL'):
                    items[rec['recordName']]=(asset.get('fileChecksum',''),fields.get('originalCreationDate'),asset['downloadURL'])
                    break
        if not page.get('moreComing'):return items
        zone['syncToken']=page['syncToken']
    raise ValueError('pagination')

def legacy(key):
    chars=string.digits+string.ascii_uppercase+string.ascii_lowercase
    part=max(1,62*chars.index(key[1])+chars.index(key[2]))
    host=f'p{part}-sharedstreams.icloud.com'
    for _ in range(4):
        if not re.fullmatch(r'p\d+-sharedstreams\.icloud\.com',host):raise ValueError()
        base=f'https://{host}/{key}/sharedstreams/'
        try:
            photos=fetch(base+'webstream',{'streamCtag':None})['photos']
            break
        except HTTPError as e:
            if e.code!=330:raise
            host=e.headers.get('X-Apple-MMe-Host') or json.loads(e.read(4096))['X-Apple-MMe-Host']
    else:raise ValueError()
    items={}
    for start in range(0,len(photos),80):
        batch=[p for p in photos[start:start+80] if p.get('mediaAssetType')!='video']
        if not batch:continue
        assets=fetch(base+'webasseturls',{'photoGuids':[p['photoGuid'] for p in batch]})['items']
        for pic in batch:
            for d in sorted(pic['derivatives'].values(),key=lambda x:int(x.get('width',0))*int(x.get('height',0)),reverse=True):
                keyhash=d.get('checksum')
                a=assets.get(keyhash,{})
                location=a.get('url_location',{})
                if isinstance(location,str):
                    url='https://'+location+a.get('url_path','')
                else:
                    url=location.get('url')
                    if not url and location.get('host'):
                        url='https://'+location['host']+location.get('path',a.get('url_path',''))
                if not url and a.get('url_path') and isinstance(a.get('url_location'),dict):
                    host=a['url_location'].get('host')
                    if host:url='https://'+host+a['url_path']
                if url:
                    items[pic['photoGuid']]=(keyhash,pic.get('dateCreated'),url)
                    break
    return items

def date_prefix(value):
    try:
        if isinstance(value,(int,float)):
            value=datetime.fromtimestamp(value/1000 if value>1e11 else value,timezone.utc).isoformat()
        return datetime.strptime(str(value)[:10],'%Y-%m-%d').date().isoformat()
    except (ValueError,OSError,OverflowError):return 'unknown'

def sync(key,root,progress):
    readers=(legacy,modern) if len(key)<=16 else (modern,legacy)
    for reader in readers:
        try:
            items=reader(key)
            if items:break
        except Exception:continue
    else:raise ValueError('empty or inaccessible')
    directory=root/hashlib.sha256(key.encode()).hexdigest()
    directory.mkdir(parents=True,exist_ok=True)
    names=set()
    failed=0
    for i,(ident,(checksum,date,url)) in enumerate(items.items(),1):
        progress(f'iCloud · {i} van {len(items)}')
        digest=hashlib.sha256((ident+str(checksum)).encode()).hexdigest()
        path=directory/(date_prefix(date)+'-'+digest+'.jpg')
        tmp=directory/'.incomplete'
        try:
            if not path.exists():
                tmp.write_bytes(fetch(url))
                with Image.open(tmp) as img:
                    if img.format not in ('JPEG','PNG','HEIF','HEIC','WEBP') or img.width*img.height>60_000_000:raise ValueError()
                    img.thumbnail((64,64));img.load()
                tmp.replace(path)
            names.add(path)
        except Exception:
            failed+=1
            tmp.unlink(missing_ok=True)
            if failed>=10 and not names:raise ValueError('download')
    if not names: raise ValueError('no images')
    if not failed:
        for old in directory.glob('*.jpg'):
            if old not in names and re.fullmatch(r'(?:unknown|\d{4}-\d\d-\d\d)-[a-f0-9]{64}\.jpg',old.name):old.unlink()
    return directory,failed
