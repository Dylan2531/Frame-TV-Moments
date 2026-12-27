"""Build the standalone NAS archive from an explicit list of project files."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parent
name='Frame-TV-Moments-NAS'
files=['local_net.py','art_protocol.py','run_local.py','test_network.py','.dockerignore','.env.example','compose.yaml','Dockerfile','gallery.py','designs.py',
       'frame_tv.py','icloud.py','gphotos.py','server.py','storage.py','index.html','test_gallery.py',
       'sessions.py','login.html','app.webmanifest','sw.js','icon-192.png','icon-512.png','compose.https.yaml','tailscale/config/serve.json']
with ZipFile(root/(name+'.zip'),'w',ZIP_DEFLATED) as archive:
    for file in files:
        archive.write(root/file,name+'/'+file)
    for folder in ('photos','data','output','tailscale/state'):
        archive.writestr(name+'/'+folder+'/',b'')
    guide=(root/'INSTALL.md').read_text().replace('uitgepakte develop-map','uitgepakte NAS-map').replace('the develop ZIP','the NAS ZIP')
    guide=guide.replace(' · [README](README.md)','').replace(' Zie [testplan](TESTING.md).','').replace('See [testing](TESTING.md#english).','')
    archive.writestr(name+'/INSTALL.md',guide)
