"""Lay-outs voor de collages / Collage designs. Every design accepts one to six photos."""
import io
import math
import random
from PIL import Image, ImageChops, ImageCms, ImageDraw, ImageFilter, ImageOps, ImageStat

PAPER=(253,251,246)
TAPES=[(232,176,120),(150,184,170),(222,150,140),(236,206,130),(158,178,206)]
# Alle maten zijn relatief aan de schermhoogte. / All sizes are relative to the canvas height.
WIDE=16/9
EDGE=.014
MARGIN=.014

def overlap(a,b):
    return (max(0,min(a[0]+a[2],b[0]+b[2])-max(a[0]-a[2],b[0]-b[2]))*
            max(0,min(a[1]+a[3],b[1]+b[3])-max(a[1]-a[3],b[1]-b[3])))

def bounds(area,ratio,angle):
    """Center-to-edge distances of a rotated print, border included."""
    w,h=math.sqrt(area*ratio)+2*EDGE,math.sqrt(area/ratio)+2*EDGE
    a=abs(math.radians(angle))
    return (w*math.cos(a)+h*math.sin(a))/2,(h*math.cos(a)+w*math.sin(a))/2

def arrange(ratios,rng,tilted=True,share=.06,boost=1):
    """Place prints of different sizes. Only their edges may overlap."""
    n=len(ratios)
    angles=[]
    for i in range(n):
        tilt=rng.uniform(1.2,5.5 if n>1 else 3)
        angles.append(tilt if (i%2==0)==(rng.random()<.85) else -tilt)
    if not tilted:angles=[0]*n
    weights=[1.0]*n
    if n>2:
        # Eén blikvanger, de rest wisselt in grootte. / One hero, the others vary in size.
        weights=[rng.uniform(.7,1.15) for _ in ratios]
        weights[rng.randrange(n)]=rng.uniform(1.8,2.3)
    fill={1:.62,2:.68,3:.78,4:.8,5:.8,6:.8}[n]*WIDE*boost
    goal=[fill*w/sum(weights) for w in weights]
    def cost(items):
        boxes=[(x,y,*bounds(area,ratios[i],angles[i])) for i,(x,y,area) in enumerate(items)]
        total=0
        for i,(x,y,w,h) in enumerate(boxes):
            out=max(0,w+MARGIN-x)+max(0,x+w+MARGIN-WIDE)+max(0,h+MARGIN-y)+max(0,y+h+MARGIN-1)
            total+=40*out+300*out*out+1.3*math.log(items[i][2]/goal[i])**2
            for j in range(i):
                other=boxes[j]
                shared=overlap(boxes[i],other)
                small=4*min(w*h,other[2]*other[3])
                total+=.8*shared/small+40*max(0,shared/small-share)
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

SRGB=ImageCms.createProfile('sRGB')

def upright(raw):
    """The photo turned the right way, in sRGB. iPhones store wider colours, which look pale without conversion."""
    image=ImageOps.exif_transpose(raw)
    profile=raw.info.get('icc_profile')
    if profile:
        try:image=ImageCms.profileToProfile(image,ImageCms.ImageCmsProfile(io.BytesIO(profile)),SRGB,outputMode='RGB')
        # Een kapot profiel houdt de foto niet tegen. / A broken profile does not stop the photo.
        except (ImageCms.PyCMSError,OSError,ValueError):pass
    image=image.convert('RGB')
    image.info.pop('icc_profile',None)
    return image

