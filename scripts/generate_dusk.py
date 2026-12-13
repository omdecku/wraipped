"""Build the original dusk landscape for the offline player. Optional Pillow utility."""
from PIL import Image, ImageDraw
from pathlib import Path
import math
import random

rng = random.Random(26)
W, H = 640, 360
im = Image.new("RGB", (W, H))
d = ImageDraw.Draw(im)
stops = [(0,"100e2d"),(82,"292160"),(150,"6744af"),(196,"db68a3"),(228,"ff9876"),(252,"ffd29c"),(253,"ec84a4"),(282,"633f9f"),(340,"171438"),(360,"100f22")]

def blend(a,b,t):
    return tuple(round(x+(y-x)*t) for x,y in zip(bytes.fromhex(a),bytes.fromhex(b)))

for (a,c),(b,e) in zip(stops,stops[1:]):
    for y in range(a,b):
        for x in range(W):
            t=(y-a+rng.uniform(-1,1))/(b-a)
            d.point((x,y),blend(c,e,min(1,max(0,t))))
for _ in range(500):
    x,y=rng.randrange(W),rng.randrange(175)
    d.point((x,y),rng.choice(['#a999fa','#ded6ff','#7167b9']))
    if rng.random()<.05:
        d.line((x-1,y,x+1,y),'#e1cfff')
        d.line((x,y-2,x,y+2),'#ffdcca')
        d.point((x,y),'white')
