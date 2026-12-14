/* SIGNAL: twelve kinetic portraits. Opal is the only live material.
   Historical ink recipes are retained for offline reproduction of archived plates.
   The same painter supplies the deterministic print master and the active slide.
   No personal input, randomness or media dependencies. The clock is in seconds. */
const paintCrest=(()=>{
const tau=Math.PI*2,{sin,cos,hypot}=Math;
const clamp=t=>Math.max(0,Math.min(1,t));
const ease=t=>1-Math.pow(1-clamp(t),4);
const add=(a,b,k)=>[a[0]+k*b[0],a[1]+k*b[1],a[2]+k*b[2]];
const cross=([x,y,z],[u,v,w])=>[y*w-z*v,z*u-x*w,x*v-y*u];
const unit=p=>{const n=hypot(...p)||1;return p.map(k=>k/n)};
const swatches={
  original:['#ade4ff','#fffbed','#b4d1f6','#8c9ffd','#e9faff','#5279b9','#172c73'],
  rare:['#52fcd7','#fcff9c','#b5ffe1','#56c4cb','#dcfff4','#0a99a8','#084557'],
  epic:['#ff9bcc','#fffaaf','#d8baff','#d88cff','#ffd8cf','#b64698','#60348c'],
  legendary:['#ff8144','#fff9b8','#ffcf61','#ff944e','#ffdbb6','#d04733','#702438']
};
// A0 uses the exact gallery centers/radii rounded to 0.1 and the original stroke timing.
function ring(c,time,[hot,light,accent]){
  const tenth=n=>Math.round(n*10)/10;
  c.lineCap='butt';c.lineWidth=3;
  for(let j=0;j<48;j++){
    const t=j*Math.PI/24,x=tenth(260+100*cos(t)),y=tenth(230+83*sin(t)),rx=tenth(91+8*cos(3*t));
    const u=ease((time%5-j*.01)/.62);
    c.save();c.translate(x,y);c.rotate(j*Math.PI/16);
    c.globalAlpha=.9*u;c.setLineDash([1+669*u,670-669*u]);
    const g=c.createLinearGradient(-rx,-43,.9*rx,43);
    g.addColorStop(0,hot);g.addColorStop(.37,light);g.addColorStop(.68,accent);g.addColorStop(1,hot);
    c.strokeStyle=g;c.beginPath();c.ellipse(0,0,rx,43,0,0,tau);c.stroke();c.restore();
  }
}
return function paint(canvas,shape,finish,time){
  const c=canvas.getContext('2d'),U=canvas.width/432;
  // 432 units of the original 520 x 452 dial fill the square Studio model slot.
  c.setTransform(U,0,0,U,-44*U,-10*U);
  c.clearRect(0,0,520,452);
  const opal=finish==='opal';
  const ink=swatches[opal?'epic':finish];
  if(shape==='ring'){ring(c,time,ink);return}
  const [hot,light,accent,violet,peach,shade,dark]=ink;
  const classic=opal||finish==='epic';
  const clock={nautilus:9.7,swarm:7.8,ligature:8.5,shuttle:6.8,iris:8,folio:9,gyro:10.8,shift:9.2,cube:12.4,ridge:7.6,bloom:10.4};
  const p=tau*time/clock[shape],a=Math.max(0,time);
  c.lineCap=c.lineJoin='round';

  const pi=Math.PI,sq=x=>x*x,lerp=(a,b,q)=>a+(b-a)*q,polar=(r,a,z)=>[r*cos(a),r*sin(a),z];
  const pulse=(s,w)=>Math.exp(-sq(s/w)),plate=[],stars=[];
  let xx,yx,zx,xy,yy,zy,xz,yz,zz,k=1,ox=0,oy=0;
  let xmin=1e4,ymin=1e4,xmax=-1e4,ymax=-1e4;
  function lens(x,y,z,scale=1,dx=0,dy=0){
    const l=cos(x),m=sin(x),n=cos(y),o=sin(y),v=cos(z),w=sin(z);
    xx=v*n-w*m*o;xy=-w*l;xz=v*o+w*m*n;
    yx=w*n+v*m*o;yy=v*l;yz=w*o-v*m*n;
    zx=-l*o;zy=m;zz=l*n;
    k=scale;ox=dx;oy=dy;
  }
  function proj([x,y,z]){
    const depth=zx*x+zy*y+zz*z,scale=k*915/(930-.69*depth);
    const u=(xx*x+xy*y+xz*z)*scale+ox+260,v=(yx*x+yy*y+yz*z)*scale+oy+226;
    xmin=Math.min(xmin,u);xmax=Math.max(xmax,u);ymin=Math.min(ymin,v);ymax=Math.max(ymax,v);
    return [u,v,depth,scale];
  }
  // 0 opal · 1 sunlight · 2 rose · 3 violet. Ink, not the shape, is shared.
  function band(curve,n=56,width=2.3,opacity=.93,ink=0,stagger=0,parts=3){
    const amount=a>1.15?1:.14+.86*ease((a-stagger*.37)/.76);
    const to=n*amount,N=Math.ceil(to);
    let at=proj(curve(0)),segment=null,Z=0,span=Math.ceil(n/parts);
    for(let i=1;i<=N;i++){
      if(!segment){segment=new Path2D();segment.moveTo(at[0],at[1]);Z=at[2];}
      at=proj(curve(Math.min(to,i)/n));segment.lineTo(at[0],at[1]);Z+=at[2];
      if(!(i%span)||i===N){
        plate.push({d:Z/((i-1)%span+2),path:segment,width,opacity,ink});
        segment=null;
      }
    }
  }
  function edge(x,y,r){
    xmin=Math.min(xmin,x-r);xmax=Math.max(xmax,x+r);ymin=Math.min(ymin,y-r);ymax=Math.max(ymax,y+r);
  }
  const dot=(xyz,r,ink=0,glint=0)=>{
    const [x,y,d,s]=proj(xyz);
    edge(x,y,r*s);plate.push({x,y,d:d+r*.16,r:r*s,ink,glint});
  };
  const flash=(xyz,r,wave,color=0)=>{
    const [x,y,d,s]=proj(xyz);edge(x,y,r*s);stars.push([x,y,r*s*(.9+.14*cos(wave)),wave,color]);
  };
  // Frame perpendicular to a space curve, with explicit guide normal for a stable sweep.
  function section(fn,q,ref=[0,0,1]){
    const o=fn(q),t=unit(add(fn(q+.0005),fn(q-.0005),-1)),u=unit(cross(t,ref));
    return [o,u,cross(t,u)];
  }
  function hoop(base,u,v,r,h=r,angle=0){
    const b=r*cos(angle),d=r*sin(angle),e=-h*sin(angle),f=h*cos(angle);
    const [x,y,z]=base,[x1,y1,z1]=u,[x2,y2,z2]=v;
    const ax=x1*b+x2*d,ay=y1*b+y2*d,az=z1*b+z2*d,
          bx=x1*e+x2*f,by=y1*e+y2*f,bz=z1*e+z2*f;
    return q=>{const c=cos(q*tau),s=sin(q*tau);return [x+ax*c+bx*s,y+ay*c+by*s,z+az*c+bz*s]};
  }
  function pearl(o,r,ink=0){
    dot(o,r,ink,1);
    for(let i=-3;i<=3;i++){
      const b=i*.19;
      band(hoop(add(o,[0,1,0],b*r),[1,0,0],[0,.28,.96],r*Math.sqrt(1-b*b)*1.02),32,1.35,.72,ink,.12,2);
    }
  }
  if(shape==='gyro'){
    // Three precessing gimbals share a glass core. Each has its own moving focus.
    lens(.19*sin(p),.16*cos(p),-.22+.12*sin(p),1.04);
    pearl([0,0,0],42,1);
    for(let i=0;i<3;i++){
      const b=tau*i/3+.12*sin(p+i*2.1),f=.98+.25*cos(p+i*2.1),u=polar(1,b,0);
      const orbit=j=>hoop([0,0,0],u,polar(cos(f+j*.043),b+pi/2,sin(f+j*.043)),176+2.55*j,153+2*j);
      for(let j=-5;j<=5;j++)band(orbit(j),88,j===0?3.5:2.05,.96,j===0?1:[0,2,3][i],(j+5)/13,6);
      const alpha=.18+.334*i+(i===1?-1:1)*p/tau,mid=orbit(0);
      band(q=>mid(alpha-.14*(1-q)*(i===1?-1:1)),24,4.2,1,1,.1,2);
      dot(mid(alpha),10.2,1,1);
      if(i!==1)flash(mid(alpha),19,p*2+i);
    }
  }else if(shape==='shift'){
    // Three rounded triangular frames: a wave of elastic offsets, then an exact rest.
    lens(-.40+.12*sin(p),-.35+.11*cos(p),-.19,1.27,2,2);
    for(let i=-1;i<=1;i++){
      const phase=p-i*.47,q=(1-cos(phase))*.5,
        shift=(1-Math.exp(-4.3*q)*cos(8.7*q))-.65,
        sway=i*.21*shift+.08*sin(phase),z=i*(63+15*sin(phase));
      const tri=(s,l)=>{
        const k=s*3,n=Math.floor(k+.000001),t=k-n,b=-pi/2+n*tau/3+sway,
          d=149+6*cos(phase)+13*cos(l),r=32+3*cos(l),
          rot=j=>polar(d,b+j*tau/3,0);
        const A=rot(0),B=rot(1),C=rot(-1);
        let x,y;
        if(t<.28){
          const h=t/.28;
          x=A[0]+r*((1-h)**2*(C[0]-A[0])+h*h*(B[0]-A[0]))/d;
          y=A[1]+r*((1-h)**2*(C[1]-A[1])+h*h*(B[1]-A[1]))/d;
        }else{
          const h=lerp(r/d,1-r/d,(t-.28)/.72);
          x=lerp(A[0],B[0],h);y=lerp(A[1],B[1],h);
        }
        return [x+44*i*shift,y+30*i*shift+15,z+12*sin(l)];
      };
      for(let j=0;j<13;j++)band(s=>tri(s,tau*j/13),108,2.15,.88,j===0?1:[3,2,0][i+1],(i+1)*.26+j*.022,5);
      for(let j=0;j<18;j++)band(s=>tri((j+.8)/18,tau*s),20,1.52,.8,0,j/24,1);
      if(i>0)flash(tri(.39,0),17,p);
    }
  }else if(shape==='cube'){
    // The six planes of a hypercube: project in W, then through the camera.
    lens(-.51+.16*cos(p),.59+.19*sin(p),-.08+.095*cos(p),1.01);
    const phi=.32*sin(p),eps=.18*cos(2*p);
    function cube(pt){
      const [a,b,c,d]=pt,x=a*cos(phi)-d*sin(phi),w=a*sin(phi)+d*cos(phi),
        y=b*cos(eps)-w*sin(eps),v=b*sin(eps)+w*cos(eps),s=80/(1-.32*v);
      return [x*s,y*s,c*s];
    }
    for(let k=0;k<4;k++)for(let l=k+1;l<4;l++){
      const rest=[0,1,2,3].filter(v=>v!==k&&v!==l);
      for(let i of [-1,1])for(let j of [-1,1]){
        const face=[0,0,0,0];face[rest[0]]=i;face[rest[1]]=j;
        const path=(s,b)=>{
          let a=s*4,n=Math.min(3,Math.floor(a)),t=a-n,r=b*(2*t-1);
          face[k]=[r,b,-r,-b][n];face[l]=[-b,r,b,-r][n];return cube(face);
        };
        for(let q=0;q<4;q++)band(s=>path(s,1-.054*q),24,q===0?2.45:1.72,q===0?.97:.72,l===3?3:q===0?1:0,q*.18+.02*k,4);
      }
    }
    const sweep=t=>cube([t,-1,1,1]);
    dot(sweep(.96*sin(2*p)),7,1,1);flash(sweep(.96*sin(2*p)),15,p*2);
  }else if(shape==='ridge'){
    // A non-periodic-looking pulse on a periodic, corrugated print bed.
    lens(-.60+.08*sin(p),-.48+.12*cos(p),-.08+.10*sin(p),1.13,-6,18);
    const wave=(u,v)=>{
      const x=296*(u-.5),z=244*(v-.5),
        d=x+34*sin(v*tau-p)-25*sin(p),r=v-.52+.13*sin(1.7+p),
        ridge=149*pulse(d,36)*pulse(r,.32)+47*pulse(d-88,28)*pulse(v-.72,.3),
        trough=37*pulse(d+45,28)*pulse(v-.46,.36),
        y=33-ridge+trough-26*cos(4*pi*u+v*pi-p)*sin(pi*v)+12*sin(2*p+v*tau);
      return [x,y,z];
    };
    for(let j=0;j<47;j++){
      const v=j/46,hot=Math.pow(.5+.5*cos(tau*v-p),13);
      band(u=>wave(u,v),72,2.1+.63*hot,.98,hot>.68?1:0,v,3);
    }
    for(let j=0;j<22;j++)band(v=>wave(j/21,v),46,1.35,.8,j%5?3:1,j/30,3);
    const v=.52-.13*sin(1.7+p),s=.5+(25*sin(p)-34*sin(v*tau-p))/296;
    dot(wave(s,v),7,1,1);flash(wave(s,v),17,p*2);
  }else if(shape==='bloom'){
    // A double corolla: the outer seam opens a fraction before the inner one.
    lens(-.46+.13*sin(p),.19+.13*cos(p),.10+.17*sin(p),1.11,-6,-3);
    for(let row=0;row<2;row++)for(let i=0;i<6;i++){
      const a=tau*i/6+row*pi/6,phase=p-.72*row-.34*sin(a),
        open=.5-.5*cos(phase+1.22),l=1-row*.34;
      const petal=(s,w)=>{
        const curl=sin(pi*s),rz=9+s*(96+78*open)+14*curl,
          b=a+.097*curl-.17*s*open+.074*cos(phase)*s,
          u=rz*l,v=(35+12*open)*w*Math.pow(Math.max(0,curl),.9)*l,
          z=-12+row*15+l*(s*(107-125*open)+62*curl+28*(1-sq(w))*curl+9*cos(2*phase)*s);
        return [u*cos(b)-v*sin(b),u*sin(b)+v*cos(b),z];
      };
      for(let j=-5;j<=5;j++)band(s=>petal(s,j/5),36,Math.abs(j)===5?2.8:1.87,.93,Math.abs(j)===5?1:row?2:0,row*.24+(i/15),2);
      if(!row&&i===5)flash(petal(1,0),17,phase);
    }
    pearl([0,0,28+7*sin(p)],26+4*cos(p),1);
  }else if(shape==='nautilus'){
    // A tilted logarithmic shell. The small ribs dilate first; the mouth follows.
    lens(-.23+.085*cos(p),.19*sin(p),-.18+.19*cos(p),1.14,5,0);
    const shell=s=>{
      const b=1.02+(s-1)*tau*1.52+.08*sin(p-s*4),R=14+125*Math.pow(Math.max(.0001,s),1.42);
      return polar(R,b,68-94*s+25*sin(2.5*s-p));
    };
    const rim=s=>{
      const [o,u,v]=section(shell,s);
      const r=(7+45*Math.pow(s,1.5))*(1+.11*cos(tau*s-p*2));
      return hoop(o,u,v,r,1.5*r,.28+.28*sin(p-2.5*s));
    };
    for(let j=0;j<=81;j++){
      const s=Math.pow(j/81,.78),h=pulse(s-(.5-.46*cos(p)),.075);
      band(rim(s),44,2.1+1.4*h,.97,h>.63?1:0,s,2);
    }
    const rings=Array.from({length:109},(_,j)=>rim(j/108));
    for(let k=0;k<8;k++)band(s=>rings[Math.round(s*108)](k/8+.08*sin(p-s*4)),108,k%2?1.32:1.9,.76,k%2?3:0,k*.06,7);
    for(let k=0;k<4;k++)band(rim(.992+k*.0048),60,2.65,.96,k===3?1:2,.77,3);
    dot(shell(0),12.5,1,1);flash(rim(1)(.19+.04*sin(p)),20,p*2);
  }else if(shape==='swarm'){
    // A dispatcher feeding five actuated trumpets in sequence.
    lens(.32+.13*sin(p),-.21+.12*cos(p),-.04+.13*cos(p),1.04);
    for(let i=0;i<5;i++){
      const b=tau*i/5-1.42,phi=p*2-i*tau/5,wake=(1+cos(phi))*.5;
      const arm=u=>polar(27+(111+18*wake)*u,b+.35*(u-1)+.11*sin(phi-u*pi),52*cos(b*2+p)+31*sin(pi*u+phi)*(u-.2)-42*(1-u));
      const end=arm(1);
      const arc=s=>{
        const pt=arm(s);pt[2]*=.25+.75*s;
        return pt;
      };
      const cells=[];
      for(let j=0;j<12;j++){
        const s=j/11,[o,u,v]=section(arc,s),r=8.5+21*Math.pow(1-s,2)+13*Math.pow(s,3)+8*pulse(s-wake,.15);
        const ring=hoop(o,u,v,r,r*1.18);cells.push(ring);
        band(ring,32,1.85,.94,j===11?1:0,s*.65+i*.06,2);
      }
      for(let j=0;j<9;j++)band(q=>cells[Math.round(q*11)](j/9+.18*q),11,j%3?1.85:2.55,.97,j%3?2:0,j*.06,2);
      dot(arc(wake),9.2,1,1);pearl(end,23+10*wake*wake,i%2?2:3);
      if(wake>.7)flash(end,18*(wake-.7)/.3,phi);
    }
    pearl([0,0,2],44,1);
  }else if(shape==='ligature'){
    // Two ruled ribbons exchange front/back without ever touching.
    lens(-.16+.095*sin(p),.07*cos(p),.50+.13*sin(p),1.04);
    const spiral=(s,j,t)=>{
      const b=s*tau*1.35+p+j*pi+.12*sin(p*2-tau*s),r=72+12*sin(pi*s)+t*19;
      return [r*cos(b),150-300*s+t*25,r*sin(b)];
    };
    for(let j=0;j<2;j++){
      for(let n=-9;n<=9;n++)band(s=>spiral(s,j,n/9),112,Math.abs(n)===9?3.5:2.06,1,Math.abs(n)===9?1:j===1?2:0,(n+9)*.025+j*.16,8);
      for(let l=0;l<=19;l++)band(s=>spiral(l/19,j,s*2-1),10,1.35,.88,0,l/28,1);
      const q=.5+.46*cos(p+j*pi);
      for(let e=0;e<=1;e++)dot(spiral(e,j,(j-.5)*2),6,1,1);
      flash(spiral(q,j,1),16,p+j);
    }
    for(let i=1;i<17;i++){
      const s=i/17,l=spiral(s,0,0),r=spiral(s,1,0);
      band(q=>[lerp(l[0],r[0],q),l[1]+4*sin(pi*q),lerp(l[2],r[2],q)],12,1.85,.89,3,s,2);
    }
  }else if(shape==='shuttle'){
    // A passing wave widens each successive section of the over/under track.
    lens(.10+.10*sin(p),-.22+.12*cos(p),-.34+.08*sin(p),1.04);
    const track=s=>[154*cos(s*tau),77*sin(2*tau*s),70*sin(s*tau)+18*sin(p*2-2*tau*s)];
    const rim=s=>{
      const [o,u,v]=section(track,s);
      const reach=Math.pow(Math.max(0,cos(tau*s-p)),9),w=30+13*reach+4*cos(2*tau*s-p*2);
      return hoop(o,u,v,w,1.26*w,.23+.5*sin(p*2+s*tau));
    };
    const loops=[];
    for(let j=0;j<96;j++){
      const s=j/96,f=Math.pow(Math.max(0,cos(tau*s-p)),9),r=rim(s);loops.push(r);
      band(r,32,1.96+1.24*f,.96,f>.57?1:0,s,2);
    }
    loops.push(loops[0]);
    for(let j=0;j<8;j++)band(s=>loops[Math.round(96*s)](j/8+.39*sin(s*tau)),96,1.75,.9,j%2?3:2,j/9,6);
    const baton=rim(p/tau)(.23);
    dot(baton,13,1,1);flash(baton,23,p*2);
  }else if(shape==='iris'){
    // Twelve curved blades. Their pivots stay fixed as the inner aperture changes.
    lens(-.34+.16*sin(p),.34+.17*cos(p),-.08+.09*sin(p),1.035,-4,2);
    const close=.5+.5*cos(p),r=35+52*close;
    for(let i=0;i<12;i++){
      const a=i*tau/12+.15*close;
      const blade=(s,w)=>{
        const theta=a+(.94-.49*close)*Math.pow(s,.87)+(.42+.08*sin(pi*s))*w+.13*sin(pi*s),
          rad=lerp(171+10*sin(w*pi),r+7*cos(pi*w),s)+11*sin(s*pi)*sin(w*pi),
          z=28-52*w+34*sin(pi*s)-12*s+18*sin(a*3+p)*sin(pi*s);
        return polar(rad,theta,z);
      };
      for(let j=0;j<10;j++)band(q=>blade(q,j/9),28,j===0?3.2:1.9,.97,j===0?1:0,i/16,2);
      for(let t of [0,.08,.91,1])band(q=>blade(t,q),16,2.1,1,0,i/16,1);
    }
    for(let j=0;j<3;j++)band(q=>polar(186+4*j,tau*q,-18),112,1.72,.91,j===1?1:3,j*.08,6);
    dot(polar(190,p,-18),7,1,1);flash(polar(190,p,-18),16,p*2);
  }else if(shape==='folio'){
    // A shared spine and bowed pages. The exposed leaf rolls over and settles.
    lens(-.50+.1*sin(p),-.34+.11*cos(p),-.22+.055*sin(p),1.10,-7,-14);
    const page=(v,u,b)=>{
      const curl=sin(b)*sin(v*pi),R=159*(1+.043*cos(pi*u));
      return [v*R*cos(b)+24*curl,-114+228*u+9*curl*(u-.5),v*R*sin(b)+25*sin(v*pi)+8*curl*cos(pi*u)-31];
    };
    for(let i=0;i<16;i++){
      const q=i/15,b=.035+pi*.972*q-.13*sin(q*tau)+.12*sin(q*pi)*cos(p);
      const leaf=(w,t=b)=>s=>{
        const i=s*4,j=Math.min(3,Math.floor(i)),u=i-j,h=lerp(w,1-w,u);
        return page([h,1-w,1-h,w][j],[w,h,1-w,1-h][j],t);
      };
      for(let j=0;j<3;j++)band(leaf(j*.026),64,j?1.46:2.42,.84,j===0?0:3,q*.74,4);
    }
    const turn=.5-.5*cos(p),b=.08+.936*pi*(turn*turn*(3-2*turn));
    for(let j=0;j<16;j++)band(s=>page(s,j/15,b),28,j===0||j===15?3:1.75,.97,j%5===0?1:2,.16,2);
    for(let j=0;j<5;j++)band(q=>page(1-.024*j,q,b),25,2.05,.98,1,.35,1);
    flash(page(.99,.035,b),16,p*2);
  }
  const bias={nautilus:.8,swarm:.68,ligature:.4,shuttle:.4,iris:.5,folio:.75,gyro:0.12,shift:0.56,cube:0.47,ridge:0.66,bloom:0.69}[shape];
  const cx=260+bias*((xmin+xmax)/2-260),cy=226+bias*((ymin+ymax)/2-226);
  const fit=Math.min(1,206/Math.max(cx-xmin,xmax-cx),206/Math.max(cy-ymin,ymax-cy));
  c.translate(260,226);c.scale(fit,fit);c.translate(-cx,-cy);
  const gradients=(classic?[
    ['#ff89d0','#ffd8cf','#fff9ac','#f6c6ff','#dba0ff','#ff82bd'],
    ['#ffacbd','#fff6b8','#fffce4','#fff4a8','#ffc6d9','#fff1ac'],
    ['#ff67b9','#ffbcca','#ffd6bb','#ffa1d6','#f785e5','#d88cff'],
    ['#b798ff','#f4beff','#ffcbf0','#c8aeff','#c68fff','#ff8eb9']
  ]:[
    [hot,peach,light,accent,violet,hot],
    [peach,light,'#fffef0',light,peach,light],
    [hot,peach,light,hot,hot,violet],
    [violet,accent,peach,accent,violet,hot]
  ]).map(colors=>{
    const g=c.createLinearGradient(98,49,430,409);
    colors.forEach((v,i)=>g.addColorStop([0,.27,.39,.61,.82,1][i],v));return g;
  });
  const luma=(x,y,r,wave,color=0)=>{
    c.globalAlpha=1;c.save();c.translate(x,y);c.rotate(.14*sin(wave));
    const g=c.createRadialGradient(0,0,.1,0,0,r*1.48);
    g.addColorStop(0,light+'92');g.addColorStop(.4,peach+'38');g.addColorStop(1,hot+'00');
    c.fillStyle=g;c.fillRect(-r*1.5,-r*1.5,r*3,r*3);
    c.beginPath();c.moveTo(0,-r);
    const h=r*.105;
    c.quadraticCurveTo(h,-h,r,0);c.quadraticCurveTo(h,h,0,r);
    c.quadraticCurveTo(-h,h,-r,0);c.quadraticCurveTo(-h,-h,0,-r);
    c.fillStyle=color?'#fff5fb':light;c.fill();c.restore();
  };
  plate.sort((a,b)=>a.d-b.d);
  for(const s of plate){
    const lit=clamp(.53+s.d/274);
    if(s.path){
      c.globalAlpha=s.opacity*(opal?.41+.59*lit:.38+.615*lit);
      c.lineWidth=(opal?.94+.45*lit:.82+.31*lit)*s.width;c.strokeStyle=gradients[s.ink];c.stroke(s.path);
    }else{
      const {x,y,r,ink}=s;
      c.globalAlpha=1;
      const g=c.createRadialGradient(x-.32*r,y-.5*r,r*.02,x,y,r);
      g.addColorStop(0,'#fffbe6');g.addColorStop(.26,classic?(ink===1?'#fff3a8':ink===2?'#ff9fc6':'#dfbaff'):[peach,light,hot,accent][ink]);
      g.addColorStop(.73,classic?(ink===1?'#f392ad':ink===2?'#b64698':'#7e4cbe'):[shade,hot,shade,violet][ink]);
      g.addColorStop(.94,dark);g.addColorStop(1,classic?'#ffb0dd':peach);
      c.beginPath();c.arc(x,y,r,0,tau);c.fillStyle=g;c.fill();
      c.lineWidth=1.5;c.strokeStyle=gradients[ink];c.stroke();
      if(s.glint&&r>12)luma(x-.37*r,y-.47*r,.31*r,p);
    }
  }
  for(const args of stars)luma(...args);
  c.globalAlpha=1;
};
})();

