#!/usr/bin/env node
/* SIGNAL · depth plates. Original geometry, no model files, canvas or GPU.
 * Optional authoring step: node scripts/tools/build_emblem_forms.cjs <output> [--collectibles | key ...]
 * Requires sharp only to encode the 2D prints. The offline skill ships one
 * rendered WebP per role/ink, and embeds just the chosen one per edition.
 */
'use strict';
const fs=require('node:fs'),path=require('node:path'),sharp=require('sharp');
const {PI,cos,sin,sqrt,hypot,min,max,abs,pow}=Math, rad=PI/180, tau=2*PI;
const add=([x,y,z=0],[a,b,c=0])=>[x+a,y+b,z+c];
const sub=([x,y,z=0],[a,b,c=0])=>[x-a,y-b,z-c];
const mul=([x,y,z=0],s)=>[x*s,y*s,z*s];
const unit=p=>mul(p,1/(hypot(...p)||1));
const dot=([x,y,z=0],[a,b,c=0])=>x*a+y*b+z*c;
const cross=([x,y,z],[a,b,c])=>[y*c-z*b,z*a-x*c,x*b-y*a];
const mix=(a,b,t)=>add(a,mul(sub(b,a),t));
const pt=(r,t,z=0)=>[r*cos(t),r*sin(t),z];
const list=(n,f)=>Array.from({length:n},(_,i)=>f(i));
const clamp=x=>max(0,min(1,x));
const spin=(x,y,z)=>{ // local X, Y, Z in degrees
  const a=cos(x*rad),b=sin(x*rad),c=cos(y*rad),d=sin(y*rad),e=cos(z*rad),f=sin(z*rad);
  return ([u,v,w=0])=>{
    const i=u*c+(v*b+w*a)*d,j=v*a-w*b;
    return [i*e-j*f,i*f+j*e,(v*b+w*a)*c-u*d];
  };
};
function frame(parent,offset=[0,0,0],angles=[0,0,0]){
  const R=spin(...angles);
  return Object.assign((p,n)=>[...parent.pos(add(R(p),offset)),...parent.dir(R(n))],{
    pos:p=>parent.pos(add(R(p),offset)), dir:n=>parent.dir(R(n))
  });
}
const world=(...a)=>frame({pos:p=>p,dir:p=>p},[0,0,0],a);
let mesh=[];
function quad(a,b,c,d,ink){mesh.push([a,b,c,ink],[a,c,d,ink])}
function seam(A,B,ink,closed=true){
  for(let i=0,n=A.length;i<n-(closed?0:1);i++){
    const j=(i+1)%n;quad(A[i],A[j],B[j],B[i],ink);
  }
}
function rounded(points,rounding){
  let P=points;
  if(P.reduce((s,[x,y],i)=>{const [u,v]=P[(i+1)%P.length];return s+x*v-y*u},0)<0)P=[...P].reverse();
  let safe=Infinity;
  const vertices=P.flatMap((p,i)=>{
    const l=P[(i+P.length-1)%P.length],r=P[(i+1)%P.length];
    const d=min(rounding,.44*hypot(...sub(l,p)),.44*hypot(...sub(r,p)));
    const a=add(p,mul(unit(sub(l,p)),d)),b=add(p,mul(unit(sub(r,p)),d));
    const la=unit(sub(l,p)),lb=unit(sub(r,p)),m=unit(add(la,lb));
    const center=add(p,mul(m,d/dot(la,m))),radius=hypot(...sub(a,center));
    safe=min(safe,radius*.85);
    return list(13,j=>add(center,mul(unit(sub(mix(a,b,j/12),center)),radius)));
  });
  return {vertices,safe};
}
function cap(loop,verts,ink){
  // Ear clipping for the star, pointer, zig-zag and gear. No convex hull fill.
  const side=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  const pool=loop.map((_,i)=>i);
  while(pool.length>2){
    let advanced=false;
    for(let i=0;i<pool.length;i++){
      const n=pool.length,a=pool[(i+n-1)%n],b=pool[i],c=pool[(i+1)%n];
      const p=loop[a],q=loop[b],r=loop[c];
      if(side(p,q,r)<=1e-6)continue;
      if(pool.some(j=>j!==a&&j!==b&&j!==c&&side(p,q,loop[j])>=-1e-7&&
        side(q,r,loop[j])>=-1e-7&&side(r,p,loop[j])>=-1e-7))continue;
      mesh.push([verts[a],verts[b],verts[c],ink]);pool.splice(i,1);advanced=true;break;
    }
    if(!advanced)throw Error('Non-simple face; reduce bevel or increase corner radii');
  }
}
function solid(F,outline,depth,r,b,ink=0){
  const {vertices:ring,safe}=rounded(outline,r);
  b=min(b,safe);
  const N=ring.map((p,i)=>{
    const count=ring.length,prev=ring[(i+count-1)%count],next=ring[(i+1)%count];
    const [dx,dy]=unit(add(unit(sub(p,prev)),unit(sub(next,p))));
    return [dy,-dx,0];
  });
  const inset=ring.map((p,i)=>sub(p,mul(N[i],b)));
  let prev;
  for(const sign of [-1,1]){
    for(let k=0;k<=9;k++){
      const t=(sign===1?k:9-k)*PI/18;
      const edge=ring.map((p,i)=>{
        const v=sub(p,mul(N[i],b*(1-cos(t))));
        return F([v[0],v[1],sign*(depth*.5-b*(1-sin(t)))],
          [N[i][0]*cos(t),N[i][1]*cos(t),sign*sin(t)]);
      });
      if(prev)seam(prev,edge,ink);
      prev=edge;
      if((sign===1&&k===9)||(sign===-1&&k===0))cap(inset,edge,ink);
    }
  }
}
const box=(F,x,y,d,r,b,k=0)=>solid(F,[[-x/2,-y/2],[x/2,-y/2],[x/2,y/2],[-x/2,y/2]],d,r,b,k);
function ball(F,p,r,k=0,ratios=[1,1,1]){
  let prev;
  for(let i=0;i<=36;i++){
    const a=PI*(i/36-.5);
    const edge=list(64,j=>{
      const [x,y,z]=pt(cos(a),tau*j/64,sin(a)),[u,v,w]=ratios;
      return F(add(p,mul([x*u,y*v,z*w],r)),unit([x/u,y/v,z/w]));
    });
    if(prev)seam(prev,edge,k);prev=edge;
  }
}
function tube(F,curve,r,k=0,steps=80,axis=[0,0,1],caps=true){
  const radius=t=>typeof r==='number'?r:r(t);
  let prev;
  for(let i=0;i<=steps;i++){
    const t=i/steps,L=max(0,t-.0001),R=min(1,t+.0001);
    const p=curve(t),tan=sub(curve(R),curve(L)),T=unit(tan);
    const U=unit(cross(T,axis)),V=cross(T,U);
    const slope=(radius(R)-radius(L))/(hypot(...tan)||1);
    const row=list(40,j=>{
      const a=tau*j/40,v=add(mul(U,cos(a)),mul(V,sin(a)));
      return F(add(p,mul(v,radius(t))),unit(sub(v,mul(T,slope))));
    });
    if(prev)seam(prev,row,k);prev=row;
  }
  if(caps)for(const t of [0,1])if(radius(t)>.01)ball(F,curve(t),radius(t),k);
}
function rod(F,a,b,r,k=0){
  const axis=abs(unit(sub(a,b))[2])>.94?[0,1,0]:[0,0,1];
  tube(F,t=>mix(a,b,t),r,k,1,axis);
}
function arc(F,p,R,a,b,r,k=0){
  tube(F,t=>add(p,pt(R,(a+(b-a)*t)*rad)),r,k,96,[0,0,1],abs(a-b)!==360);
}
function glint(F,x,y,z,r,ink=2){
  // A soft-sided four-point extrusion: the little signal engraved in every tier.
  const mark=list(8,j=>pt(r*(j%2?.33:1),j*PI/4));
  solid(frame(F,[x,y,z]),mark,r*.42,r*.27,r*.045,ink);
}
function plinth(F,s,k=0){
  box(F,s,s,s,s*.25,s*.11,k);
}
const models={
  conductor(){
    // One gesture, three handoffs. Three independent beams leave the tip of
    // a layered, hollow-edged pointer; not literal text or a user's monogram.
    const F=world(-19,-24,31);
    const nib=[[0,155],[126,-68],[43,-41],[43,-162],[-43,-162],[-43,-41],[-126,-68]];
    const slab=(z,d,scale,k)=>solid(frame(F,[0,0,z]),nib.map(p=>mul(p,scale)),d,
      24*scale,min(5*scale,d*.42),k);
    slab(-32,33,1.025,1);slab(-9,13,1.01,2);slab(12,34,1,0);
    slab(28,9,.88,3);slab(35,12,.815,1);
    const H=frame(F,[0,0,44]);
    glint(H,0,6,0,37,2);
    for(const y of [-96,-111])rod(H,[-18,y,0],[18,y,0],3.7,2);
    for(const [a,R,k] of [[25,70,2],[90,78,0],[155,70,2]]){
      const o=[0,132,14];
      rod(F,add(o,pt(46,a*rad)),add(o,pt(46+R,a*rad)),11,k);
    }
  },
  marathon(){
    const F=world(-13,-22,-19);
    const c=t=>pt(125,rad*(42+t*284),20*sin(t*tau));
    tube(F,c,t=>64*pow(max(0,sin(PI*t)),.87),0,188);
    for(const [i,y] of [5,23].entries())arc(F,[0,0,y],199+i*14,94+i*13,256-i*14,3.8,2);
    glint(frame(F,[0,0,0],[17,14,0]),60,2,35,92,2);
    ball(F,[115,81,12],15,1);ball(F,[80,-106,20],9,2);
  },
  foundry(){
    // A central dispatch kernel and four independent workers, connected in 3D.
    const F=world(26,-29,7);
    for(const [x,y,z] of [[-111,-114,-8],[111,-114,39],[-111,114,41],[111,114,-8]]){
      const p=[x,y,z];rod(F,[0,0,0],p,15,2);
      const H=frame(F,p,[0,0,0]);plinth(H,89,y>0?1:0);
      ball(H,[0,0,45],18,3,[1,1,.24]);ball(H,[0,0,49],12,2,[1,1,.55]);
    }
    ball(F,[0,0,1],69,0);
    arc(frame(F,[0,0,0],[25,-7,0]),[0,0,0],79,0,360,6,2);
  },
  switchboard(){
    const F=world(57,-3,-5);
    for(let i=-1;i<=1;i++){
      const H=frame(F,[0,0,i*99],[0,0,-38+i*8]);
      box(H,248,248,43,44,16,i===0?2:0);
      box(frame(H,[0,0,21]),222,222,10,35,4,3);
      box(frame(H,[0,0,27]),205,205,10,30,4,1);
      if(i===1)for(let y of [-44,0,44])rod(H,[-54,y,32],[54,y,32],12,2);
    }
  },
  workbench(){
    const F=world(28,-29,-10);
    box(frame(F,[0,0,-46]),286,260,55,49,19,1);
    box(frame(F,[0,0,-16]),280,254,15,46,6,2);
    box(frame(F,[0,0,23]),264,238,70,44,27,0);
    box(frame(F,[0,0,58]),222,196,16,36,7,3);
    const H=frame(F,[0,0,71]);
    solid(H,[[-82,35],[-64,56],[8,0],[-64,-56],[-82,-35],[-37,0]],21,9,3,2);
    rod(H,[24,-40,1],[73,-40,1],12,2);
    for(const x of [-55,-27,1,29,57])rod(F,[x,-119,11],[x,-119,34],3.4,1);
  },
  metronome(){
    const F=world(16,-25,-14);
    for(let i=-3;i<=3;i++){
      const x=58*i,r=24,z=25*cos(i*1.6),h=[29,74,129,61,103,54,18][i+3];
      rod(F,[x,-h,z],[x,h,z],r,i%2?1:0);
      arc(frame(F,[x,h*.52,z],[90,0,0]),[0,0,0],r,0,360,3,2);
      if(i%2!==0)ball(F,[x,-h-48,z],9,2);
    }
  },
  translator(){
    const F=world(-4,8,-33);
    const strand=(t,j)=>[88*cos(t*PI*2.52+.22+j*PI),343*(t-.5),88*sin(t*PI*2.52+.22+j*PI)];
    for(let j=0;j<2;j++)tube(F,t=>strand(t,j),27,j,178,[0,1,0]);
    for(let i=0;i<=10;i++)rod(F,strand(.02+i*.096,0),strand(.02+i*.096,1),8.4,2);
  },
  relay(){
    const F=world(-20,-20,13);
    const chevron=[[-76,129],[4,129],[118,0],[4,-129],[-76,-129],[31,0]];
    for(let j=0;j<=1;j++){
      const p=[-79+133*j,0,j?15:-8];
      const H=frame(F,p);
      solid(H,chevron,68,22,10,j?0:1);
      const V=frame(H,[0,0,35]);
      solid(V,[[-42,113],[-9,113],[90,0],[-9,-113],[-42,-113],[56,0]],9,9,3,2);
    }
    for(const [y,x] of [[38,-151],[0,-203],[-38,-168]])rod(F,[x,y,-11],[-109,y,-11],9,2);
  },
  automator(){
    const F=world(-25,22,12);
    const teeth=list(9,i=>[[.03,138],[.13,176],[.48,176],[.58,138]].map(([delta,r])=>pt(r,tau*(i+delta)/9))).flat();
    solid(F,teeth,76,15,7,0);
    arc(F,[0,0,40],116,0,360,12,2);
    ball(F,[0,0,39],108,3,[1,1,.29]);
    for(let i=0;i<12;i++)ball(F,pt(86,i*PI/6,61),i%3===0?7:4,2);
    for(const [a,n] of [[104,66],[2,50]])rod(F,[0,0,77],pt(n,a*rad,77),8,2);
    ball(F,[0,0,80],15,1);
  },
  archivist(){
    // A fan of thick bookmarks: alternating tabs, brass pivot, folded paper.
    const F=world(7,-20,-7);
    for(let i=-2;i<=2;i++){
      const H=frame(F,[0,-123,29*i],[0,0,i*24]);
      const K=frame(H,[0,121,0]);
      box(K,101,303,26,21,10,i%2===0?0:1);
      for(const y of [63,84,105])rod(K,[-27,y,12],[27,y,12],4.7,2);
      if(i===2){glint(K,0,7,14,36,2);ball(K,[0,-121,17],22,3,[1,1,.52]);ball(K,[0,-121,26],13,2,[1,1,.52])}
    }
  },
  voltage(){
    const F=world(-15,-21,-9);
    const bolt=[[9,171],[137,171],[37,47],[145,47],[-80,-191],[-18,-35],[-123,-35]];
    solid(frame(F,[0,0,-19]),bolt,57,20,5,1);
    solid(frame(F,[0,0,10]),bolt,12,20,4,2);
    solid(frame(F,[0,0,29]),bolt,29,20,5,0);
    for(const [x,y,n] of [[-48,152,92],[-94,122,72],[117,-76,78],[124,-133,45]])
      rod(F,[x,y,4],[x-.58*n,y-.82*n,4],7,2);
  },
  spark(){
    // An inflated four-rayed beacon: varying cross-sections, not an extrusion.
    const F=world(-17,-14,-13);
    let prev;
    for(let j=0;j<=70;j++){
      const b=PI*(j/70-.5);
      const row=list(180,i=>{
        const a=tau*i/180;
        const p=(u,v)=>{
          const c=cos(4*u)*.5+.5,reach=88+109*pow(c,3);
          return pt(reach*cos(v),u,82*sin(v)*(1-.66*pow(c,2)));
        };
        const N=unit(cross(sub(p(a+.0001,b),p(a-.0001,b)),sub(p(a,b+.0001),p(a,b-.0001))));
        return F(p(a,b),N);
      });
      if(prev)seam(prev,row,0);prev=row;
    }
    glint(frame(F,[0,0,0],[0,32,14]),107,117,-2,50,2);
    ball(F,[-85,-108,18],19,1);
  }
};

