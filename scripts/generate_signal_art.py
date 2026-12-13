"""Optional developer artwork build (NumPy + Pillow); runtime uses bundled JPEGs."""
import numpy as np
from PIL import Image,ImageFilter
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'assets'; p.mkdir(exist_ok=True)
w,h=780,1440
Y,X=np.mgrid[0:h,0:w].astype(np.float32);x=X/w;y=Y/h
rng=np.random.default_rng(26)
# original optical signal: displaced elliptical wavefronts; dark mid-field keeps copy readable.
def wave(cx,cy,angle,sx,sy,phase,palette):
 a=np.deg2rad(angle);u=(x-cx)*np.cos(a)+(y-cy)*np.sin(a);v=-(x-cx)*np.sin(a)+(y-cy)*np.cos(a)
 r=np.sqrt((u/sx)**2+(v/sy)**2)+.052*np.sin(10*u+7*v)+.035*np.cos(17*v-5*u)
 t=(r*1.6+phase)%1
 stops=np.array([0,.13,.28,.40,.55,.72,.86,1]); cols=np.array(palette,dtype=float)
 col=np.stack([np.interp(t,stops,cols[:,j]) for j in range(3)],axis=-1)
 mask=np.exp(-((r-.72)/.51)**4)*np.clip((1.55-r)*1.6,0,1)
 return col*mask[...,None],mask
pal=[[22,18,44],[83,62,189],[119,150,255],[151,244,238],[61,160,103],[207,180,69],[229,87,104],[22,18,44]]
pal2=[[15,23,37],[59,85,180],[60,172,226],[178,245,219],[70,171,103],[211,164,88],[222,91,123],[15,23,37]]
base=np.zeros((h,w,3),float)+[18,19,23]
for pars,palette in [((.18,-.045,-19,.83,.26,.23),pal),((.94,1.06,-29,.92,.28,.64),pal2)]:
 c,m=wave(*pars,palette);base=base*(1-m[...,None]*.87)+c*.94
# lens softness and film grain; no copied assets.
im=Image.fromarray(np.uint8(np.clip(base,0,255))).filter(ImageFilter.GaussianBlur(5.5));arr=np.asarray(im).astype(float);grain=rng.normal(0,3.8,(h,w,1)); arr=np.clip(arr+grain,0,255);Image.fromarray(arr.astype('uint8')).save(p/'signal-field.jpg',quality=84,optimize=True)
# square full field for cover/export artwork
W=760;Y,X=np.mgrid[0:W,0:W].astype(np.float32);x=X/W;y=Y/W
base=np.zeros((W,W,3),float)+[13,14,20]
for pars,palette in [((.42,.40,-27,.82,.39,.18),pal),((.80,.92,26,.76,.32,.72),pal2)]:
 c,m=wave(*pars,palette);base=base*(1-m[...,None]*.72)+c*.85
im=Image.fromarray(np.uint8(np.clip(base,0,255))).filter(ImageFilter.GaussianBlur(4));arr=np.asarray(im).astype(float)+rng.normal(0,4,(W,W,1));Image.fromarray(np.uint8(np.clip(arr,0,255))).save(p/'signal-cover.jpg',quality=86,optimize=True)

# Alternate field geometry.
rng=np.random.default_rng(26);rng.normal(0,3.8,(h,w,1))
Y,X=np.mgrid[0:h,0:w].astype(np.float32);x=X/w;y=Y/h
base=np.zeros((h,w,3),float)+[18,19,23]
for pars,palette in [((.51,-.14,3,.78,.36,.25),pal2),((.18,1.14,9,1.0,.37,.31),pal)]:
 c,m=wave(*pars,palette);base=base*(1-m[...,None]*.88)+c*.94
im=Image.fromarray(np.uint8(np.clip(base,0,255))).filter(ImageFilter.GaussianBlur(5.5));arr=np.asarray(im).astype(float)+rng.normal(0,3.8,(h,w,1));Image.fromarray(np.uint8(np.clip(arr,0,255))).save(p/'signal-alt.jpg',quality=84,optimize=True)
