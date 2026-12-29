"""Disk accounting and eviction for app-created copies only."""
import hashlib
from pathlib import Path
import os
import re
import shutil
import stat
import tempfile
import time
from gallery import DATA, OUT, SRC, load, save

MB=1_000_000
DEFAULTS=dict(total=2000,cloud=1000,guest=500,reserve=2000,days=7,auto=True,clearGuest=True)
LIMITS=dict(total=(1,1000000),cloud=(1,1000000),guest=(1,1000000),reserve=(1,1000000),days=(1,3650))
ROOTS=dict(cloud=DATA/'icloud',guest=DATA/'guest-icloud')
SETTINGS=DATA/'storage.json'
INDEX=DATA/'downloads.json'
STAGED=DATA/'render-files.json'
QUEUE=DATA/'queue.json'
options={**DEFAULTS,**load(SETTINGS,{})}

class Full(Exception):pass

def validate(values):
    if not isinstance(values,dict) or values.keys()!=DEFAULTS.keys():raise ValueError()
    for k,v in values.items():
        if k in LIMITS:
            lo,hi=LIMITS[k]
            if type(v)!=int or not lo<=v<=hi:raise ValueError()
        elif type(v)!=bool:raise ValueError()

def configure(values):
    validate(values)
    save(SETTINGS,values)
    options.update(values)

def free(folder):
    return shutil.disk_usage(folder).free

def guard(folder,amount=0):
    if free(folder)<options['reserve']*MB+amount:raise Full()

def check_paths():
    roots=[p.resolve() for p in (SRC,DATA,OUT)]
    if any(p==q or p in q.parents for i,p in enumerate(roots) for j,q in enumerate(roots) if i!=j):
        raise ValueError('Overlapping storage paths')
    if any(p.is_symlink() for p in (DATA,OUT,*ROOTS.values(),INDEX,SETTINGS,STAGED,QUEUE)):
        raise ValueError('Unsafe storage path')

def files(root):
    if root.is_symlink():return
    for folder,dirs,names in os.walk(root):
        for name in names:
            path=Path(folder)/name
            try:
                info=path.lstat()
                if stat.S_ISREG(info.st_mode):yield path,info.st_size
            except FileNotFoundError:pass

def size(root):
    return sum(n for _,n in files(root))

def owned(path,rec,verify=False):
    try:
        info=path.lstat()
        return (stat.S_ISREG(info.st_mode) and info.st_nlink==1 and
                [info.st_ino,info.st_size,info.st_mtime_ns]==rec['tag'] and
                (not verify or hashlib.sha256(path.read_bytes()).hexdigest()==rec['hash']))
    except (OSError,KeyError):return False

def intact(path,digest):
    """A regular file of our own with exactly this content."""
    try:
        info=path.lstat()
        return stat.S_ISREG(info.st_mode) and info.st_nlink==1 and hashlib.sha256(path.read_bytes()).hexdigest()==digest
    except OSError:return False

def record(path,raw):
    info=path.lstat()
    return dict(tag=[info.st_ino,len(raw),info.st_mtime_ns],
                hash=hashlib.sha256(raw).hexdigest(),used=time.time())

def entries(kind,index):
    for name,rec in index.get(kind,{}).items():
        if re.fullmatch(r'[a-f0-9]{64}\.cache',name):
            path=ROOTS[kind]/name
            if owned(path,rec):yield path,rec

def report():
    check_paths()
    index=load(INDEX,{})
    sizes={k:size(p) for k,p in ROOTS.items()}
    managed=sum(r['tag'][1] for k in ROOTS for _,r in entries(k,index))
    previews=other=temporary=0
    for path,n in files(DATA):
        if any(root in path.parents for root in ROOTS.values()):continue
        if re.fullmatch(r'frame-\d{3}\.jpg|\.next-\d{3}',path.name):previews+=n
        elif path.name.startswith('.render-'):temporary+=n
        else:other+=n
    output=0
    for path,n in files(OUT):
        if path.name.startswith('.render-'):temporary+=n
        elif re.fullmatch(r'frame-\d{3}\.jpg|\.next-\d{3}',path.name):output+=n
        else:other+=n
    sizes.update(output=output,previews=previews,other=other,temporary=temporary)
    return dict(options=options.copy(),sizes=sizes,total=sum(sizes.values()),
                protected=max(0,sizes['cloud']+sizes['guest']-managed),
                free=min(free(DATA),free(OUT)))

