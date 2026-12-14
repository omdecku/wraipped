"""Original low-resolution desktop wallpaper. Optional Pillow utility."""
from math import sin, exp
from pathlib import Path
from random import Random
from PIL import Image

rng = Random(197)
w, h = 768, 432
art = Image.new("RGB", (w, h))
layers = []
for scale in (88, 42, 18, 8, 4, 2):
    grid = Image.new("L", (w // scale, h // scale))
    grid.putdata([rng.randrange(256) for _ in range(grid.width * grid.height)])
    layers.append(grid.resize(art.size, Image.Resampling.BICUBIC))

def mix(a, b, t):
    t = min(1, max(0, t))
    return [x+(y-x)*t for x,y in zip(a,b)]

for x in range(w):
    back = 245 + 28*sin(x/100)
    front = 293 + 43*sin(x/138+3)
    for y in range(h):
        n = sum((layer.getpixel((x,y))-128)*.61**i for i,layer in enumerate(layers))
        c = mix((14,56,186), (150,218,255), y/260)
        cloud = n + 96*exp(-((y-124)/48)**2) + 60*exp(-((y-200)/19)**2)
        c = mix(c, mix((156,187,230),(255,253,241),(cloud-103)/63), (cloud-91)/25)
        if y >= back:
            c = mix((157,199,67),(28,93,35),(y-back)/80+.15*sin(x/47)+n/850)
        if y >= front:
            c = mix((173,213,40),(10,56,24),(y-front)/155+.14*sin(x/62)+n/650)
        grain = rng.gauss(0, 10 if y>=back else 4)
        art.putpixel((x,y),tuple(round(v+grain) for v in c))
art.save(Path(__file__).resolve().parents[2]/'assets'/'images'/'meadow.jpg',quality=91)
