"""Speelse plakboeklay-out / Playful scrapbook layout: tilted prints, tape and handwritten dates."""
import math
import random
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

FONT=Path(__file__).resolve().parent/'caveat.ttf'
MONTHS='jan feb mrt apr mei jun jul aug sep okt nov dec'.split()
PAPER=(253,251,246)
INK=(62,58,54)
TAPES=[(232,176,120),(150,184,170),(222,150,140),(236,206,130),(158,178,206)]
# Alle maten zijn relatief aan de schermhoogte. / All sizes are relative to the canvas height.
WIDE=16/9
EDGE=.014
CHIN=.062
MARGIN=.014

def caption(date):
    if not date:return ''
    year,month,day=map(int,date.split('-'))
    return f'{day} {MONTHS[month-1]} {year}'

def overlap(a,b):
    return (max(0,min(a[0]+a[2],b[0]+b[2])-max(a[0]-a[2],b[0]-b[2]))*
            max(0,min(a[1]+a[3],b[1]+b[3])-max(a[1]-a[3],b[1]-b[3])))

def bounds(area,shape,angle):
    """Center-to-edge distances of a rotated print, border included."""
    ratio,chin=shape
    w=math.sqrt(area*ratio)+2*EDGE
    h=math.sqrt(area/ratio)+2*EDGE+(CHIN if chin else 0)
    a=abs(math.radians(angle))
    return (w*math.cos(a)+h*math.sin(a))/2,(h*math.cos(a)+w*math.sin(a))/2

def arrange(shapes,rng):
    """Place prints of different sizes. Only their edges may overlap."""
    n=len(shapes)
    angles=[]
    for i in range(n):
        tilt=rng.uniform(1.2,5.5 if n>1 else 3)
        angles.append(tilt if (i%2==0)==(rng.random()<.85) else -tilt)
    weights=[1.0]*n
    if n>2:
        # Eén blikvanger, de rest wisselt in grootte. / One hero, the others vary in size.
        weights=[rng.uniform(.7,1.15) for _ in shapes]
        weights[rng.randrange(n)]=rng.uniform(1.8,2.3)
    fill={1:.62,2:.68,3:.78,4:.8,5:.8,6:.8}[n]*WIDE
    goal=[fill*w/sum(weights) for w in weights]
    def cost(items):
        boxes=[(x,y,*bounds(area,shapes[i],angles[i])) for i,(x,y,area) in enumerate(items)]
        total=0
        for i,(x,y,w,h) in enumerate(boxes):
            out=max(0,w+MARGIN-x)+max(0,x+w+MARGIN-WIDE)+max(0,h+MARGIN-y)+max(0,y+h+MARGIN-1)
            total+=40*out+300*out*out+1.3*math.log(items[i][2]/goal[i])**2
            for j in range(i):
                other=boxes[j]
                shared=overlap(boxes[i],other)
                small=4*min(w*h,other[2]*other[3])
                total+=.8*shared/small+40*max(0,shared/small-.06)
                # Houd de datums leesbaar. / Keep handwritten dates readable.
                for k,cover in ((i,other),(j,boxes[i])):
                    if shapes[k][1]:
                        a=math.radians(angles[k])
                        drop=math.sqrt(items[k][2]/shapes[k][0])/2+EDGE/2
                        note=(items[k][0]+drop*math.sin(a),items[k][1]+drop*math.cos(a),.13,CHIN/2)
                        total+=90*overlap(note,cover)
        # Verdeel de foto's over het hele scherm. / Balance the composition.
        mass=sum(b[2]*b[3] for b in boxes)
        cx=sum(b[0]*b[2]*b[3] for b in boxes)/mass
        cy=sum(b[1]*b[2]*b[3] for b in boxes)/mass
        total+=3*((cx-WIDE/2)**2+(cy-.5)**2)
        if n>1:
            for spot in ((.3,.25),(WIDE-.3,.25),(.3,.75),(WIDE-.3,.75)):
                gap=min(max(abs(spot[0]-b[0])-b[2],abs(spot[1]-b[1])-b[3],0) for b in boxes)
                total+=4*gap
        return total
    best=None
    for _ in range(5):
        items=[(rng.uniform(.3,WIDE-.3),rng.uniform(.3,.7),a*.6) for a in goal]
        value=cost(items)
        steps=900
        for step in range(steps):
            heat=(1-step/steps)
            i=rng.randrange(n)
            trial=items.copy()
            if n>1 and rng.random()<.06:
                j=rng.randrange(n)
                trial[i],trial[j]=(*items[j][:2],items[i][2]),(*items[i][:2],items[j][2])
            else:
                x,y,area=items[i]
                reach=.02+.3*heat
                trial[i]=(x+rng.gauss(0,reach),y+rng.gauss(0,reach),area*math.exp(rng.gauss(0,.05+.2*heat)))
            new=cost(trial)
            if new<value or rng.random()<math.exp((value-new)/(.001+.25*heat*heat)):
                items,value=trial,new
        if best is None or value<best[0]:best=value,items
    return [(x,y,area,angle) for (x,y,area),angle in zip(best[1],angles)]

