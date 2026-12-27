"""Openbaar album van Google Foto's, zonder Google-account. / Public Google Photos album reader. No Google account or cookies.

Google heeft hier geen officiële koppeling voor. Dit is hetzelfde verzoek als dat van de openbare albumpagina.
Google offers no official interface for this. It is the same request the public album page makes.
"""
import json, re
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote
import local_net

# Zo herkent de rest van de app een bewaarde Google-link. / How the rest of the app recognises a stored Google link.
MARK='google:'
PAGE='https://photos.google.com/_/PhotosUi/data/batchexecute'
SHARE=re.compile(r'https://photos\.google\.com/(?:u/\d/)?share/([\w-]{10,200})/?\?(?:[^#\s"<>]*?&)?key=([\w-]{6,200})',re.ASCII)
SHORT=re.compile(r'https://photos\.app\.goo\.gl/([\w-]{6,80})/?(?:[?#].*)?',re.ASCII)
# Ruim genoeg voor een 4K-collage. / Ample for a 4K slide.
SIZE='=w4096-h4096-rj'
VIDEO='76647426'

def token(link):
    link=link.strip()
    if m:=SHORT.fullmatch(link):return MARK+m[1]
    if m:=SHARE.match(link):return MARK+m[1]+':'+m[2]
    raise ValueError('link')

def is_google(key):
    return key.startswith(MARK)

def resolve(key):
    """The album and access key. A short link has to be looked up first."""
    parts=key.removeprefix(MARK).split(':')
    if len(parts)==1:
        found=SHARE.search(unquote(local_net.request('album',url='https://photos.app.goo.gl/'+parts[0],body=None).decode('utf-8','replace')).replace('&amp;','&'))
        if not found:raise ValueError('not a shared album')
        parts=found.groups()
    return parts

def answer(raw):
    """Google puts a guard line before the JSON."""
    text=raw.decode()
    rows,_=json.JSONDecoder().raw_decode(text,text.index('['))
    return json.loads(next(row[2] for row in rows if row[:2]==['wrb.fr','snAcKc']))

def items(key):
    album,access=resolve(key)
    found={};after=None
    for _ in range(200):
        call=['snAcKc',json.dumps([album,after,None,access]),None,'generic']
        page=answer(local_net.request('album',url=PAGE,body=[[call]]))
        for item in page[1] or []:
            extra=item[-1] if isinstance(item[-1],dict) else {}
            if VIDEO in extra:continue
            try:date=(datetime(1970,1,1,tzinfo=timezone.utc)+timedelta(milliseconds=item[2])).isoformat()
            except (TypeError,OverflowError):date=None
            # item[3] is in elk album gelijk voor dezelfde foto. / The same for one photo in every album.
            found[item[0]]=(item[3] if isinstance(item[3],str) else '',date,item[1][0]+SIZE)
        after=page[2] if len(page)>2 else None
        if not after:return found
    raise ValueError('pagination')
