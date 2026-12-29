"""Openbaar album zonder Apple ID. / Public album reader. No Apple ID, cookies, or local filenames from the network.

Albums van Google Foto's gaan via gphotos.py. / Google Photos albums go through gphotos.py.
"""
import io, hashlib, json, os, re, string, uuid
from datetime import datetime, timezone
from urllib.parse import urlencode
import gphotos, local_net
from urllib.error import HTTPError
from PIL import Image

def token(link):
    try:return gphotos.token(link)
    except ValueError:pass
    m=re.fullmatch(r'https://(?:(?:www\.)?icloud\.com/(?:sharedalbum|photos)/#?|photos\.icloud\.com/shared/album/)([\w-]{6,160})(?:[?#/].*)?',link.strip(),re.ASCII)
    if not m: raise ValueError('link')
    return m[1]

def fetch(url,body=None):
    local_net.album_url(url,body is not None)
    raw=local_net.request('album',url=url,body=body)
    return json.loads(raw) if body is not None else raw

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

def listing(key,kind):
    if gphotos.is_google(key):readers=(gphotos.items,)
    else:readers=(legacy,modern) if len(key)<=16 else (modern,legacy)
    for reader in readers:
        try:
            items=reader(key)
            if items:break
        except Exception:continue
    else:raise ValueError('empty or inaccessible')
    album=hashlib.sha256(key.encode()).hexdigest()
    photos={}
    for ident,(checksum,date,url) in items.items():
        digest=hashlib.sha256((album+str(checksum or ident)).encode()).hexdigest()
        prefix=date_prefix(date)
        photos[digest]=dict(id=digest,date='' if prefix=='unknown' else prefix,
                            kind=kind,album=album,same=str(checksum or ident),url=url,name=prefix+'-'+digest[:8]+'.jpg')
    return list(photos.values())

class Unreadable(Exception):
    """One photo cannot be used. The rest of the album still can."""

class Unavailable(Unreadable):
    """The photo did not arrive this time. It may work in a next set."""

def download(photo):
    try:raw=fetch(photo['url'])
    except (OSError,ValueError) as e:raise Unavailable(type(e).__name__) from e
    try:
        with Image.open(io.BytesIO(raw)) as im:
            # MPO: een JPEG met extra beeld, zoals iPhones die maken. / A JPEG with an extra image, as iPhones write them.
            if im.format not in ('JPEG','MPO','PNG','HEIF','HEIC','WEBP'):raise Unreadable('format '+str(im.format))
            if im.width*im.height>60_000_000:raise Unreadable('too large')
            im.thumbnail((64,64))
            im.load()
    except Unreadable:raise
    except Exception as e:raise Unreadable(type(e).__name__) from e
    return raw
