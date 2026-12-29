"""Build the standalone NAS archive from an explicit list of project files."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parent
name='Frame-TV-Moments-NAS'
files=['LICENSE','local_net.py','art_protocol.py','run_local.py','test_network.py','.dockerignore','.env.example','compose.yaml','Dockerfile','gallery.py','designs.py',
       'frame_tv.py','icloud.py','gphotos.py','server.py','storage.py','index.html','test_gallery.py',
       'sessions.py','login.html','app.webmanifest','sw.js','icon-192.png','icon-512.png','compose.image.yaml','compose.https.yaml','tailscale/config/serve.json',
       'docs/gebruik.md','docs/usage.md',*(f'docs/images/{page}-{lang}.jpg' for page in ('albums','collage') for lang in ('nl','en'))]
with ZipFile(root/(name+'.zip'),'w',ZIP_DEFLATED) as archive:
    for file in files:
        archive.write(root/file,name+'/'+file)
    for folder in ('photos','data','output','tailscale/state'):
        archive.writestr(name+'/'+folder+'/',b'')
    # De README en het testplan zitten niet in dit pakket. / This archive leaves out the README and test plan.
    for file in ('INSTALL.md','INSTALL.en.md'):
        guide=(root/file).read_text(encoding='utf-8')
        archive.writestr(name+'/'+file,guide.replace(' · [README](README.md)','').replace(' · [README](README.en.md)',''))