def shade(color,amount):
    return tuple(max(0,min(255,round(c+amount))) for c in color)

def backdrop(size,color,rng):
    """Paper in the chosen colour with a few soft shapes."""
    w,h=size
    small=Image.new('RGB',(w//4,h//4),color)
    draw=ImageDraw.Draw(small)
    base=small.getpixel((0,0))
    step=10 if sum(base)<240 else -9
    for _ in range(3):
        r=rng.uniform(.28,.5)*h/4
        x,y=rng.choice([0,w/4])+rng.uniform(-.1,.1)*w/4,rng.uniform(0,h/4)
        draw.ellipse((x-r,y-r,x+r,y+r),fill=shade(base,step))
    canvas=small.filter(ImageFilter.GaussianBlur(h/900)).resize(size,Image.Resampling.BICUBIC)
    draw=ImageDraw.Draw(canvas)
    for _ in range(170):
        x,y,r=rng.random()*w,rng.random()*h,rng.uniform(.0008,.0022)*h
        draw.ellipse((x-r,y-r,x+r,y+r),fill=shade(base,2.4*step))
    return canvas

def tape(width,height,rng):
    """Half-transparent washi tape with torn ends."""
    color=rng.choice(TAPES)
    strip=Image.new('RGBA',(width,height),color+(205,))
    draw=ImageDraw.Draw(strip)
    if rng.random()<.6:
        for x in range(-height,width,max(4,height//2)):
            draw.line((x,height,x+height,0),fill=shade(color,26)+(215,),width=max(1,height//7))
    teeth=6
    for side in (0,1):
        for k in range(teeth):
            depth=rng.uniform(.05,.22)*height
            y0,y1=k*height/teeth,(k+1)*height/teeth
            x=0 if side==0 else width
            tip=depth if side==0 else width-depth
            draw.polygon([(x,y0),(tip,(y0+y1)/2),(x,y1)],fill=(0,0,0,0))
    return strip

def printed(photo,area,chin,height,rng):
    """One paper print, flat and with an alpha channel."""
    w,h=round(math.sqrt(area*photo['ratio'])*height),round(math.sqrt(area/photo['ratio'])*height)
    edge,foot=round(EDGE*height),round(CHIN*height) if chin else 0
    top=round(.02*height)
    with Image.open(photo['path']) as raw:
        raw.draft('RGB',(w,h))
        image=ImageOps.exif_transpose(raw).convert('RGB')
    image=ImageOps.fit(image,(w,h),method=Image.Resampling.LANCZOS)
    card=Image.new('RGBA',(w+2*edge,h+2*edge+foot+2*top),PAPER+(0,))
    draw=ImageDraw.Draw(card)
    draw.rectangle((0,top,card.width-1,card.height-top-1),fill=PAPER+(255,))
    card.paste(image,(edge,top+edge))
    if chin:
        size=round(.052*height)
        font=ImageFont.truetype(str(FONT),size)
        font.set_variation_by_axes([600])
        text=caption(photo['date'])
        wide=font.getlength(text)
        if wide>w:
            font=ImageFont.truetype(str(FONT),max(8,int(size*w/wide)))
            font.set_variation_by_axes([600])
        draw.text((card.width/2+rng.uniform(-.04,.04)*w,top+edge*1.4+h+foot/2),text,INK,font,anchor='mm')
    if not chin or rng.random()<.35:
        strip=tape(round(min(.17*height,.55*w)),round(.034*height),rng)
        strip=strip.rotate(rng.uniform(-7,7),Image.Resampling.BICUBIC,expand=True)
        spot=(round((card.width-strip.width)/2+rng.uniform(-.18,.18)*w),max(0,top-strip.height//2))
        card.alpha_composite(strip,spot)
    return card

def doodle(draw,kind,x,y,r,color,width):
    """Small pen drawings for empty corners."""
    def star(points,inner):
        return [(x+math.cos(math.pi*k/points-math.pi/2)*r*(1 if k%2==0 else inner),
                 y+math.sin(math.pi*k/points-math.pi/2)*r*(1 if k%2==0 else inner)) for k in range(2*points+1)]
    if kind=='star':draw.line(star(5,.45),fill=color,width=width,joint='curve')
    elif kind=='spark':draw.line(star(4,.22),fill=color,width=width,joint='curve')
    elif kind=='heart':
        path=[(x+r*math.sin(t)**3,y-r*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/16)
              for t in (2*math.pi*k/60 for k in range(61))]
        draw.line(path,fill=color,width=width,joint='curve')
    elif kind=='swirl':
        path=[(x+r*k/70*math.cos(k*.22),y+r*k/70*math.sin(k*.22)) for k in range(71)]
        draw.line(path,fill=color,width=width,joint='curve')

def paint(photos,color,dates=True,width=3840,seed=None):
    rng=random.Random(seed)
    height=width*9//16
    dated=[bool(dates and p['date']) for p in photos]
    chins=[d and rng.random()<.7 for d in dated]
    if any(dated) and not any(chins):chins[dated.index(True)]=True
    places=arrange([(p['ratio'],c) for p,c in zip(photos,chins)],rng)
    canvas=backdrop((width,height),color,rng)
    base=canvas.getpixel((width//2,height//2))
    taken=Image.new('L',(width//8,height//8))
    # Grote foto's onderop, kleine erbovenop. / Large prints first, small ones on top.
    for i in sorted(range(len(photos)),key=lambda k:-places[k][2]):
        x,y,area,angle=places[i]
        card=printed(photos[i],area,chins[i],height,rng).rotate(angle,Image.Resampling.BICUBIC,expand=True)
        left,top=round(x*height-card.width/2),round(y*height-card.height/2)
        pad=round(.03*height)
        alpha=card.getchannel('A')
        soft=Image.new('L',((card.width+2*pad)//4,(card.height+2*pad)//4))
        soft.paste(alpha.resize((max(1,card.width//4),max(1,card.height//4))),(pad//4,pad//4))
        soft=soft.filter(ImageFilter.GaussianBlur(height/360)).point(lambda v:v*.36)
        soft=soft.resize((card.width+2*pad,card.height+2*pad),Image.Resampling.BICUBIC)
        canvas.paste((38,30,24),(left-pad+round(.003*height),top-pad+round(.008*height)),soft)
        canvas.paste(card,(left,top),alpha)
        mark=alpha.resize((max(1,card.width//8),max(1,card.height//8)))
        layer=Image.new('L',taken.size);layer.paste(mark,(left//8,top//8))
        taken=ImageChops.lighter(taken,layer)
    draw=ImageDraw.Draw(canvas)
    ink=shade(base,70 if sum(base)<240 else -62)
    placed=0
    for _ in range(160):
        if placed==5:break
        r=rng.uniform(.016,.03)*height
        x,y=rng.uniform(1.6*r,width-1.6*r),rng.uniform(1.6*r,height-1.6*r)
        box=[round(v/8) for v in (x-1.5*r,y-1.5*r,x+1.5*r,y+1.5*r)]
        if taken.crop(box).getbbox():continue
        doodle(draw,rng.choice(['star','spark','heart','swirl']),x,y,r,ink,max(1,round(height/430)))
        ImageDraw.Draw(taken).rectangle([box[0]-20,box[1]-20,box[2]+20,box[3]+20],fill=255)
        placed+=1
    return canvas
