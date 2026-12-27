"""Bouw een zelfstandige testpagina / Build a standalone test page."""
import base64, json, os, re, tempfile
from pathlib import Path
from subprocess import run
from sys import executable

os.chdir(Path(__file__).resolve().parent)
with tempfile.TemporaryDirectory() as work:
    os.environ['ROOT'] = work
    import gallery as g
    run([executable, 'demo.py'], env={**os.environ,'DEMO_DIR':str(g.SRC)}, check=True)
    photos, albums, bad = g.scan('')
    assert not bad and len(photos)==24
    fixtures = [dict(album=p['path'].parent.name, month=int(p['date'][5:7]),
                     url='data:image/jpeg;base64,'+base64.b64encode(p['path'].read_bytes()).decode())
                for p in photos]
    layouts = {n:[boxes for _,boxes in g.layouts(n)] for n in range(1,7)}
page = Path('index.html').read_text()
# De losse demo heeft geen inlog of installatie. / The standalone demo has no sign-in or installation.
for part in (r'<link rel="manifest".*?\n', r"el\('logout'\).*?\n(?=if\(isSecureContext)", r'if\(isSecureContext.*?\n'):
    page, found = re.subn(part, '', page, flags=re.S)
    assert found==1
page = page.replace('<title>',"""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; connect-src 'none'; form-action 'none'; base-uri 'none'"><title>TEST · """)
page = page.replace('</header>', '''</header>
<div id="demoBar"><strong>TEST · OFFLINE</strong><div>
<button id="play">Diashow</button> <button id="export">4K JPEG</button>
<button id="reset">Herstellen</button></div></div>
<style>
#demoBar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;padding:10px 5%;gap:8px;background:#e6ede7}
#demoBar strong{font-size:12px;letter-spacing:1.6px}
#demoBar button{font-size:14px;padding:10px}
#files{width:100%;margin-bottom:10px}#source,#hours{display:none}
</style>''')
page = re.sub('<footer.*?</footer>', '''<footer><button id="openDisk" hidden></button>Lokale test met voorbeeldbeelden. Je foto’s blijven in deze pagina. Geen verbinding met NAS, gedeelde albums of tv.</footer>''',page)
page = re.sub('<label for="source">.*?</select>', '''<select id="source" hidden><option value="nas">Test</option></select>
<label for="files">Eigen foto’s testen</label>
<input id="files" type="file" multiple accept="image/jpeg,image/png,image/webp">
<small>Maximaal 24 foto’s. Herstellen wist je testselectie.</small>''',page)
# De demo tekent in de browser en kent alleen het raster. / The browser demo only draws the grid.
page = re.sub(r"const layoutChoices=\[.*?(?= \['Strak')",'const layoutChoices=[\n',page,flags=re.S)
page = re.sub(r",\n \['Afwisselend'.*?\n\]",'\n]',page,flags=re.S)
assert "['Strak','Raster'" in page and "'Blikvanger','Blikvanger'" not in page and "'Afwisselend','Afwisselend'" not in page
page = page.replace('Album op de NAS','Testalbum').replace('NAS album','Test album')
page = re.sub('<label class="row number" for="hours">.*?</label>', '<input type="hidden" id="hours" value="24">', page)
page, found = re.subn('<div id="gradualRow">.*?</div>', '<div id="gradualRow" hidden><input type="checkbox" id="gradual"></div>', page, flags=re.S)
assert found==1
page = page.replace('const english={','''const english={
 "Diashow":"Slideshow","Herstellen":"Reset","Eigen foto’s testen":"Try your own photos",
 "Maximaal 24 foto’s. Herstellen wist je testselectie.":"Up to 24 photos. Reset clears your selection.",
 "Lokale test met voorbeeldbeelden. Je foto’s blijven in deze pagina. Geen verbinding met NAS, gedeelde albums of tv.":"Offline samples. Your images stay on this page. No NAS, shared album or TV connection.",''')
page = page.replace("img.src='/'+s.file+'?v='+stamp","img.src=s.file")
page = page.replace("fetch('/","offlineRequest('/").replace('update();setInterval(update,4000)',
    'const samples='+json.dumps(fixtures)+';\nconst layouts='+json.dumps(layouts)+';\nconst defaults='+json.dumps({**g.DEFAULT,'layout':'Strak'})+';\nconst colors='+json.dumps(g.COLORS)+';\n'+Path('offline.js').read_text())
assert 'offlineRequest' in page and 'setInterval(update' not in page
dest=Path('.test/FrameTV-Test.html')
dest.parent.mkdir(exist_ok=True)
dest.write_text(page)
print(dest.resolve())