const pins=require('./collectible_forms.cjs')({world,frame,solid,box,ball,tube,rod,arc,glint,pt,list});

// Orthographic projection and deferred shading. Share one visibility buffer
// between all four inks: rarity cannot change vertices, view or silhouette.
const size=1440,out=960;
function raster(){
  let l=Infinity,r=-Infinity,b=Infinity,t=-Infinity;
  for(const [a,d,c] of mesh)for(const [x,y] of [a,d,c]){
    l=min(x,l);r=max(x,r);b=min(y,b);t=max(y,t);
  }
  const scale=size*.944/max(r-l,t-b),cx=(r+l)/2,cy=(b+t)/2;
  const n=size*size,Z=new Float32Array(n).fill(-1e5),NX=new Float32Array(n),
    NY=new Float32Array(n),NZ=new Float32Array(n),K=new Uint8Array(n);
  function projected(p){return [(p[0]-cx)*scale+size/2,(cy-p[1])*scale+size/2]}
  for(const [a,d,c,k] of mesh){
    const [x0,y0]=projected(a),[x1,y1]=projected(d),[x2,y2]=projected(c);
    const det=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2);
    if(abs(det)<1e-8)continue;
    const minX=Math.ceil(min(x0,x1,x2)),maxX=Math.floor(max(x0,x1,x2));
    const minY=Math.ceil(min(y0,y1,y2)),maxY=Math.floor(max(y0,y1,y2));
    for(let y=minY;y<=maxY;y++)for(let x=minX;x<=maxX;x++){
      const u=((y1-y2)*(x-x2)+(x2-x1)*(y-y2))/det;
      const v=((y2-y0)*(x-x2)+(x0-x2)*(y-y2))/det,w=1-u-v;
      if(u<-.00001||v<-.00001||w<-.00001)continue;
      const z=scale*(a[2]*u+d[2]*v+c[2]*w),i=y*size+x;
      if(Z[i]>z)continue;
      Z[i]=z;K[i]=k;
      const nx=a[3]*u+d[3]*v+c[3]*w,ny=a[4]*u+d[4]*v+c[4]*w,nz=a[5]*u+d[5]*v+c[5]*w;
      const f=1/(hypot(nx,ny,nz)||1);
      NX[i]=nx*f;NY[i]=ny*f;NZ[i]=nz*f;
    }
  }
  return {Z,NX,NY,NZ,K};
}
// Each ramp is a midnight, reflected floor, chromatic shoulder, lit metal,
// hot edge and the shared white of the SIGNAL paper. Ink 2 is the warm inlay.
const films={
  original:['09172f','1e427c','407dce','90daff','e9fffd','fffef4','3460c0','a1caff','a6f2ff'],
  rare:['051f33','0e4b66','028d9e','42f4d0','c9ffed','fffef2','147d8d','7ae9ff','fcff9c'],
  epic:['21093d','511472','b337ab','ff83bc','ffddce','fffef0','6240cc','cbb0ff','fff599'],
  legendary:['340b20','7a1535','df422a','ff9940','ffe078','fffddd','be311f','ffbd69','fffaa9']
};
const rgb=hex=>[0,2,4].map(i=>parseInt(hex.slice(i,i+2),16));
function lightmap({Z,NX,NY,NZ,K}){
  const n=size*size,T=new Float32Array(n),shine=new Float32Array(n),ambient=new Float32Array(n);
  const ao=[10,28,63,118].flatMap(d=>list(9,i=>{
    const a=tau*i/9+d*.17;return [Math.round(d*cos(a)),Math.round(d*sin(a)),d];
  }));
  function stripe(x,w){
    const f=x/w;return 1/(1+f*f*f*f);
  }
  for(let i=0;i<n;i++){
    const z=Z[i];if(z< -1e4)continue;
    const x=i%size,y=Math.floor(i/size),u=x/size-.5,v=.5-y/size,k=K[i];
    const nx=NX[i],ny=NY[i],nz=NZ[i];
    let occlusion=0;
    for(const [a,b,d] of ao){
      if(x+a<0||x+a>=size||y+b<0||y+b>=size)continue;
      const dz=Z[i+a+b*size]-z;
      if(dz< -2*d)continue;
      const q=nx*a-ny*b+nz*dz;
      if(q>2)occlusion+=clamp(q/(d+abs(dz))-.045)/(1+.0017*abs(dz));
    }
    const depth=clamp(1-occlusion*.054);
    // Hand-built studio reflection: large soft boxes, bent double strip,
    // a low amber bounce and an ivory highlight along the grazing angle.
    const rx=2*nz*nx+u*.88,ry=2*nz*ny+v*.93,rz=2*nz*nz-1+z*.0005;
    const edge=pow(1-clamp(nz),3),diff=clamp(.5+.5*(-nx*.5+ny*.74+nz*.43));
    const sweep=ry-.36*rx-.12*sin(4*rx+.9*rz)-.18*rz;
    const silk=rx+.66*ry+.32*sin(ry*3.6+rz*.9);
    const key=stripe(silk+.68,.21)*clamp(.6+ry);
    const hot=stripe(sweep-.56,.1)*clamp(.6-rx*.8);
    const contour=stripe(sweep+.74,.043)+.7*stripe(sweep+.88,.014);
    const kick=stripe(silk-.93,.068)*clamp(.82+.16*rz);
    const film=.07*sin(8*sweep+1.6*rz)+.065*sin(6.7*silk)+.045*sin(10*rx+3*ry);
    const iris=.13*stripe(sweep+.48,.19)+.13*stripe(silk+.36,.28);
    let tone=.09+.51*diff+.12*ny+film+iris+.05*u+.09*v+.20*edge;
    if(k===3)tone=.62*tone-.025;
    if(k===2)tone=.13+.87*tone;
    // The enamel core glows through a curved lens. Give it its own source
    // of light rather than a halo outside the silhouette (same tier mask).
    if(k===4)tone=.13+.87*pow(clamp(nz+.1*ny-.06*nx),3.7);
    T[i]=clamp(tone);
    shine[i]=clamp(.72*key+.75*hot+.9*contour+.87*kick+.64*edge+
      .53*stripe(silk+.16,.025)*clamp(ry+.57));
    ambient[i]=k===4?1:.21+.79*depth;
  }
  return {Z,K,T,shine,ambient};
}
function develop({Z,K,T,shine,ambient},ink){
  const palette=films[ink].map(rgb),pixels=Buffer.alloc(size*size*4);
  const colors=[[0,1,2,3,4,5],[0,1,6,7,4,5],[0,1,3,8,4,5],[0,1,6,7,4,5],[1,2,6,3,8,5]];
  const lookup=colors.map(ramp=>list(1025,i=>{
    const t=i/1024*4.74,j=Math.floor(t);
    return mix(palette[ramp[j]],palette[ramp[j+1]],t-j);
  }));
  for(let i=0;i<Z.length;i++){
    if(Z[i]<-1e4)continue;
    const base=lookup[K[i]][Math.round(T[i]*1024)],g=shine[i],a=ambient[i];
    for(let j=0;j<3;j++){
      pixels[4*i+j]=min(255,Math.round((base[j]*(1-g)+palette[5][j]*g)*a));
    }
    pixels[4*i+3]=255;
  }
  return pixels;
}
async function bake(key,output){
  const idSet=Object.hasOwn(pins,key)?pins:models;
  if(!Object.hasOwn(idSet,key))throw Error('Unknown SIGNAL model');
  mesh=[];idSet[key]();
  const scene=lightmap(raster());
  for(const ink of Object.keys(films)){
    const film=sharp(develop(scene,ink),{raw:{width:size,height:size,channels:4}}).resize(out,out);
    const encode=q=>film.clone().webp({quality:q,alphaQuality:100,effort:5,smartSubsample:true}).toBuffer();
    let bytes=await encode(87);
    if(idSet===pins){
      for(const q of [83,79,75,71]){if(bytes.length<125000)break;bytes=await encode(q)}
      if(bytes.length>=125000)throw Error(key+' exceeds the 125 kB plate limit');
    }
    fs.writeFileSync(path.join(output,key+'-'+ink+'.webp'),bytes);
    console.log(key,ink,bytes.length);
  }
}
async function main(){
  const [target,...keys]=process.argv.slice(2);
  if(!target)throw Error('Usage: build_emblem_forms.cjs <output> [--collectibles | key ...]');
  const dir=path.resolve(target);fs.mkdirSync(dir,{recursive:true});
  const request=keys.length===1&&keys[0]==='--collectibles'?Object.keys(pins):keys;
  for(const key of request.length?request:Object.keys(models))await bake(key,dir);
}
main().catch(e=>{console.error(e);process.exitCode=1});