/* Manual navigation is normal playback. Freeze only for holds, reading, the
   overview, blur and hidden tabs. Offscreen artwork never has its own loop. */
const syncCrest=(()=>{
  let canvas=null,frame=0,last=0,target=0,clock=0,blocked=true,inside=false;
  const observer=typeof IntersectionObserver==='undefined'?null:new IntersectionObserver(entries=>{
    for(const entry of entries)if(entry.target===canvas?.parentElement){
      inside=entry.isIntersecting;wake();
    }
  });
  function wake(){
    if(!canvas||!inside||blocked||document.hidden){
      cancelAnimationFrame(frame);frame=0;last=target=0;return;
    }
    if(!frame)frame=requestAnimationFrame(step);
  }
  function step(now){
    frame=0;
    if(!canvas||!inside||blocked||document.hidden)return;
    if(!last||now>=target-1){
      clock+=last?Math.min(.10,(now-last)/1000):0;
      last=now;target=(target&&now-target<35?target:now)+1000/30;
      const shape=canvas.dataset.motion;
      const dial=canvas.parentElement;
      const w=Math.min(1080,Math.max(320,Math.round(dial.clientWidth*.75*Math.min(2.2,Math.max(1.7,window.devicePixelRatio||1)))));
      // The completed ring holds between reveals. Repaint on resize or phase change.
      if(shape!=='ring'||clock%5<1.22||canvas.width!==w||!dial.hasAttribute('data-live')){
        if(w!==canvas.width){canvas.width=w;canvas.height=w}
        if(!canvas.getContext('2d'))return;
        paintCrest(canvas,shape,'opal',clock);
        dial.setAttribute('data-live','');
      }
    }
    wake();
  }
  return (slide,frozen,reduced)=>{
    const next=reduced?null:slide?.querySelector('.crest-motion');
    if(next!==canvas){
      observer?.disconnect();cancelAnimationFrame(frame);frame=last=target=clock=0;
      canvas?.parentElement.removeAttribute('data-live');
      canvas=next;inside=!observer;
      if(canvas)observer?.observe(canvas.parentElement);
    }
    blocked=frozen||reduced;wake();
  };
})();

