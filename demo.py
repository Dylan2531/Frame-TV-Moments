"""Abstracte testbeelden / Abstract test images."""
import os
from pathlib import Path
from PIL import Image, ImageDraw

for i in range(24):
    path = Path(os.getenv('DEMO_DIR','/demo')) / ('Studio' if i < 12 else 'Horizon') / f'2025-{i%12+1:02}-15.jpg'
    if path.exists():
        continue
    path.parent.mkdir(exist_ok=True)
    w, h = [(900,1200), (1600,900), (1100,1100)][i%3]
    sky, sun, land = [('e6c6a9','c95835','523c38'), ('a1bcc2','ffddaa','284653'),
                      ('e4dfc9','d7984f','435b4c'), ('c7b1b8','fff1cd','523f5b')][i%4]
    image = Image.new('RGB',(w,h),'#'+sky)
    draw = ImageDraw.Draw(image)
    x, y, r = w*(.22+.11*(i%6)), h*.35, min(w,h)*.15
    draw.ellipse((x-r,y-r,x+r,y+r),fill='#'+sun)
    draw.polygon([(0,h*.66),(w*.32,h*(.45+.03*(i%7))),(w,h*.8),(0,h)],fill='#'+land)
    draw.polygon([(0,h*.9),(w,h*(.48+.04*(i%8))),(w,h),(0,h)],fill='#'+sun)
    image.save(path, quality=94)
