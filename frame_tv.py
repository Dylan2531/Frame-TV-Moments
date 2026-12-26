"""One local Samsung Frame. All TV operations are serialized by the gallery worker."""
import hashlib
import http.client
import local_net
from local_net import address
from art_protocol import ArtSession
import json
import random
import re
import time
from contextlib import closing
from gallery import DATA, OUT, load, save

CONFIG=DATA/'television.json'
INTERVALS={'3min':3,'5min':5,'15min':15,'1h':60,'12h':720,'1d':1440,'7d':10080}
# De tv kent niets korter dan 3 minuten. Deze tijden (in seconden) verzorgt de app zelf.
# The TV offers nothing below 3 minutes. The app drives these intervals (in seconds) itself.
OWN_INTERVALS={'30s':30,'1min':60}
POLL=20

def settings(data):
    host=address(data['host'])
    mac=data.get('mac','').strip().replace(':','').replace('-','').upper()
    if mac and (not re.fullmatch('[A-F0-9]{12}',mac) or int(mac[:2],16)&1 or int(mac,16)==0):
        raise ValueError()
    name=data['name'].strip()
    if not 1<=len(name)<=60 or type(data['automatic'])!=bool or type(data['shuffle'])!=bool:
        raise ValueError()
    return dict(host=host,name=name,mac=mac,automatic=data['automatic'],shuffle=data['shuffle'])

def discover():
    return local_net.request('discover')['found']

def device(host):
    with closing(http.client.HTTPConnection(address(host),8001,timeout=3)) as conn:
        conn.sock=local_net.tcp(host,8001,3)
        conn.request('GET','/api/v2/')
        response=conn.getresponse()
        if response.status!=200:raise ValueError()
        info=json.loads(response.read(65536))
    item=info['device']
    ident=item.get('duid') or info.get('id')
    if not ident or not isinstance(ident,str):raise ValueError()
    return hashlib.sha256(ident.encode()).hexdigest(),str(item.get('PowerState','')).lower()

def channel(config,timeout=10):
    return ArtSession(config,timeout)

def wake(mac,host):
    local_net.request('wake',host=host,mac=mac)

def fingerprint(art,cid):
    thumb=art.get_thumbnail(cid)
    if not thumb:raise ValueError('thumbnail')
    return hashlib.sha256(thumb).hexdigest()

def inventory(art):
    items=art.available()
    if not isinstance(items,list):raise ValueError('inventory')
    return {item['content_id'] for item in items}

