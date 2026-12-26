"""Aanmelden met een cookie / Cookie sign-in for the web app."""
import hashlib,hmac,secrets,tempfile,threading,time
from pathlib import Path
from gallery import DATA

COOKIE='frame_session'
DAYS=90
TRIES=5
PAUSE=60
SECRET=DATA/'session.key'
guard=threading.Lock()
failures={}
password=key=b''

def start(value):
    """Een ander wachtwoord maakt alle aanmeldingen ongeldig. / A new password signs every device out."""
    global password,key
    if not SECRET.is_file() or len(SECRET.read_text())!=64:
        with tempfile.NamedTemporaryFile('w',dir=DATA,delete=False) as f:f.write(secrets.token_hex(32))
        Path(f.name).replace(SECRET)
    password=value.encode()
    key=hmac.digest(SECRET.read_text().encode(),password,'sha256')

def sign(expires):
    return hmac.new(key,expires.encode(),hashlib.sha256).hexdigest()

def valid(header):
    for part in header.split(';'):
        name,_,value=part.strip().partition('=')
        expires,_,mark=value.partition('.')
        if (name==COOKIE and key and expires.isascii() and expires.isdigit() and len(expires)<12 and
                hmac.compare_digest(mark.encode(),sign(expires).encode())):
            return int(expires)>time.time()
    return False

def cookie(secure,clear=False):
    age=0 if clear else DAYS*86400
    expires=str(int(time.time())+age)
    value='' if clear else expires+'.'+sign(expires)
    return f'{COOKIE}={value}; Path=/; Max-Age={age}; HttpOnly; SameSite=Lax'+('; Secure' if secure else '')

def attempt(address,given):
    """Geeft ok, wrong of wait. / Returns ok, wrong or wait."""
    now=time.monotonic()
    with guard:
        for old in [a for a,(_,last) in failures.items() if now-last>=PAUSE]:del failures[old]
        count=failures.get(address,(0,0))[0]
        if count>=TRIES:return 'wait'
        if password and hmac.compare_digest(given.encode(),password):
            failures.pop(address,None)
            return 'ok'
        failures[address]=(count+1,now)
        return 'wrong'