for x,y,l in [(327,78,27),(568,47,45),(160,130,38)]:
    for t in range(l):
        d.point((x+t,y-t//2),blend('ffe3df','382882',t/l))
    d.line((x-1,y,x+1,y),'white')
for j in range(42):
    x=rng.randint(0,W)
    y=rng.randint(102,219)
    length=rng.randint(16,123)
    r=rng.randint(3,14)
    base=im.getpixel((x%W,y))
    tone=tuple(int(c*.83) for c in base)
    edge=tuple(min(255,c+v) for c,v in zip(base,(47,22,10)))
    for n in range(length):
        h=int(r*math.sin(math.pi*n/length)**2*(.64+.24*math.sin(n/6)+.14*math.cos(n/3)))+rng.randrange(2)
        d.line((x+n,y-h,x+n,y),tone)
        if h>2:d.point((x+n,y-h),edge)
    d.line((x-length//4,y+2,x+length//2,y+2),edge)
for y in range(183,252):
    dx=int(math.sqrt(max(0,39**2-(y-222)**2)))
    if y<222 or y%5:
        d.line((531-dx,y,531+dx,y),blend('fffbd5','ffb278',(y-183)/69))
for y in range(253,350):
    for j in range(44):
        x=rng.randrange(W)
        dx=rng.randint(1,17)
        if abs(x-528)<rng.random()*65 and y<309:
            c=blend('ffde9a','a34891',(y-253)/56)
        else:
            c=tuple(min(255,int(c*rng.uniform(.85,1.14))) for c in im.getpixel((x,y)))
        d.line((x,y,x+dx,y),c)

def pine(x,y,h,color):
    d.line((x,y-h,x,y),color)
    for k in range(2,h):
        w=int((k*.21)*(1-.4*((h-k)%max(2,h//6))/(h//6+1))*rng.uniform(.5,1.2))
        d.line((x-w,y-h+k,x+w,y-h+k),color)

for layer,(color,shade,base) in enumerate([('#97509a','#b75d9e',214),('#623c91','#744795',232),('#382865','#463279',246),('#201b4a','#30245e',262),('#12112e','#211943',288),('#0c0b21','#171332',317)]):
    h=0
    for x in range(W):
        h=h*.93+rng.uniform(-1.45,1.45)
        u=abs(x-506)
        y=int(base+min(1,u/96)*(13*math.sin(x/29+layer*7)+7*math.sin(x/11+layer)+h-15)-max(0,100-u)*-.16)
        if layer<3:
            if y>=252:continue
            end=252
        else:
            y=int(base+5*math.sin(x/33+layer)+h-max(0,u-57)*.41)
            y+=int(max(0,94+(layer-3)*20-u)*1.95)
            end=359
        d.line((x,y,x,end),color)
        if layer<2:d.line((x,y,x,y+int((end-y)*.34)),shade)
        if layer>=2 and rng.random()<.28:pine(x,y+3,rng.randint(4,8+layer*3),color)
for x in [611,623,638,321,304,285,186,61]:
    pine(x,330,rng.randint(104,195),'#0a0a20')
# Lakeshore and dock
for x in range(W):
    offset=abs(x-509)
    if 380<x<640:
        y=int(335-max(0,offset-20)*.87+math.sin(x*.13)*4+math.sin(x*.32)*2)
        d.line((x,y,x,359),'#0c0b21')
        if rng.random()<.25:pine(x,y+3,rng.randint(3,14),'#0c0b21')
for j in range(13):
    y=300+j*3
    x=463-j*4
    d.line((x,y,x+44+j*2,y),'#58336a',2)
    d.line((x,y,x+44+j*2,y),'#97608b')
for x,y in [(463,300),(507,300),(440,318),(495,318)]:
    d.rectangle((x,y-8,x+3,y+8),'#160e2a')
    d.line((x,y-8,x+3,y-8),'#ed9386')
# A tiny cabin with one computer still lit.
d.polygon([(374,279),(405,258),(435,280),(435,313),(374,313)],'#180f2b')
d.polygon([(358,281),(382,253),(416,253),(443,281),(433,281),(413,260),(394,281)],'#100d24')
d.line((384,253,416,253,443,281),'#f18b81',2)
d.rectangle((390,244,396,253),'#120c28')
d.rectangle((412,279,428,293),'#ef776a')
d.rectangle((413,280,427,291),'#ffd592')
d.line((420,278,420,293),'#703855')
d.line((412,285,428,285),'#703855')
d.rectangle((383,285,393,290),'#ffb579')
for x in (359,372,448,455,592,606,635):
    pine(x,326,rng.randint(39,81),'#0c0b21')
im.save(Path(__file__).resolve().parents[1]/'assets/dusk.png')


# Night shift. A second skyline for the terminal, profile and highlights.
for y in range(H):
    for x in range(W):
        t=min(1,max(0,(y+rng.uniform(-1,1))/244))
        d.point((x,y),blend('0a0a22','5952b8',t**1.65) if y<244 else '#5952b8')
for _ in range(750):
    x,y=rng.randrange(W),rng.randrange(225)
    d.point((x,y),rng.choice(['#ac9cff','#ded6ff','#7167b9']))
    if rng.random()<.05:
        d.line((x-1,y,x+1,y),'#e1cfff')
        d.line((x,y-2,x,y+2),'#ffdcca')
        d.point((x,y),'white')
for x in range(509,612):
    for y in range(17,121):
        r=math.hypot(x-560,y-68)
        if r<51:
            d.point((x,y),blend('7c86d9','232052',min(1,r/51)**.6))
        if r<23 and math.hypot(x-569,y-60)>20:
            d.point((x,y),'#fff2cd')
for _ in range(24):
    x=rng.randrange(W);y=rng.randrange(123,218)
    d.line((x,y,x+rng.randrange(16,87),y),'#8374cb')
for layer,(top,wall,side) in enumerate([(195,'#423989','#3d337e'),(215,'#29205e','#201952'),(246,'#181339','#120e31'),(317,'#0d0b22','#0d0b22')]):
    x=-15
    while x<W:
        size=rng.randint(12+4*layer,24+layer*9)
        y=min(342,top+rng.randint(-36,39)+int(32*math.cos(x/37)))
        if layer==1 and x>538 and x<574:y-=68
        d.rectangle((x,y,x+size,360),wall)
        d.rectangle((x+size*.7,y,x+size,360),side)
        d.line((x,y,x+size*.7,y),'#695eb4')
        if rng.random()<.6:
            d.rectangle((x+3,y-5,x+size//2,y),wall)
            d.line((x+5,y-14,x+5,y-4),wall)
            d.point((x+5,y-14),'#ff819a')
        for wy in range(y+4,338,5+layer):
            if rng.random()<.27:continue
            for wx in range(x+2,x+size-2,4+layer):
                if rng.random()<.45:continue
                light=rng.choice(['#9891ff','#ffd499','#fd8b9b','#9291ff']) if rng.random()<.25 else '#4c457f'
                d.rectangle((wx,wy,wx+1+layer//2,wy+1),light)
        x+=size+rng.randint(0,3)
for sx in (357,594,638):
    d.rectangle((sx,202,sx+3,360),'#0c0a22')
    d.rectangle((sx-10,206,sx+12,208),'#0c0a22')
for start,end in [(357,594),(594,638)]:
    for line in (0,6,17):
        for x in range(start,end):
            f=(x-start)/(end-start)
            y=208+line+int((end-start)*.65*f*(1-f))
            d.point((x,y),'#100d2b')
im.save(Path(__file__).resolve().parents[1]/'assets/night.png')
