"""Controleer de draaiende testapp / Check the running test app."""
import base64, json, os, time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

url = 'http://127.0.0.1:8080/'
try:
    urlopen(url, timeout=5)
    raise RuntimeError('Geen login vereist / Login not required')
except HTTPError as error:
    if error.code != 401:
        raise

def get(path):
    token = base64.b64encode(('frame:'+os.environ['FRAME_PASSWORD']).encode()).decode()
    with urlopen(Request(url+path, headers={'Authorization':'Basic '+token}), timeout=5) as response:
        return response.read()

assert b'Frame TV Moments' in get('')
for _ in range(90):
    state = json.loads(get('state'))
    if not state['busy'] and state['slides']:
        break
    time.sleep(1)
else:
    raise RuntimeError('Geen collages / No slides')
assert get(state['slides'][0]['file']).startswith(b'\xff\xd8')
print('Login, reeks en voorvertoning OK / Login, slides and preview OK')
