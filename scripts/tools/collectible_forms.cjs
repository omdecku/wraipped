'use strict';
// Twenty-four original 3D pin designs. Distinct mesh per story, not four recolours
// of one silhouette. Coordinates use a positive-up orthographic projection;
// the shared depth-plate renderer owns projection, film, antialiasing and alpha.
module.exports=({world,frame,solid,box,ball,tube,rod,arc,glint,pt,list})=>{
  const {PI,sin}=Math,tau=2*PI;
  const at=(F,x,y,z,rz=0,rx=0,ry=0)=>frame(F,[x,y,z],[rx,ry,rz]);
  const tile=(F,x,y,z,w,h,d,r,k=0,rz=0)=>box(at(F,x,y,z,rz),w,h,d,r,Math.min(r*.8,d*.39),k);
  function stroke(F,points,z,r,k=2){
    for(let i=1;i<points.length;i++){
      const [x,y]=points[i-1],[u,v]=points[i];
      rod(F,[x,y,z],[u,v,z],r,k);
    }
  }
  function bezel(F,x,y,z,r,stone=4){
    const H=at(F,x,y,z);
    ball(H,[0,0,0],r,3,[1,1,.41]);
    arc(H,[0,0,.24*r],r*.79,0,360,r*.157,2);
    ball(H,[0,0,.28*r],r*.64,stone,[1,1,.72]);
    ball(H,[-r*.21,r*.27,r*.677],r*.094,2,[1,1,.42]);
  }
  function plus(F,x,y,z,r,k=2,rz=0){
    const H=at(F,x,y,z,rz);
    for(const angle of [0,90])tile(H,0,0,0,2*r,.54*r,.55*r,.21*r,k,angle);
  }
  function blaze(F,x,y,z,r,k=2,rz=0){
    glint(at(F,x,y,z,rz),0,0,0,r,k);
  }
  return {
    gauntlet(){
      // The skill rack: a left-hand studio glove. Five articulated fingertip
      // cartridges feed an oversize sixth lens through a pair of tapered rails.
      const F=world(-11,-22,-12);
      const shell=[[-111,58],[112,58],[111,-10],[82,-103],[-90,-103],[-113,-17]];
      solid(at(F,0,0,-13),shell,63,24,16,3);
      solid(at(F,0,0,14),shell,29,25,11,0);
      solid(at(F,0,-9,29),[[-96,41],[95,41],[73,-66],[0,-90],[-75,-66]],20,18,8,1);
      const joints=[[-86,103,54,104,8],[-29,119,55,138,3],[30,113,54,124,-4],[86,96,49,94,-13]];
      for(const [x,y,w,h,a] of joints){
        const P=at(F,x,y,-2,a,-7),q=h*.5;
        box(P,w-8,h+20,50,21,16,3);
        tile(P,0,-q*.56,5,w,q*.88,59,15,1);
        tile(P,0,-q*.06,3,w-7,9,54,5,2);
        tile(P,0,q*.5,7,w,q*.96,64,23,0);
        bezel(P,0,q*.53,39,w*.43);
        tile(P,0,-q*.55,35,w*.52,6,6,3,2);
      }
      const thumb=at(F,-131,-9,-5,42,-7,7);
      box(thumb,64,139,56,28,20,3);
      tile(thumb,0,-30,6,73,86,66,23,1);
      tile(thumb,0,15,6,59,10,57,4,2);
      tile(thumb,0,51,9,62,70,69,26,0);
      bezel(thumb,0,48,42,26);
      for(const d of [-1,1]){
        stroke(F,[[d*77,18],[d*64,-33],[d*46,-51]],40,4,2);
        stroke(F,[[d*46,-68],[d*27,-78]],40,4,2);
      }
      bezel(F,0,-16,41,57);
      blaze(F,0,-16,83,27,2);
      tile(F,0,-108,-2,161,53,68,16,3);
      tile(F,0,-130,-1,191,67,85,19,1);
      for(const y of [-100,-159])tile(F,0,y,0,204,17,89,8,2);
      for(const d of [-1,1])for(const x of [51,70])tile(F,d*x,-128,44,9,28,9,4,2,-14*d);
      tile(F,0,-128,47,63,40,16,11,3);
      for(const x of [-15,0,15])tile(F,x,-128,57,8,17,7,4,4,-18);
    },
    pixel_nitpicker(){
      // One offending pixel floats outside a four-pixel sampling loupe.
      const F=world(-12,23,33);
      rod(F,[0,-78,0],[0,-226,0],24,3);
      tile(F,0,-184,0,72,152,69,32,1);
      for(const y of [-131,-241])tile(F,0,y,1,77,18,70,9,2);
      for(const y of [-162,-183,-204])tile(F,0,y,34,42,8,7,4,0);
      ball(F,[0,20,0],126,3,[1,1,.21]);
      arc(F,[0,20,0],118,0,360,26,0);
      arc(F,[0,20,19],111,0,360,10,2);
      for(const [x,y,z,k,a] of [[-33,-33,27,1,0],[33,-33,27,2,0],[-33,33,27,0,0],[58,57,84,4,-17]]){
        tile(F,x,y+20,z,58,58,28,11,k,a);
      }
      blaze(F,147,41,12,30,2);blaze(F,-104,152,14,20,1,-17);
    },
    trust_verify(){
      const F=world(-9,-25,-7);
      const shield=[[-152,126],[0,183],[152,126],[137,-38],[78,-125],[0,-176],[-78,-125],[-137,-38]];
      const layer=(ratio,z,d,k)=>solid(at(F,0,0,z),shield.map(([x,y])=>[x*ratio,y*ratio]),d,34,14,k);
      layer(1,-11,75,0);layer(.92,27,31,2);layer(.82,39,26,3);
      const check=[[-95,6],[-68,30],[-32,-11],[65,87],[94,61],[-33,-69]];
      solid(at(F,21,-24,57),check,26,17,7,1);
      solid(at(F,-7,11,81),check,28,17,9,2);
      for(const [x,y] of [[0,135],[-113,93],[113,93],[0,-123]])ball(F,[x,y,51],10,4);
    },
    one_word(){
      // A heavy punctuation key in a single speech balloon.
      const F=world(-17,-29,-10);
      solid(F,[[-174,135],[174,135],[174,-95],[-14,-95],[-102,-177],[-91,-95],[-174,-95]],91,58,19,0);
      tile(F,0,18,43,298,186,31,43,1);
      tile(F,-9,21,65,161,148,34,28,3);
      tile(F,-9,23,82,147,134,42,25,2);
      solid(at(F,-9,50,106),[[-24,32],[24,32],[14,-39],[-14,-39]],26,14,8,3);
      ball(F,[-9,-15,112],17,0,[1,1,.76]);
      for(const x of [-113,97])for(const y of [-2,23,48])ball(F,[x,y,58],7,0);
      for(const [x,y,a] of [[112,157,-15],[158,134,-49],[188,92,-80]])tile(F,x,y,66,19,60,21,9,2,a);
    },
    terminal_native(){
      const F=world(-15,-27,-6);
      tile(F,0,-123,0,232,60,143,23,3);
      tile(F,0,-145,0,272,42,174,18,1);
      tile(F,0,25,-25,293,213,167,42,0);
      for(const x of [-1,1])for(const z of [-71,-48,-25,-2,21])tile(F,x*146,20,z,7,105,10,4,3);
      tile(F,0,17,56,323,259,92,55,1);
      tile(F,-4,30,92,276,183,45,43,2);
      tile(F,-4,30,109,265,172,44,41,3);
      stroke(F,[[-83,70],[-33,30],[-83,-10]],135,14,4);
      tile(F,37,-10,136,82,25,22,10,4);
      tile(F,-69,-79,101,93,13,9,6,0);
      for(const x of [72,97])ball(F,[x,-78,103],10,x===72?3:2);
      blaze(F,144,148,90,35,2,-9);
    },

    one_more(){
      const F=world(-12,23,-26);
      const jaw=[[-43,-146],[-38,26],[-99,75],[-104,139],[-57,180],[-54,108],[0,78],[54,108],[57,180],[104,139],[99,75],[38,26],[43,-146],[27,-173],[-27,-173]];
      solid(F,jaw,84,27,13,0);
      solid(at(F,0,0,40),jaw.map(([x,y])=>[.88*x,.94*y]),22,21,6,1);
      tile(F,0,-34,52,29,133,14,13,3);
      tile(F,0,-31,58,12,95,9,6,2);
      bezel(F,0,-126,54,30);
      const sticker=at(F,88,-26,45,13);
      ball(sticker,[0,0,0],58,3,[1,1,.47]);
      arc(sticker,[0,0,9],50,0,360,9,2);
      plus(sticker,0,0,30,34,4);
      plus(F,-118,6,27,21,2,-14);plus(F,-77,-48,23,12,1,6);
    },
    ship_first(){
      // A tiny sprint vehicle: glass lens, double tail fin, fluted exhaust.
      const F=world(-10,-19,-34);
      ball(F,[0,24,0],79,1,[1.03,1.8,1]);
      const cone=[[-66,100],[0,202],[66,100]];
      solid(at(F,0,0,1),cone,90,35,16,0);
      for(const d of [-1,1]){
        solid(at(F,0,0,-12),[[d*45,-6],[d*124,-55],[d*132,-143],[d*60,-95]],59,24,13,0);
        tile(F,d*94,-86,21,14,41,12,7,2,d*28);
        blaze(F,d*118,60,14,25,2,18);
      }
      bezel(F,0,31,76,51);
      for(const x of [-21,0,21])tile(F,x,-45,72,10,26,10,5,0);
      tile(F,0,-91,3,118,20,104,10,2);
      tile(F,0,-108,0,97,32,93,13,3);
      for(const i of [-1,0,1]){
        const end=i===0?200:161;
        tube(F,t=>[i*(28+12*t),-122-(end-122)*t,1],t=>(i===0?19:13)*(1-t*.86),i===0?2:4,24);
      }
      blaze(F,-92,-166,23,17,1);
    },
    midnight(){
      const F=world(-9,-17,9);
      const moon=[[-1,174],[-94,152],[-158,87],[-177,0],[-157,-88],[-93,-151],[4,-169],[94,-141],[149,-80],[60,-94],[-26,-62],[-65,3],[-62,85]];
      solid(F,moon,60,36,13,0);
      for(const [x,y,r] of [[-117,70,21],[-143,17,12],[-102,-93,13],[-54,-123,15]])ball(F,[x,y,29],r,1,[1,1,.27]);
      const C=at(F,58,-26,50,-13,-10);
      arc(C,[69,11,-3],43,-97,99,15,2);
      solid(C,[[-81,62],[81,62],[65,-65],[-63,-65]],117,31,24,1);
      const rim=at(C,0,62,0,0,90);
      ball(rim,[0,0,-5],74,3,[1,.86,.12]);
      ball(rim,[0,0,-1],61,0,[1,.83,.11]);
      arc(rim,[0,0,0],71,0,360,12,2);
      blaze(C,0,-5,65,41,2,-6);
      for(const i of [-1,1])tube(C,t=>[i*22+9*sin(t*tau),89+t*60,-1],t=>8*(1-.63*t),4,36);
    },
    rabbit_hole(){
      const F=world(-13,-20,-12);
      // The rabbit has just dived down; only its ears and paws peek back up.
      const H=at(F,0,-70,-8);
      solid(H,[[-121,78],[121,78],[94,-94],[-97,-94]],152,24,17,0);
      tile(H,0,-88,0,212,26,157,13,1);
      tile(H,0,30,5,241,46,171,18,2);
      tile(H,0,29,89,61,49,22,10,3);blaze(H,0,30,103,23,4);
      const brim=at(F,0,19,0,0,90);
      ball(brim,[0,0,0],180,1,[1,.76,.14]);
      ball(brim,[0,0,-12],143,3,[1,.73,.11]);
      for(const d of [-1,1]){
        const ear=at(F,d*46,100,1,-d*(d===1?27:16),9);
        ball(ear,[0,0,0],45,1,[1,2.52,.68]);
        ball(ear,[0,9,19],27,2,[1,3.15,.42]);
        ball(F,[70*d,43,83],29,1,[1.26,.9,.72]);
        for(const x of [-8,8])tile(F,70*d+x,33,102,4,15,5,2,3);
      }
      blaze(F,-148,118,3,28,2,9);blaze(F,151,72,4,19,2,-18);
    },

    orchestrator(){
      // The three tiny operators swivel around a central baton.
      const F=world(-12,15,7);
      const bot=(x,y,a,z=0)=>{
        const B=at(F,x,y,z,a,0,-a*.7);
        tile(B,0,0,0,117,95,84,37,0);
        tile(B,0,0,38,103,79,31,31,2);
        tile(B,0,0,50,87,62,20,24,3);
        for(const d of [-1,1]){
          tile(B,d*19,0,60,15,31,14,7,4);
          tile(B,d*58,0,-2,18,42,38,9,1);
        }
        rod(B,[0,45,0],[0,61,0],5,2);
        ball(B,[0,65,0],11,1);
      };
      bot(0,95,0,-9);bot(-123,14,18);bot(123,14,-18);
      const baton=at(F,-26,-68,67,-38);
      tube(baton,t=>[0,-33+t*184,0],t=>14-7*t,2,34);
      tile(baton,0,-85,0,53,134,48,21,0);
      for(const y of [-32,-133])tile(baton,0,y,0,63,18,58,9,1);
      blaze(baton,0,151,1,39,4,11);
      for(const d of [-1,1])arc(F,[0,-46,-6],87,d<0?112:18,d<0?162:68,6,2);
    },
    autopilot(){
      const F=world(-10,16,6);
      for(const d of [-1,1]){
        for(let i=0;i<3;i++){
          const W=at(F,d*(145-17*i),36-41*i,-12-i*3,d*(26-i*9));
          tile(W,0,0,0,167-15*i,59,46,28,i===1?2:1);
        }
      }
      ball(F,[0,7,0],107,0,[1,1,.75]);
      arc(F,[0,7,41],102,0,360,14,2);
      tile(F,0,11,71,180,102,64,42,3);
      for(const x of [-43,43])arc(F,[x,25,103],26,205,335,7,4);
      ball(F,[0,-61,62],13,1,[.75,1,.6]);
      const halo=at(F,0,144,6,0,82);
      arc(halo,[0,0,0],70,0,360,11,2);
      for(const [x,y,a] of [[121,145,11],[83,104,-4]]){
        const Z=at(F,x,y,60,a);
        stroke(Z,[[-14,15],[14,15],[-14,-15],[14,-15]],0,6,2);
      }
    },
    model_hopper(){
      // A switching frog with a pair of opposed transfer arrows on its belly.
      const F=world(-14,-18,-9);
      ball(F,[0,5,0],129,0,[1,.83,.62]);
      for(const d of [-1,1]){
        ball(F,[d*79,90,7],59,1,[1,1,.77]);
        ball(F,[d*79,94,30],48,2,[1,1,.64]);
        ball(F,[d*79,95,51],34,3,[1,1,.65]);
        ball(F,[d*79-9,108,68],12,4,[1,1,.61]);
        ball(F,[d*79+12,87,71],5,4);
        const foot=at(F,d*139,-56,-16,d*31,0,d*23);
        ball(foot,[0,0,0],46,1,[1,1.58,.81]);
        for(let i=-1;i<=1;i++)rod(foot,[0,-44,0],[i*35,-80+10*Math.abs(i),12],14,2);
      }
      for(const x of [-16,16])ball(F,[x,37,79],6,3);
      tube(F,t=>[-91+182*t,11+18*Math.pow(2*t-1,2),81-20*Math.pow(2*t-1,2)],6,3,36);
      tile(F,0,-58,51,172,90,55,36,1);
      const arrow=[[-51,10],[23,10],[23,24],[57,0],[23,-24],[23,-10],[-51,-10]];
      for(const d of [-1,1])solid(at(F,-7*d,-58+17*d,83,d===1?0:180),arrow,15,8,4,d===1?3:2);
      blaze(F,-151,110,27,25,2,3);
    },
    context_jumper(){
      const F=world(-17,-25,-7);
      const folder=[[-142,-88],[-142,125],[-44,125],[-12,91],[143,91],[143,-88]];
      for(const [x,y,z,a,k] of [[-33,43,-72,9,1],[7,15,-26,-4,2],[36,-22,14,-10,0]]){
        const C=at(F,x,y,z,a);
        solid(C,folder,34,22,10,k);
        tile(C,-85,103,19,65,8,7,4,3);
        tile(C,0,-13,36,294,173,47,24,k);
        tile(C,-66,21,59,106,52,10,9,1);
        tile(C,-66,21,65,66,9,6,4,3);
      }
      const pointer=[[0,69],[-62,-48],[-21,-39],[-17,-91],[16,-91],[21,-39],[62,-48]];
      const C=at(F,98,-33,115,22,4,-3);
      solid(C,pointer,44,13,6,3);
      solid(at(C,0,-5,24),pointer.map(([x,y])=>[.8*x,.8*y]),20,9,4,2);
      for(const [x,y,a] of [[0,94,0],[-45,81,39],[45,81,-39]])tile(C,x,y,7,13,43,14,6,4,a);
    },

    structure(){
      const F=world(-19,22,10);
      // Three components snapped to a drafter's square to the last millimetre.
      solid(F,[[-172,178],[-103,178],[-103,-96],[173,-96],[173,-165],[-172,-165]],58,21,13,1);
      bezel(F,-136,-131,31,24);
      for(let i=0;i<10;i++){
        const length=i%3===0?36:20;
        tile(F,-105-length*.5,-72+i*24,30,length,7,9,3,3);
        tile(F,-80+i*24,-99-length*.5,30,7,length,9,3,3);
      }
      for(const [j,l] of [[0,271],[1,212],[2,143]]){
        const y=-47+88*j;
        tile(F,-87+l*.5,y,-1,l,76,87,20,0);
        tile(F,-49,y,46,51,50,12,10,3);
        tile(F,-49,y,54,33,32,12,7,2);
        tile(F,-14+(l-93)/2,y,42,l-93,17,13,8,1);
      }
      blaze(F,142,134,3,50,2,-7);blaze(F,91,179,2,18,1,7);
    },
    glue_code(){
      const F=world(-9,-25,13);
      // Glassy lab flask with a tiny pair connector sealed in the brew.
      const flask=[[-49,127],[49,127],[49,46],[162,-126],[133,-161],[-133,-161],[-162,-126],[-49,46]];
      solid(F,flask,97,36,19,1);
      tile(F,0,124,0,147,35,111,17,2);
      tile(F,0,107,0,101,12,101,6,0);
      solid(at(F,0,0,49),[[-65,-11],[65,-11],[137,-131],[113,-146],[-116,-146],[-137,-130]],28,22,7,0);
      for(let i=0;i<3;i++)tile(F,-33,41+i*21,50,26-i*5,7,7,3,3);
      const H=at(F,0,-79,70,26);
      for(const d of [-1,1]){
        const x=d*32,z=8*d;
        arc(H,[x+13*d,0,z],22,-d*90,180-d*90,10,d===1?2:4);
        arc(H,[x-13*d,0,z],22,d*90,180+d*90,10,d===1?2:4);
        for(const y of [-22,22])rod(H,[x-13,y,z],[x+13,y,z],10,d===1?2:4);
      }
      for(const [x,y,s,k] of [[-94,41,20,2],[-107,107,29,0],[22,178,23,1],[-28,211,12,2],[57,210,9,0]]){
        ball(F,[x,y,0],s,k);ball(F,[x-.26*s,y+.43*s,.85*s],s*.21,4);
      }
      blaze(F,105,73,4,36,2,5);
    },
    daily(){
      const F=world(-13,-20,-9);
      for(const d of [-1,1]){
        rod(F,[79*d,-88,0],[108*d,-153,0],19,1);
        rod(F,[74*d,96,0],[106*d,150,0],13,3);
        const bell=at(F,108*d,122,1,-d*31);
        ball(bell,[0,8,0],70,0,[1,.71,.83]);
        tile(bell,0,-2,0,153,25,126,12,2);
        ball(bell,[0,59,0],14,1);
      }
      ball(F,[0,0,0],138,1,[1,1,.54]);
      arc(F,[0,0,31],125,0,360,22,0);
      arc(F,[0,0,51],113,0,360,10,2);
      ball(F,[0,0,44],108,3,[1,1,.3]);
      for(let j=0;j<12;j++){
        const P=at(F,0,0,0,j*30);
        tile(P,0,89,65,10,j%3?13:24,10,5,j%3?1:2);
      }
      rod(F,[0,0,79],[-47,28,79],10,1);
      rod(F,[0,0,83],[40,60,83],9,4);
      bezel(F,0,0,85,19,0);
      for(const [x,y,a] of [[-31,187,14],[1,192,0],[35,187,-14]])tile(F,x,y,8,12,28,13,5,2,a);
    },
    weekend(){
      // A sun in shades behind the open Saturday laptop.
      const F=world(-13,24,8),S=at(F,-36,77,-27);
      for(let j=0;j<9;j++){
        const P=at(S,0,0,0,j*40);
        tile(P,0,124,0,31,59,32,15,2);
      }
      ball(S,[0,0,0],100,2,[1,1,.72]);
      for(const d of [-1,1]){
        tile(S,46*d,15,68,93,61,23,25,1);
        tile(S,46*d,15,80,82,51,19,22,3);
        tile(S,46*d-13,17,92,9,35,8,4,4,-28);
      }
      tile(S,0,25,80,27,13,15,6,3);
      arc(S,[0,-17,69],31,211,336,7,0);
      const L=at(F,10,-70,59,-5,2,-5);
      tile(L,0,22,0,300,176,37,24,3);
      tile(L,0,19,18,305,184,30,24,0);
      tile(L,0,-80,-19,338,24,127,11,1);
      tile(L,0,-78,46,92,10,5,4,3);
      blaze(L,0,24,45,46,2);
      for(const x of [98,116])tile(L,x,-48,33,11,12,8,5,x===98?2:4);
    },

    detective(){
      const F=world(-7,-17,-7);
      // The ladybug investigates its own stack trace through a monocle.
      for(const d of [-1,1]){
        for(const [x,y,a,b] of [[121,-30,143,4],[119,-68,158,-78],[102,-103,126,-138]]){
          stroke(F,[[d*77,-58],[d*x,y],[d*a,b]],-5,11,3);
          ball(F,[d*a,b,-5],16,2);
        }
      }
      ball(F,[0,-49,0],100,3,[1,1.08,.7]);
      for(const d of [-1,1]){
        const B=at(F,48*d,-70,34,8*d);
        ball(B,[0,0,0],52,0,[.96,1.66,.84]);
        for(const [x,y] of [[-8,20],[9,-19]])ball(B,[x*d,y,40],14,2,[1,1,.59]);
      }
      ball(F,[0,57,19],99,1,[1,.82,.78]);
      for(const x of [-39,39]){
        ball(F,[x,56,89],21,3,[.9,1.24,.65]);
        ball(F,[x-5,63,101],6,4);
      }
      const hat=at(F,0,133,18,8);
      solid(hat,[[-79,-12],[-59,67],[0,55],[64,72],[80,-12]],105,23,14,0);
      tile(hat,0,8,2,156,25,117,12,2);
      ball(hat,[0,-12,7],135,3,[1,.159,.69]);
      arc(F,[43,53,112],43,0,360,10,2);
      rod(F,[75,25,111],[138,-37,106],10,1);
      rod(F,[96,4,110],[138,-37,106],15,2);
    },
    automate(){
      const F=world(-14,21,-10);
      // The motor turns the repeat-loop; two arrowheads travel counterclockwise.
      const gear=list(32,i=>pt((i%4===0||i%4===3)?89:117,(i+.5)*tau/32));
      solid(F,gear,86,10,8,0);
      arc(F,[0,0,42],63,0,360,13,2);
      ball(F,[0,0,44],54,3,[1,1,.45]);
      solid(at(F,3,0,68),[[-16,32],[35,0],[-16,-32]],19,11,6,4);
      for(const d of [-1,1]){
        const R=at(F,0,0,0,d===1?-15:165);
        arc(R,[0,0,2],150,8,140,19,d===1?2:1);
        const arrow=at(R,-114.9,96.4,1,140);
        solid(arrow,[[-49,-17],[0,53],[49,-17]],58,17,9,d===1?2:1);
        for(const a of [20,48,76,104,132])ball(R,pt(74,a*PI/180,46),7,1);
      }
    },
    diff_machine(){
      const F=world(-20,-24,-8);
      // Dual output slots: a change receipt re-enters as a new patch.
      tile(F,0,37,-48,268,163,108,33,3);
      tile(F,0,10,0,323,179,161,39,0);
      tile(F,0,10,60,330,147,83,27,1);
      tile(F,0,0,98,256,43,23,10,3);
      tile(F,0,128,-23,214,150,18,11,1);
      for(const [x,y,l] of [[-16,172,140],[-38,141,96],[-22,110,128]])tile(F,x,y,-13,l,9,7,4,3);
      for(const x of [70,94,118])ball(F,[x,44,100],9,x>90?3:2);
      const bill=at(F,0,-12,113,0,-12);
      const edge=list(11,i=>[106-i*21,-162+14*(i%2)]);
      solid(bill,[[-104,16],[106,16],...edge],18,8,3,2);
      plus(bill,-68,-28,13,23,3);
      tile(bill,-68,-90,12,46,13,9,5,0);
      for(const y of [-20,-82]){
        tile(bill,25,y,10,112,14,9,5,3);
        tile(bill,6,y-23,10,76,10,9,5,3);
      }
      plus(F,151,154,10,29,2,8);tile(F,-150,133,8,54,18,20,7,1,12);
    },
    spec_first(){
      const F=world(-11,-17,9);
      tile(F,0,-5,0,254,331,59,32,0);
      tile(F,0,-10,31,219,279,20,19,1);
      tile(F,0,135,44,121,59,27,17,3);
      tile(F,0,141,59,100,26,13,9,2);
      arc(F,[0,171,39],25,-10,190,11,2);
      for(const y of [62,-12,-86]){
        tile(F,-65,y,43,46,46,12,8,3);
        if(y!==-86)stroke(F,[[-77,y+1],[-69,y-10],[-52,y+11]],51,6,4);
        tile(F,26,y+9,43,100,11,11,5,0);
        tile(F,13,y-12,43,74,9,10,4,0);
      }
      const pen=at(F,113,-7,81,-25,0,4);
      tile(pen,0,19,0,53,220,48,11,2);
      tile(pen,-9,21,24,10,181,9,4,1);
      tile(pen,0,136,0,57,27,55,10,3);
      tile(pen,0,159,0,51,30,50,12,1);
      solid(pen,[[-28,-86],[28,-86],[0,-151]],41,9,5,1);
      solid(at(pen,0,0,2),[[-13,-125],[13,-125],[0,-156]],31,6,3,3);
    },

    bilingual(){
      const F=world(-11,-18,-9);
      const balloon=[[-104,89],[104,89],[104,-67],[2,-67],[-67,-131],[-58,-67],[-104,-67]];
      const back=at(F,-81,71,-47,13);
      solid(back,balloon,51,31,11,0);
      stroke(back,[[-47,-34],[-9,56],[8,56],[46,-34]],31,12,2);
      stroke(back,[[-28,-9],[25,-9]],31,10,2);
      const front=at(F,77,-36,23,2);
      solid(front,balloon.map(([x,y])=>[-x,y]),61,32,14,1);
      stroke(front,[[36,-33],[36,56],[-12,56]],35,12,3);
      arc(front,[-11,31,35],25,90,270,12,3);
      stroke(front,[[30,6],[-8,6],[-36,-33]],35,12,3);
      blaze(F,-110,-91,-20,32,2,9);
      for(const [x,y,a] of [[74,105,19],[121,94,-12],[158,79,-43]])tile(F,x,y,0,14,47,19,7,2,a);
    },
    clean_slate(){
      const F=world(-15,-20,-7);
      const eraser=at(F,1,14,0,-38,-4);
      tile(eraser,0,-87,-1,167,119,108,32,2);
      tile(eraser,0,92,-1,167,117,108,32,1);
      tile(eraser,0,4,0,176,154,118,22,0);
      for(const y of [-62,67])tile(eraser,0,y,1,179,9,119,4,3);
      blaze(eraser,0,3,69,57,2,8);
      for(const [x,y,s,a] of [[21,-124,42,-5],[83,-135,27,6],[103,-89,67,2],[145,-126,24,16],[-148,-110,35,13]]){
        tile(F,x,y,42,s,15,19,7,1,a);
      }
    },
    polisher(){
      const F=world(-10,22,12);
      // A buffing machine and two intersecting polished highlights.
      const pad=(y,r,h,k)=>ball(F,[0,y,0],r,k,[1,h/r,.93]);
      pad(-94,162,36,2);
      pad(-72,154,24,1);
      pad(-53,147,32,3);
      pad(-29,126,40,0);
      tile(F,5,16,0,157,99,116,31,1);
      for(const x of [-36,-12,12,36])tile(F,x,10,58,12,39,12,6,3,-17);
      const handle=at(F,23,57,1,13);
      stroke(handle,[[-66,0],[-66,54],[-34,86],[78,86],[98,64],[98,36],[72,10],[13,10]],0,25,0);
      rod(handle,[-28,87,0],[71,87,0],29,2);
      tile(handle,10,49,1,30,27,31,12,3);
      blaze(F,-129,84,38,53,2,9);blaze(F,-86,149,22,24,4,17);
      blaze(F,144,-63,78,40,4,-21);blaze(F,48,-120,5,18,2,14);
      for(const i of [1,2])arc(at(F,0,-109-i*14,0,0,90),[0,0,0],135-i*22,215,331,5,2);
    },

  };
};