class Television:
    def __init__(self):
        self.config=load(CONFIG,{})
        self.mode='unknown'
        self.current=''
        self.notice=''
        self.found=[]
        self.progress=''
        self.next_sync=0
        self.current_id=''
        self.queue=[]
        self.next_change=0

    def public(self):
        c=self.config
        return dict(connected=bool(c),canShow=bool(c),mode=self.mode,duration=c.get('duration',''),
                    television={**{k:c[k] for k in ('host','name','mac','automatic','shuffle','lastSync') if k in c},
                                'current':self.current,'found':self.found,'notice':self.notice,'progress':self.progress})

    def persist(self,**values):
        updated={**self.config,**values}
        save(CONFIG,updated)
        self.config=updated

    def power(self,config):
        ident,power=device(config['host'])
        if ident!=config['id']:raise ValueError('different TV')
        return power

    def pair(self,values):
        ident,power=device(values['host'])
        if power!='on':raise ValueError('standby')
        same=self.config.get('id')==ident
        candidate={**(self.config if same else {}),**values,'id':ident}
        with closing(channel(candidate,45)) as art:
            art.open()
            mode=art.get_artmode()
            if mode not in ('on','off'):raise ValueError('no art channel')
            candidate.update(token=art.token,pin=art.pin)
        save(CONFIG,candidate)
        self.config=candidate
        self.mode='art' if power=='on' and mode=='on' else 'watching' if power=='on' else 'unknown'
        self.current=''
        self.next_sync=0
        self.notice='paired'

    def require_art(self,art):
        if self.power(self.config)!='on' or art.get_artmode()!='on':
            self.mode='unknown'
            raise ValueError('inactive')

    def own_interval(self):
        return OWN_INTERVALS.get(self.config.get('duration'))

    def wait(self):
        # Seconds until the worker should look at the TV again.
        if self.mode!='art' or not self.own_interval():return POLL
        return min(POLL,max(0,self.next_change-time.monotonic()))

    def restart_rotation(self):
        self.queue=[]
        self.next_change=time.monotonic()+(self.own_interval() or 0)

    def rotate(self,art,slides):
        registry=load(DATA/('tv-art-'+self.config['id']+'.json'),{})
        uploaded={}
        for cid,rec in registry.items():uploaded.setdefault(rec['digest'],cid)
        cids=list(dict.fromkeys(uploaded[s['fileHash']] for s in slides if s.get('fileHash') in uploaded))
        if len(cids)<2:return
        self.queue=[cid for cid in self.queue if cid in cids and cid!=self.current_id]
        if not self.queue:
            if self.config['shuffle']:order=random.sample(cids,len(cids))
            else:
                start=cids.index(self.current_id)+1 if self.current_id in cids else 0
                order=cids[start:]+cids[:start]
            self.queue=[cid for cid in order if cid!=self.current_id]
        # Selecting an image forces Art Mode, so check again that nobody is watching.
        self.require_art(art)
        cid=self.queue.pop(0)
        art.select_image(cid,show=True)
        self.current_id=cid

    def interval(self,art,value):
        self.require_art(art)
        if value in OWN_INTERVALS:
            # Stop the TV's own slideshow where supported, so the two do not alternate.
            for key in ('slideshow','auto_rotation'):
                try:
                    if art.rotation(key,'off',self.config['shuffle']).get('value')=='off':break
                except Exception:
                    self.require_art(art)
            self.persist(duration=value)
            self.queue=[]
            self.next_change=0
            return
        for key in ('slideshow','auto_rotation'):
            try:
                result=art.rotation(key,INTERVALS[value],self.config['shuffle'])
                if str(result.get('value'))==str(INTERVALS[value]):
                    self.persist(duration=value)
                    return
            except Exception:
                self.require_art(art)
        raise ValueError('interval')

    def sync(self,art,slides,show=False):
        if not slides:return
        # The registry is tied to the TV identity, never to an IP address alone.
        path=DATA/('tv-art-'+self.config['id']+'.json')
        registry=load(path,{})
        live=inventory(art)
        if not live and registry:raise ValueError('unconfirmed inventory')
        desired=[]
        for slide in slides:
            name=slide['file']
            if not re.fullmatch(r'frame-\d{3}\.jpg',name) or (OUT/name).is_symlink():raise ValueError()
            digest=hashlib.sha256((OUT/name).read_bytes()).hexdigest()
            if digest!=slide.get('fileHash',digest):raise ValueError('changed slide')
            desired.append((name,digest))
        selected=[]
        for index,(name,digest) in enumerate(desired):
            self.progress=f'{index+1} / {len(desired)}'
            cid=next((key for key,rec in registry.items()
                      if key in live and rec['digest']==digest),None)
            if cid is None:
                raw=(OUT/name).read_bytes()
                if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError()
                self.require_art(art)
                cid=art.upload(raw)
                if not isinstance(cid,str) or not re.fullmatch('MY[_-][A-Za-z0-9_-]+',cid) or cid in live:
                    raise ValueError('unverified upload')
                live.add(cid)
                registry[cid]=dict(digest=digest,thumb='')
                save(path,registry)
                try:registry[cid]['thumb']=fingerprint(art,cid)
                except Exception:pass
                save(path,registry)
                if index+1<len(desired):time.sleep(3)
            selected.append(cid)
        confirmed=inventory(art)
        if not set(selected)<=confirmed:raise ValueError('incomplete')
        if show or (self.current_id in registry and self.current_id not in selected):
            self.require_art(art)
            art.select_image(selected[0],show=True)
            self.current_id=art.get_current().get('content_id','')
            if self.current_id!=selected[0]:
                time.sleep(2)
                self.current_id=art.get_current().get('content_id','')
                if self.current_id!=selected[0]:raise ValueError('display unconfirmed')
            self.restart_rotation()
        skipped=False
        for cid,rec in list(registry.items()):
            if cid in selected:continue
            if cid in confirmed:
                if cid==self.current_id:
                    skipped=True
                    continue
                if not rec.get('thumb') or not re.fullmatch('MY[_-][A-Za-z0-9_-]+',cid):
                    skipped=True
                    continue
                try:matches=fingerprint(art,cid)==rec['thumb']
                except Exception:matches=False
                if not matches:
                    skipped=True
                    continue
                self.require_art(art)
                if not art.delete(cid):raise ValueError('delete')
            del registry[cid]
            save(path,registry)
        self.current=next((name for (name,_),cid in zip(desired,selected) if cid==self.current_id),'')
        self.persist(lastSync=time.time())
        self.notice='protected' if skipped else 'sent'

    def run(self,action,slides,job):
        self.progress=''
        if action=='discover':
            self.found=discover()
            self.notice='found' if self.found else 'none'
            return
        if action=='pair':return self.pair(job['options'])
        if action=='disconnect':
            save(CONFIG,{})
            self.__init__()
            return
        if action=='preferences':
            values=job['options']
            if values['host']!=self.config['host']:raise ValueError()
            self.persist(**values)
            self.notice='saved'
            self.queue=[]
            self.next_sync=0
            return
        if not self.config:return
        self.current=''
        self.mode='unknown'
        show=action=='show'
        try:power=self.power(self.config)
        except (OSError,http.client.HTTPException):power='unreachable'
        if power!='on' and show and power in ('off','standby','unreachable'):
            if not self.config['mac']:
                self.notice='mac'
                return
            wake(self.config['mac'],self.config['host'])
            for _ in range(25):
                time.sleep(2)
                try:power=self.power(self.config)
                except (OSError,http.client.HTTPException):continue
                if power=='on':break
        if power!='on':
            self.mode='off' if power in ('standby','off') else 'unknown'
            if action!='poll':self.notice='inactive'
            return
        with closing(channel(self.config)) as art:
            art.open()
            if art.pin!=self.config.get('pin') or art.token!=self.config.get('token'):
                self.persist(pin=art.pin,token=art.token)
            mode=art.get_artmode()
            if show and mode=='off':
                art.set_artmode(True)
                for _ in range(10):
                    time.sleep(1)
                    mode=art.get_artmode()
                    if mode=='on':break
            self.mode={'off':'watching','on':'art'}.get(mode,'unknown')
            if action=='testTV':
                self.notice='tested'
                return
            if self.mode!='art':
                if action!='poll':self.notice='inactive'
                return
            if action=='duration':
                self.interval(art,job['duration'])
                self.notice='ownInterval' if self.own_interval() else 'interval'
                return
            self.current_id=''
            try:self.current_id=art.get_current().get('content_id','')
            except Exception:pass
            if not slides:return
            if action=='poll' and self.own_interval() and time.monotonic()>=self.next_change:
                self.next_change=time.monotonic()+self.own_interval()
                self.rotate(art,slides)
            if action=='poll' and (not self.config['automatic'] or time.monotonic()<self.next_sync):
                registry=load(DATA/('tv-art-'+self.config['id']+'.json'),{})
                digest=registry.get(self.current_id,{}).get('digest')
                self.current=next((s['file'] for s in slides if digest and s.get('fileHash')==digest),'')
                return
            self.next_sync=time.monotonic()+60
            self.sync(art,slides,show)
