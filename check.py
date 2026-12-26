"""Controleer de draaiende testapp / Check the running test app."""
import json, os, time
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, build_opener

url = 'http://127.0.0.1:8080/'
jar = CookieJar()
browser = build_opener(HTTPCookieProcessor(jar))

def get(path, data=None):
    with browser.open(url+path, data, timeout=5) as response:
        return response.read()

try:
    get('state')
    raise RuntimeError('Geen login vereist / Login not required')
except HTTPError as error:
    if error.code != 401:
        raise
assert b'action="/login"' in get('')
get('login', urlencode(dict(password='onjuist')).encode())
assert not len(jar)
get('login', urlencode(dict(password=os.environ['FRAME_PASSWORD'])).encode())
assert len(jar)==1

assert b'id="hero"' in get('')
for _ in range(90):
    state = json.loads(get('state'))
    if not state['busy'] and state['slides']:
        break
    time.sleep(1)
else:
    raise RuntimeError('Geen collages / No slides')
assert get(state['slides'][0]['file']).startswith(b'\xff\xd8')
print('Login, reeks en voorvertoning OK / Login, slides and preview OK')