def load(photo,w,h):
    """Fill a box. shape is the real ratio when the photo borrows a place of another ratio. The crop favours the upper part, where faces usually are."""
    with Image.open(photo['path']) as raw:
        raw.draft('RGB',(w,h))
        image=upright(raw)
    if abs(math.log(w/h/photo.get('shape',photo['ratio'])))<.62:
        return ImageOps.fit(image,(w,h),method=Image.Resampling.LANCZOS,centering=(.5,.4))
    # Te veel uitsnede: vul de randen met een vage kopie. / Too much cropping: show it all over a blurred copy.
    small=ImageOps.fit(image,(max(1,w//16),max(1,h//16))).filter(ImageFilter.GaussianBlur(max(w,h)/420))
    filled=small.resize((w,h),Image.Resampling.BICUBIC).point(lambda v:round(v*.82))
    whole=ImageOps.contain(image,(w,h),method=Image.Resampling.LANCZOS)
    filled.paste(whole,((w-whole.width)//2,(h-whole.height)//2))
    return filled

def smooth(size,shape):
    """Antialiased mask. shape draws with coordinates at twice the size."""
    mask=Image.new('L',(2*size[0],2*size[1]))
    shape(ImageDraw.Draw(mask),2*size[0]-1,2*size[1]-1)
    return mask.reduce(2)

def rounded(size,radius):
    return smooth(size,lambda d,w,h:d.rounded_rectangle((0,0,w,h),2*radius,fill=255))

def drop_shadow(canvas,alpha,left,top,strength=.36,spread=1):
    height=canvas.height
    pad=round(.03*height*spread)
    soft=Image.new('L',((alpha.width+2*pad)//4,(alpha.height+2*pad)//4))
    soft.paste(alpha.resize((max(1,alpha.width//4),max(1,alpha.height//4))),(pad//4,pad//4))
    soft=soft.filter(ImageFilter.GaussianBlur(height*spread/360)).point(lambda v:v*strength)
    soft=soft.resize((alpha.width+2*pad,alpha.height+2*pad),Image.Resampling.BICUBIC)
    canvas.paste((38,30,24),(left-pad+round(.003*height),top-pad+round(.008*height*spread)),soft)

def printed(photo,area,height,rng):
    """One paper print, flat and with an alpha channel."""
    w,h=round(math.sqrt(area*photo['ratio'])*height),round(math.sqrt(area/photo['ratio'])*height)
    edge,top=round(EDGE*height),round(.02*height)
    card=Image.new('RGBA',(w+2*edge,h+2*edge+2*top),PAPER+(0,))
    ImageDraw.Draw(card).rectangle((0,top,card.width-1,card.height-top-1),fill=PAPER+(255,))
    card.paste(load(photo,w,h),(edge,top+edge))
    if rng.random()<.6:
        strip=tape(round(min(.17*height,.55*w)),round(.034*height),rng)
        strip=strip.rotate(rng.uniform(-7,7),Image.Resampling.BICUBIC,expand=True)
        card.alpha_composite(strip,(round((card.width-strip.width)/2+rng.uniform(-.18,.18)*w),max(0,top-strip.height//2)))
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

def scrapbook(photos,color,width,gap,rng):
    height=width*9//16
    places=arrange([p['ratio'] for p in photos],rng)
    canvas=backdrop((width,height),color,rng)
    base=canvas.getpixel((width//2,height//2))
    taken=Image.new('L',(width//8,height//8))
    # Grote foto's onderop, kleine erbovenop. / Large prints first, small ones on top.
    for i in sorted(range(len(photos)),key=lambda k:-places[k][2]):
        x,y,area,angle=places[i]
        card=printed(photos[i],area,height,rng).rotate(angle,Image.Resampling.BICUBIC,expand=True)
        left,top=round(x*height-card.width/2),round(y*height-card.height/2)
        alpha=card.getchannel('A')
        drop_shadow(canvas,alpha,left,top)
        canvas.paste(card,(left,top),alpha)
        layer=Image.new('L',taken.size)
        layer.paste(alpha.resize((max(1,card.width//8),max(1,card.height//8))),(left//8,top//8))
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

def average(photo):
    with Image.open(photo['path']) as raw:
        raw.draft('RGB',(64,64))
        return tuple(round(v) for v in ImageStat.Stat(raw.convert('RGB').resize((16,16))).mean)

def floating(photos,color,width,gap,rng):
    """Rounded cards that float over a soft glow in the colours of the photos."""
    height=width*9//16
    small=Image.new('RGB',(width//16,height//16),color)
    glow=ImageDraw.Draw(small)
    base=small.getpixel((0,0))
    places=arrange([p['ratio'] for p in photos],rng,tilted=False,share=0)
    for photo,(x,y,area,_) in zip(photos,places):
        tint=tuple(round(.55*a+.45*b) for a,b in zip(base,average(photo)))
        r=math.sqrt(area)*.75*small.height
        x,y=x*small.height,y*small.height
        glow.ellipse((x-r,y-r,x+r,y+r),fill=tint)
    canvas=small.filter(ImageFilter.GaussianBlur(small.height/7)).resize((width,height),Image.Resampling.BICUBIC)
    for photo,(x,y,area,_) in zip(photos,places):
        w,h=round(math.sqrt(area*photo['ratio'])*height),round(math.sqrt(area/photo['ratio'])*height)
        mask=rounded((w,h),round(.03*height))
        left,top=round(x*height-w/2),round(y*height-h/2)
        drop_shadow(canvas,mask,left,top,.42,1.7)
        canvas.paste(load(photo,w,h),(left,top),mask)
    return canvas

def mosaic(photos,color,width,gap,rng):
    """Edge-to-edge puzzle. Box sizes follow the photos, so little is cropped."""
    height=width*9//16
    def grow(items):
        if len(items)==1:return items[0]['ratio'],items[0]
        cut=rng.randrange(1,len(items))
        a,b=grow(items[:cut]),grow(items[cut:])
        beside=rng.random()<.5
        ratio=a[0]+b[0] if beside else 1/(1/a[0]+1/b[0])
        return ratio,(beside,a,b)
    def place(node,x,y,w,h):
        ratio,content=node
        if isinstance(content,dict):return [(content,x,y,w,h)]
        beside,a,b=content
        if beside:
            part=w*a[0]/ratio
            return place(a,x,y,part,h)+place(b,x+part,y,w-part,h)
        part=h*ratio/a[0]
        return place(a,x,y,w,part)+place(b,x,y+part,w,h-part)
    best=None
    for _ in range(500):
        order=photos.copy();rng.shuffle(order)
        tree=grow(order)
        boxes=place(tree,0,0,WIDE,1)
        areas=[w*h/WIDE*len(photos) for *_,w,h in boxes]
        cost=2.5*abs(math.log(tree[0]/WIDE))+.8*max(0,.45-min(areas))+rng.random()*.12
        if best is None or cost<best[0]:best=cost,boxes
    canvas=Image.new('RGB',(width,height),color)
    for photo,x,y,w,h in best[1]:
        top=round(y*(height-gap))+gap
        right,bottom=round((x+w)*(width-gap)/WIDE),round((y+h)*(height-gap))
        left=round(x*(width-gap)/WIDE)+gap
        size=(right-left,bottom-top)
        canvas.paste(load(photo,*size),(left,top),rounded(size,round(min(gap*.6,.03*height))))
    return canvas

def outline(kind,flip):
    """Circle, arch, pill or leaf, stretched to the box."""
    def draw(d,w,h):
        r=min(w,h)/2
        if kind=='circle':d.ellipse((0,0,w,h),fill=255)
        elif kind=='pill':d.rounded_rectangle((0,0,w,h),r,fill=255)
        elif kind=='arch':d.rounded_rectangle((0,0,w,h),r,fill=255,corners=(True,True,False,False))
        else:
            corners=(True,False,True,False) if flip else (False,True,False,True)
            d.rounded_rectangle((0,0,w,h),r*.9,fill=255,corners=corners)
    return draw

ACCENTS=[(214,106,76),(233,176,72),(76,128,116),(94,124,170),(196,128,146),(146,160,104)]
def shapes(photos,color,width,gap,rng):
    """Photos cut into arches, circles and leaves, each with a coloured echo."""
    height=width*9//16
    canvas=Image.new('RGB',(width,height),color)
    kinds=[];ratios=[]
    for photo in photos:
        ratio=photo['ratio']
        options=[('arch',.8),('leaf',.8)] if ratio<.9 else [('circle',1),('leaf',1.1),('arch',.95)] if ratio<1.3 else [('leaf',1.4),('pill',1.6),('circle',1.02),('leaf',1.3)]
        fresh=[o for o in options if o[0] not in kinds[-2:]] or options
        kind,ratio=rng.choice(fresh)
        kinds.append(kind);ratios.append(ratio)
    accents=ACCENTS.copy();rng.shuffle(accents)
    places=arrange(ratios,rng,tilted=False,share=0,boost=1.3)
    parts=[]
    for i,(x,y,area,_) in enumerate(places):
        size=round(math.sqrt(area*ratios[i])*height),round(math.sqrt(area/ratios[i])*height)
        mask=smooth(size,outline(kinds[i],i%2))
        left,top=round(x*height-size[0]/2),round(y*height-size[1]/2)
        shift=round(.02*height)
        canvas.paste(accents[i],(left+rng.choice([-shift,shift]),top+rng.choice([-shift,shift])),mask)
        parts.append((photos[i],size,left,top,mask))
    for photo,size,left,top,mask in parts:canvas.paste(load(photo,*size),(left,top),mask)
    return canvas

def diagonal(photos,color,width,gap,rng):
    """Bold slanted panels up to the edge of the screen."""
    height=width*9//16
    n=len(photos)
    order=sorted(photos,key=lambda p:p['ratio'])
    if n<=2 or (n==3 and order[1]['ratio']<1):rows=[order]
    elif n==3:rows=[order[:1],order[1:]]
    else:
        # Verdeel staand en liggend. / Spread portrait and landscape over both rows.
        rows=[order[::2],order[1::2]]
        rng.shuffle(rows)
    for row in rows:rng.shuffle(row)
    canvas=Image.new('RGB',(width,height),color)
    def panel(photo,points):
        xs,ys=[p[0] for p in points],[p[1] for p in points]
        left,top=max(0,math.floor(min(xs))),max(0,math.floor(min(ys)))
        size=min(width,math.ceil(max(xs)))-left,min(height,math.ceil(max(ys)))-top
        mask=smooth(size,lambda d,w,h:d.polygon([(2*(x-left),2*(y-top)) for x,y in points],fill=255))
        canvas.paste(load(photo,*size),(left,top),mask)
    half=gap/2
    lean=rng.choice([-1,1])*.11*height
    if len(rows)==2 and n==3:
        # Eén groot vlak naast twee gestapelde. / One tall panel beside two stacked ones.
        cut=.46*width if order[0]['ratio']>1 else .38*width
        slope=.05*height*rng.choice([-1,1])
        edge=lambda y:cut+lean*(1-2*y/height)
        middle=lambda x:height/2+slope*(2*(x-cut)/(width-cut)-1)
        panel(rows[0][0],[(0,0),(edge(0)-half,0),(edge(height)-half,height),(0,height)])
        a,b=edge(height/2)+half,width
        panel(rows[1][0],[(edge(0)+half,0),(b,0),(b,middle(b)-half),(a,middle(a)-half)])
        panel(rows[1][1],[(a,middle(a)+half),(b,middle(b)+half),(b,height),(edge(height)+half,height)])
        return canvas
    top=0
    for index,row in enumerate(rows):
        tall=(height-gap*(len(rows)-1))/len(rows)
        tilt=lean*(1 if index%2==0 else -1)*(1 if len(rows)>1 else 1.5)
        shares=[max(.75,min(1.7,p['ratio']))**.8 for p in row]
        x=0
        for k,photo in enumerate(row):
            end=x+shares[k]/sum(shares)*width
            first,last=k==0 and n>1,k==len(row)-1 and n>1
            inset=.12*width if n==1 else 0
            l,r=x+inset+half,end-inset-half
            panel(photo,[(0 if first else l+tilt,top),(width if last else r+tilt,top),
                         (width if last else r-tilt,top+tall),(0 if first else l-tilt,top+tall)])
            x=end
        top+=tall+gap
    return canvas

def spotlight(photos,color,width,gap,rng):
    """One photo fills the screen, the others sit on it as small cards."""
    height=width*9//16
    hero=min(photos,key=lambda p:abs(math.log(p['ratio']/WIDE))+rng.random()*.12)
    rest=[p for p in photos if p is not hero]
    canvas=load(hero,width,height)
    if not rest:return canvas
    tone=Image.linear_gradient('L').resize((width,height)).point(lambda v:max(0,v-120)*.9)
    canvas.paste((20,18,16),(0,0),tone)
    space,edge=round(.022*height),max(1,round(.006*height))
    ratios=[max(.72,min(1.5,p['ratio'])) for p in rest]
    tall=min((.4 if len(rest)<3 else .32)*height,(.92*width-space*(len(rest)-1))/sum(ratios))
    total=sum(ratios)*tall+space*(len(rest)-1)
    margin=.045*height
    left={'left':margin,'right':width-margin-total,'middle':(width-total)/2}[rng.choice(['left','right'] if len(rest)<4 else ['left','right','middle'])]
    for photo,ratio in zip(rest,ratios):
        size=round(ratio*tall),round(tall)
        top=round(height-margin-tall)
        frame=(size[0]+2*edge,size[1]+2*edge)
        mask=rounded(frame,round(.02*height)+edge)
        x=round(left)
        drop_shadow(canvas,mask,x-edge,top-edge,.5,1.3)
        canvas.paste(PAPER,(x-edge,top-edge),mask)
        canvas.paste(load(photo,*size),(x,top),rounded(size,round(.02*height)))
        left+=ratio*tall+space
    return canvas

DESIGNS={'Speels':scrapbook,'Zwevend':floating,'Mozaiek':mosaic,'Vormen':shapes,'Diagonaal':diagonal,'Blikvanger':spotlight}

def paint(name,photos,color,gap=36,width=3840,seed=None):
    return DESIGNS[name](list(photos),color,width,round(gap*width/3840),random.Random(seed))