def clean(kind,*,clear=False,expire=False,extra=0,keep=(),album=None,budget_extra=0):
    check_paths()
    index=load(INDEX,{})
    root=ROOTS[kind]
    limit=options[kind]*MB
    if extra>limit:raise Full()
    used=size(root)
    total=size(DATA)+size(OUT)
    extra_total=extra+budget_extra
    deficit=free(DATA)-options['reserve']*MB-extra_total
    removed=0
    cutoff=time.time()-options['days']*86400
    for path,rec in sorted(entries(kind,index),key=lambda x:x[1]['used']):
        if path.name in keep:continue
        if not (clear or (expire and rec['used']<cutoff) or
                (album and rec.get('album')!=album) or used+extra>limit or
                total+extra_total-removed>options['total']*MB or deficit+removed<0):continue
        if not owned(path,rec,True):continue
        path.unlink()
        del index[kind][path.name]
        removed+=rec['tag'][1]
        used-=rec['tag'][1]
    if removed:save(INDEX,index)
    return removed

def cache_fits(amount):
    # The NAS metadata index is optional. Skip it before sacrificing slide space.
    return (size(DATA)+size(OUT)+amount<=options['total']*MB and
            free(DATA)>=options['reserve']*MB+amount)

def space(folder,amount,keep=()):
    # Account for temporary and final images simultaneously.
    if size(DATA)+size(OUT)+amount>options['total']*MB or free(folder)<options['reserve']*MB+amount:
        if options['auto']:
            for kind in ROOTS:
                clean(kind,keep=keep,budget_extra=amount)
        if size(DATA)+size(OUT)+amount>options['total']*MB:raise Full()
    guard(folder,amount)

def discard_staged():
    check_paths()
    removed=0
    for name,rec in load(STAGED,{}).items():
        if not re.fullmatch(r'\.render-[a-zA-Z0-9_-]+',name):continue
        path=(OUT if rec['output'] else DATA)/name
        if owned(path,rec,True):
            path.unlink()
            removed+=rec['tag'][1]
    if STAGED.exists():save(STAGED,{})
    return removed

def maintain(manual=False,clear=False):
    if not (manual or options['auto']):return 0
    return discard_staged()+sum(clean(k,clear=clear,expire=True) for k in ROOTS)

def cached(photo):
    check_paths()
    kind=photo['kind']
    name=photo['id']+'.cache'
    path=ROOTS[kind]/name
    rec=load(INDEX,{}).get(kind,{}).get(name)
    if rec and owned(path,rec,True):return path

def materialize(photo,keep,download):
    kind=photo['kind']
    root=ROOTS[kind]
    path=cached(photo)
    if path:
        index=load(INDEX,{})
        index[kind][path.name]['used']=time.time()
    else:
        guard(DATA)
        raw=download(photo)
        name=photo['id']+'.cache'
        if not re.fullmatch(r'[a-f0-9]{64}\.cache',name):raise ValueError()
        if size(root)+len(raw)>options[kind]*MB:
            if options['auto']:clean(kind,extra=len(raw),keep=keep)
            if size(root)+len(raw)>options[kind]*MB:raise Full()
        space(DATA,len(raw)+65536+(INDEX.stat().st_size if INDEX.exists() else 0),keep)
        root.mkdir(exist_ok=True)
        path=root/name
        index=load(INDEX,{})
        if path.is_file() and not path.is_symlink():
            # Een bestand dat niet meer in de index staat, zoals na een teruggezette back-up. Bewaar het, maar gebruik het niet.
            # A file the index no longer knows, for example after restoring a backup. Keep it, but do not use it.
            if path.read_bytes()==raw:path.unlink()
            else:path.rename(root/f'{name}.{time.time_ns()}.old')
        with path.open('xb') as f:
            try:
                f.write(raw)
                f.flush()
            except Exception:
                path.unlink(missing_ok=True)
                raise
        index.setdefault(kind,{})[name]=dict(record(path,raw),album=photo['album'])
    save(INDEX,index)
    keep.add(path.name)
    return path

class Batch:
    """Stage both variants on their own volumes before replacing any slide."""
    def __init__(self):
        self.items=[]
        self.journal=load(STAGED,{})

    def add(self,path,raw):
        space(path.parent,len(raw)+65536)
        with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.render-',delete=False) as f:
            tmp=Path(f.name)
            self.items.append((tmp,path))
            f.write(raw)
        if path.parent==OUT:tmp.chmod(0o644)
        self.journal[tmp.name]=dict(record(tmp,raw),output=path.parent==OUT)
        save(STAGED,self.journal)

    def close(self):
        for tmp,_ in self.items:
            tmp.unlink(missing_ok=True)
            self.journal.pop(tmp.name,None)
        if STAGED.exists():save(STAGED,self.journal)
