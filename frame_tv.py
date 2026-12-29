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

class Paused(Exception):
    """The upload makes way for something else and continues later."""

class Television:
    # De server vult dit in om te tonen wat er gebeurt. / The server sets this to show what is going on.
    report=staticmethod(lambda key,number=0,total=0:None)
    pause=staticmethod(lambda:False)

    def __init__(self):
        self.config=load(CONFIG,{})
        # Sinds 27 december 2026 staat schudden standaard aan, ook voor een al gekoppelde tv.
        # Shuffling is on by default since 27 December 2026, also for a TV that was already paired.
        # shuffled: de volgorde die de tv zelf kreeg. / The order the TV itself was given.
        if self.config and 'shuffled' not in self.config:self.persist(shuffle=True,shuffled=None)
        self.mode='unknown'
        self.current=''
        self.notice=''
        self.found=[]
        self.progress=''
        self.next_sync=0
        self.current_id=''
        self.queue=[]
        self.next_change=0
        self.gradual=False
        self.refused=False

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
        self.report('connect')
        ident,power=device(values['host'])
        if power!='on':raise ValueError('standby')
        same=self.config.get('id')==ident
        candidate={**(self.config if same else {}),**values,'id':ident,'shuffled':None}
        self.report('permission')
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
        """Seconds between slides when the app changes them, otherwise None."""
        value=self.config.get('duration')
        if value in OWN_INTERVALS:return OWN_INTERVALS[value]
        if self.config.get('driver')=='app' and value in INTERVALS:return INTERVALS[value]*60

    def align(self,art):
        # Alleen de app kent de volgorde van geleidelijke collages. De tv zou ze door elkaar tonen.
        # Only the app knows the order of gradual collages. The TV would mix them up.
        value=self.config.get('duration')
        driven=self.config.get('driver')=='app'
        if value not in INTERVALS:return
        if driven==self.gradual:
            if not driven and self.config.get('shuffled')!=self.config['shuffle']:
                # Geef een gewijzigde volgorde één keer door. / Pass a changed order on once.
                try:self.interval(art,value)
                except ValueError:
                    self.require_art(art)
                    self.persist(shuffled=self.config['shuffle'])
            return
        if self.gradual:self.interval(art,value)
        elif not self.refused:
            try:self.interval(art,value)
            except ValueError:
                self.require_art(art)
                # De tv weigert, dus de app blijft wisselen. / The TV refuses, so the app keeps changing slides.
                self.refused=True

    def order(self,cids,first):
        """Slides in display order. Gradual steps of one collage stay together, also when shuffled."""
        if not self.config['shuffle']:
            start=cids.index(self.current_id)+1 if self.current_id in cids else 0
            return cids[start:]+cids[:start]
        groups=[]
        for cid in cids:
            if cid in first or not groups:groups.append([])
            groups[-1].append(cid)
        random.shuffle(groups)
        # Maak de huidige collage eerst af. / Finish the current collage first.
        for group in groups:
            if len(group)>1 and self.current_id in group:
                at=group.index(self.current_id)+1
                groups.remove(group)
                groups=[group[at:],*groups,group[:at]]
                break
        return [cid for group in groups for cid in group]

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
            first={uploaded.get(s.get('fileHash')) for s in slides if not s.get('changed')}
            self.queue=[cid for cid in self.order(cids,first) if cid!=self.current_id]
        # Selecting an image forces Art Mode, so check again that nobody is watching.
        self.require_art(art)
        cid=self.queue.pop(0)
        art.select_image(cid,show=True)
        self.current_id=cid

    def interval(self,art,value):
        self.require_art(art)
        if value in OWN_INTERVALS or self.gradual:
            # Stop the TV's own slideshow where supported, so the two do not alternate.
            for key in ('slideshow','auto_rotation'):
                try:
                    if art.rotation(key,'off',self.config['shuffle']).get('value')=='off':break
                except Exception:
                    self.require_art(art)
            self.persist(duration=value,driver='app')
            self.queue=[]
            self.next_change=0
            return
        for key in ('slideshow','auto_rotation'):
            try:
                result=art.rotation(key,INTERVALS[value],self.config['shuffle'])
                if str(result.get('value'))==str(INTERVALS[value]):
                    self.persist(duration=value,driver='tv',shuffled=self.config['shuffle'])
                    return
            except Exception:
                self.require_art(art)
        raise ValueError('interval')

    def upload(self,art,raw,live):
        """Returns the content id and whether the TV confirmed it. The id is None if this slide failed."""
        self.require_art(art)
        try:
            cid=art.upload(raw)
            if not isinstance(cid,str) or not re.fullmatch('MY[_-][A-Za-z0-9_-]+',cid) or cid in live:
                raise ValueError('unverified upload')
            return cid,True
        except (OSError,EOFError,ValueError,KeyError) as e:
            print(f'Tv-upload {self.progress} mislukt / TV upload failed: {type(e).__name__}',flush=True)
        # Begin met een schone verbinding en kijk of het beeld toch is aangekomen.
        # Start with a clean connection and see whether the image arrived after all.
        art.close()
        time.sleep(3)
        art.open()
        added=[cid for cid in inventory(art)-live if re.fullmatch('MY[_-][A-Za-z0-9_-]+',cid)]
        return (added[0] if len(added)==1 else None),False

    def sync(self,art,slides,show=False):
        if not slides:return
        # The registry is tied to the TV identity, never to an IP address alone.
        path=DATA/('tv-art-'+self.config['id']+'.json')
        registry=load(path,{})
        self.report('compare')
        live=inventory(art)
        # Een tv die net opstart kan ten onrechte niets melden. Vraag het daarom nog twee keer.
        # A TV that is still starting up may wrongly report nothing, so ask twice more.
        for _ in range(2):
            if live or not registry:break
            art.close()
            time.sleep(3)
            art.open()
            live=inventory(art)
        desired=[]
        for slide in slides:
            name=slide['file']
            if not re.fullmatch(r'frame-\d{3}\.jpg',name) or (OUT/name).is_symlink():raise ValueError()
            digest=hashlib.sha256((OUT/name).read_bytes()).hexdigest()
            if digest!=slide.get('fileHash',digest):raise ValueError('changed slide')
            desired.append((name,digest))
        selected=[]
        missed=streak=0
        for index,(name,digest) in enumerate(desired):
            self.progress=f'{index+1} / {len(desired)}'
            cid=next((key for key,rec in registry.items()
                      if key in live and rec['digest']==digest),None)
            if cid is None:
                if self.pause():raise Paused()
                raw=(OUT/name).read_bytes()
                if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError()
                self.report('upload',index+1,len(desired))
                cid,sure=self.upload(art,raw,live)
                if cid is None:
                    # Eén lastig beeld houdt de rest niet tegen. / One difficult image does not hold up the rest.
                    missed+=1
                    streak+=1
                    if streak>1:raise ConnectionError('uploads failing')
                    continue
                streak=0
                live.add(cid)
                registry[cid]=dict(digest=digest,thumb='')
                save(path,registry)
                # Zonder bevestiging geen kenmerk, zodat de app dit beeld nooit zelf verwijdert.
                # Without confirmation no fingerprint, so the app never deletes this image by itself.
                try:
                    if sure:registry[cid]['thumb']=fingerprint(art,cid)
                except Exception:pass
                save(path,registry)
                if index+1<len(desired):time.sleep(3)
            selected.append(cid)
        if not selected:raise ValueError('nothing uploaded')
        self.report('confirm')
        confirmed=inventory(art)
        if not set(selected)<=confirmed:raise ValueError('incomplete')
        if show or (self.current_id in registry and self.current_id not in selected):
            self.report('show')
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
                self.report('remove')
                try:matches=fingerprint(art,cid)==rec['thumb']
                except Exception:matches=False
                if not matches:
                    skipped=True
                    continue
                self.require_art(art)
                if not art.delete(cid):raise ValueError('delete')
            del registry[cid]
            save(path,registry)
        digest=registry.get(self.current_id,{}).get('digest')
        self.current=next((name for name,d in desired if d==digest),'')
        self.persist(lastSync=time.time())
        self.notice='partial' if missed else 'protected' if skipped else 'sent'

    def run(self,action,slides,job):
        self.progress=''
        self.gradual=any(s.get('changed') for s in slides)
        if self.gradual:self.refused=False
        if action=='discover':
            self.report('discover')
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
        # Een hervatte opdracht zet de tv niet nog eens aan. / A resumed command does not turn the TV on again.
        rouse=show and not job.get('again')
        self.report('connect')
        try:power=self.power(self.config)
        except (OSError,http.client.HTTPException):power='unreachable'
        if power!='on' and rouse and power in ('off','standby','unreachable'):
            if not self.config['mac']:
                self.notice='mac'
                return
            self.report('wake')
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
            if rouse and mode=='off':
                self.report('artMode')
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
                self.report('interval')
                self.interval(art,job['duration'])
                self.notice='ownInterval' if self.own_interval() else 'interval'
                return
            self.current_id=''
            try:self.current_id=art.get_current().get('content_id','')
            except Exception:pass
            if not slides:return
            if action=='poll':self.align(art)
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
