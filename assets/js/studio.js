// Exports are a closed projection: reviewed share fields and an explicitly cleared local image.
// No access to story text, full stats, location, user identity or environment-derived timestamps.
const {shareUI,drawPreview,prepareX}=(()=>{
  const share=data.share?.title ? data.share : null, year=String(data.year);
  const dim={'4:5':[1080,1350],'16:9':[1600,900],'9:16':[1080,1920]};
  const posters=[];
  const add=(id,en,local,info=share)=>posters.push({id,label:ru?local:en,info});
  const signal=share?.signal, cards=share?.collectibles;
  // A closed, embedded model plate. Never derive art from the public nickname,
  // private prose, badge list or locale. The same image also works without JS.
  const plate=signal?.class_id && document.querySelector('.crest[data-role="'+
    CSS.escape(signal.class_id)+'"] .crest-object');
  const emblem=plate && plate.dataset.form===signal.class_id &&
    plate.src.startsWith('data:image/webp;base64,')?plate:null;
  const {facts=[],tools=[],hour_shape:hours,year_shape:calendar,
    added,removed,streak_start:streakStart,streak_length:streakLength}=cards||{};
  const daysInYear=+year%4===0&&(+year%100!==0||+year%400===0)?366:365;
  const validCalendar=Array.isArray(calendar)&&calendar.length===daysInYear;
  // One visible set. Never look for a private image unless a distinct
  // public caption + exact embedded asset passed the renderer's rights gate.
  const approved=share?.meme?.cleared===true?share.meme:null;
  const image=approved && approved.template &&
    document.querySelector('.template-'+CSS.escape(approved.template)+' .meme-photo');
  const meme=image&&(image.src.startsWith('data:image/jpeg;base64,') ||
    approved.template==='signal_spin'&&image.src.startsWith('data:image/svg+xml;base64,'))?image:null;
  const activeDays=share?.metrics?.find(r=>r.metric_id==='active_days' && /^[0-9]+$/.test(r.value) &&
    Number(r.value)>0 && Number(r.value)<=daysInYear);
  // Three measured posters, three different questions. Means are arithmetic
  // on two reviewed operands only; a missing operand never becomes zero.
  const allowed=share?.metrics||[];
  const value=id=>allowed.find(r=>r.metric_id===id&&/^[1-9][0-9]*$/.test(r.value));
  const prompts=value('prompts'),sessions=value('sessions');
  const mean=(den,label)=>prompts&&den?
    [{label,value:(Math.floor((20*Number(prompts.value)+Number(den.value))/(2*Number(den.value)))/10).toFixed(1)}]:[];
  const summary=allowed.filter(r=>!['sessions','active_days'].includes(r.metric_id));
  if(summary.length<3)summary.push(...mean(activeDays,'Messages / active day'));
  const term=sessions?[sessions,...mean(sessions,'Messages / session')]:[];
  // Both counts refer to the same approved set of conversations with a user message.
  const follow=prompts&&sessions&&Number(prompts.value)>Number(sessions.value)?
    Number(prompts.value)-Number(sessions.value):null;
  if(sessions&&activeDays)term.push({label:'Sessions / active day',value:(Number(sessions.value)/Number(activeDays.value)).toFixed(1)});
  const echo=share?.echo;
  if(emblem && signal?.class_name)add('class','Archetype','Архетип',{});
  if(meme || echo)add('meme','Meme','Мем',meme?approved:{});
  if(validCalendar || activeDays)add('grid','Calendar','Календарь',{});
  if(share)add('summary','Summary','Итог',{...share,metrics:summary.slice(0,4)});
  function reviewedDiff(){return Number.isSafeInteger(added)||Number.isSafeInteger(removed)}
  
  const canFlipMeme=Boolean(meme && echo);
  const ECHO_LIST=[
    ['buttons','TWO BUTTONS'],['puppet','SIDE EYE'],['drake','NO / YES'],
    ['charlie','THEORY BOARD'],['fine','ALL GOOD'],['harold','BRAVE SMILE'],
    ['dont_touch','PROD IS LIVE'],['three_am','3 AM FIX'],['refactor','TIDY UP'],
    ['new_chat','AMNESIA'],['automate','AUTOMATION'],['mystery_fix','MAGIC']
  ];
  const studioCat=(()=>{try{return JSON.parse($('studioCatalog')?.textContent||'{}')}catch{return {}}})();
  const archCatalog=Array.isArray(studioCat.archetypes)?studioCat.archetypes:[];
  const archStickers=studioCat.stickers && typeof studioCat.stickers==='object'?studioCat.stickers:{};
  const shapeImgs={};
  if(studioCat.shapes && typeof studioCat.shapes==='object'){
    for(const [k,uri] of Object.entries(studioCat.shapes)){
      if(typeof uri==='string' && uri.startsWith('data:image/webp;base64,')){
        const im=new Image();im.src=uri;im.addEventListener('load',()=>{if(posters[variant]?.id==='class')drawPreview()},{once:true});
        shapeImgs[k]=im;
      }
    }
  }
  let variant=0,front,xButton,flipBtn,memeSide=meme&&!(echo&&data.comicFirst)?'real':'echo';
  let archIdx=-1,echoIdx=-1,tweakBox,tweakTrigger,tweakBar,tweakLabel,tweakReset;
  const tweakOpen={class:false,meme:false};
  // The switcher reuses the full-size chapter plate for the original selection.
  // Other mechanisms are plotted at the print pose, not sampled from a live scene.
  // Keep one scratch canvas, not twelve decoded 960px surfaces.
  let printWire,printId;
  function wireStill(id){
    if(id!==printId){
      if(!printWire)printWire=document.createElement('canvas');
      printWire.width=printWire.height=960;
      paintCrest(printWire,id,'opal',1.35);
      printId=id;
    }
    return printWire;
  }
  const activeArch=()=>{
    if(archIdx>=0 && archCatalog[archIdx]){
      const item=archCatalog[archIdx];
      const img=item.en===signal?.archetype?emblem:
        item.wire?wireStill(item.art):shapeImgs[item.art||item.shape]||emblem;
      return {name:item.en,display:ru?item.ru:item.en,img,wire:item.wire,custom:true};
    }
    const base=signal?.archetype||signal?.class_name||'';
    return {name:base,display:base,img:emblem,wire:emblem?.parentElement.hasAttribute('data-kinetic'),custom:false};
  };
  const activeEcho=()=>echoIdx>=0&&ECHO_LIST[echoIdx]?ECHO_LIST[echoIdx][0]:echo;
  const preview=$('shareCanvas'),wings=[],choices=[];
  const offset=n=>(n+posters.length)%posters.length;
  const ink='#0b102b',paper='#fff8e9',mint='#84ffd0',blue='#2444de',red='#ff593f';
  const display='Unbounded,Golos,sans-serif',sans='Golos,sans-serif',mono='Consolas,monospace';
  const tau=Math.PI*2;
  const pretty=v=>String(v).replace(/\B(?=(\d{3})+(?!\d))/g,',');
  const reviewedInt=v=>Number.isSafeInteger(v)&&v>=0;
  // Every ratio gets a native composition. Wings are low-resolution draws of the same art.
  function draw(canvas,fmt,index,scale=1){
    const {id,info}=posters[index],rows=info.metrics||[];
    const [w,h]=dim[fmt], wide=fmt==='16:9', tall=fmt==='9:16';
    canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale);
    const c=canvas.getContext('2d',{alpha:true,willReadFrequently:true});
    c.scale(canvas.width/w,canvas.height/h);
    c.textBaseline='middle';
    function rect(x,y,a,b,color,r=0){
      c.fillStyle=color;
      if(r){c.beginPath();c.roundRect(x,y,a,b,r);c.fill()}else c.fillRect(x,y,a,b);
    }
    function line(x,y,a,b,color,k=2,dash=[]){
      c.save();c.beginPath();c.moveTo(x,y);c.lineTo(a,b);c.strokeStyle=color;
      c.lineWidth=k;c.setLineDash(dash);c.stroke();c.restore();
    }
    function grad(x,y,a,b,colors){
      const g=c.createLinearGradient(x,y,a,b);
      colors.forEach((v,j)=>g.addColorStop(j/(colors.length-1),v));return g;
    }
    function text(t,x,y,size,color,weight=700,face=sans,align='left',max=w){
      c.font=weight+' '+size+'px '+face;c.textAlign=align;c.fillStyle=color;
      c.fillText(String(t),x,y,max);
    }
    // Preserve all text; shrink by measured word widths and wrap before laying out lines.
    function block(t,x,y,width,height,size,color,weight=750,face=sans,align='left'){
      if(!t)return;
      let lines,lh;
      for(;;size-=2){
        c.font=weight+' '+size+'px '+face;lines=[];let current='',long=false;
        for(const word of String(t).trim().split(/\s+/)){
          const joined=current?current+' '+word:word;
          if(current && c.measureText(joined).width>width){lines.push(current);current=word}
          else current=joined;
          long=long||c.measureText(word).width>width;
        }
        lines.push(current);lh=size*1.08;
        if(!long && lh*lines.length<=height || size<=14)break;
      }
      lh=Math.min(lh,height/lines.length);
      lines.forEach((l,j)=>text(l,x,y+lh*(j-(lines.length-1)/2),size,color,weight,face,align,width));
    }
    function sparkle(x,y,r,color){
      c.save();c.translate(x,y);c.beginPath();c.moveTo(0,-r);
      for(let j=0;j<4;j++){c.quadraticCurveTo(0,0,r,0);c.rotate(Math.PI/2)}
      c.fillStyle=color;c.fill();c.restore();
    }
    function dots(x,y,rw,rh,color,gap=28,r=2.1){
      c.save();c.fillStyle=color;
      for(let yy=y+gap/2;yy<y+rh;yy+=gap){
        for(let xx=x+gap/2;xx<x+rw;xx+=gap){
          c.beginPath();c.arc(xx,yy,r,0,tau);c.fill();
        }
      }
      c.restore();
    }
    function pill(label,cx,cy,bg,fg,angle=0,size=26,maxW=w-110,padX=24,padY=13){
      c.save();c.font='800 '+size+'px '+sans;
      const tw=Math.min(maxW-padX*2,c.measureText(String(label)).width);
      const pw=tw+padX*2,ph=size+padY*2;
      c.translate(cx,cy);if(angle)c.rotate(angle*Math.PI/180);
      c.shadowColor='#00000038';c.shadowBlur=16;c.shadowOffsetY=6;
      rect(-pw/2,-ph/2,pw,ph,bg,ph/2);
      c.shadowColor='transparent';
      text(label,0,1,size,fg,800,sans,'center',tw+4);
      c.restore();
      return pw;
    }
    function signalRibbon(x,y,angleDeg,bandH,colors,blend='screen'){
      c.save();c.translate(x,y);c.rotate(angleDeg*Math.PI/180);
      c.globalCompositeOperation=blend;
      const len=Math.hypot(w,h)*1.6;
      const g=c.createLinearGradient(0,-bandH/2,0,bandH/2);
      colors.forEach(([stop,col])=>g.addColorStop(stop,col));
      c.fillStyle=g;c.fillRect(-len/2,-bandH/2,len,bandH);
      c.restore();
    }
    function contourArcs(cx,cy,maxR,color,count=20){
      c.save();c.strokeStyle=color;c.lineWidth=1.7;
      for(let i=1;i<=count;i++){
        const f=i/count;
        c.globalAlpha=Math.sin(f*Math.PI)*.9;
        c.beginPath();c.ellipse(cx,cy,maxR*f*.78,maxR*f*1.08,0,0,tau);c.stroke();
      }
      c.restore();
    }
    function diagHatch(cx,cy,maxR,color,angleDeg=123,gap=19){
      c.save();
      c.beginPath();c.arc(cx,cy,maxR,0,tau);c.clip();
      c.translate(cx,cy);c.rotate(angleDeg*Math.PI/180);
      c.strokeStyle=color;c.lineWidth=1.8;
      for(let x=-maxR;x<=maxR;x+=gap){
        c.globalAlpha=Math.max(0,1-Math.abs(x)/maxR)*.85;
        c.beginPath();c.moveTo(x,-maxR);c.lineTo(x,maxR);c.stroke();
      }
      c.restore();
    }
    function measureSticker(label,sh,maxW){
      const m=String(label).match(/^([0-9][0-9.,/%+]*)(\s+.+)$/);
      const padX=Math.round(sh*.42),gap=Math.round(sh*.2);
      const numSize=Math.round(sh*.46),txtSize=Math.round(sh*.39);
      if(m){
        c.font='900 '+numSize+'px '+display;const nw=c.measureText(m[1]).width;
        c.font='760 '+txtSize+'px '+sans;const tw=c.measureText(m[2].trim()).width;
        return {m,w:Math.min(maxW,Math.ceil(padX*2+nw+gap+tw)),h:sh,nw,padX,gap,numSize,txtSize};
      }
      const sTxt=Math.round(sh*.40),iconW=Math.round(sh*.42);
      c.font='800 '+sTxt+'px '+sans;const tw=c.measureText(String(label)).width;
      return {m:null,w:Math.min(maxW,Math.ceil(padX*2+iconW+tw)),h:sh,nw:iconW,padX,gap:Math.round(sh*.14),numSize:Math.round(sh*.38),txtSize:sTxt};
    }
    function drawSticker(spec,label,cx,cy,angle,bg,fg,accent,border,shadow){
      const {m,w:sw,h:sh,nw,padX,gap,numSize,txtSize}=spec,r=sh*.46;
      c.save();c.translate(cx,cy);if(angle)c.rotate(angle*Math.PI/180);
      if(shadow)rect(-sw/2+4,-sh/2+6,sw,sh,shadow,r);
      rect(-sw/2,-sh/2,sw,sh,bg,r);
      if(border){
        c.strokeStyle=border;c.lineWidth=2.3;
        c.beginPath();c.roundRect(-sw/2,-sh/2,sw,sh,r);c.stroke();
      }
      const left=-sw/2+padX,avail=sw-padX*2;
      if(m){
        const nMax=Math.min(nw+2,avail*.44);
        text(m[1],left,1,numSize,accent,900,display,'left',nMax);
        text(m[2].trim(),left+nMax+gap,1,txtSize,fg,760,sans,'left',Math.max(20,avail-nMax-gap));
      }else{
        text('✦',left,1,numSize,accent,900,sans,'left');
        text(label,left+nw,1,txtSize,fg,800,sans,'left',Math.max(20,avail-nw));
      }
      c.restore();
    }
    function stickerCluster(items,cx,topY,maxW,sh,skins,align='center'){
      if(!items.length)return;
      const specs=items.map(lbl=>measureSticker(lbl,sh,maxW));
      const gapX=18,gapY=Math.round(sh*.30);
      const angles=[-2.0,1.7,-1.3];
      if(items.length>=2 && specs[0].w+gapX+specs[1].w<=maxW){
        const rowW=specs[0].w+gapX+specs[1].w;
        const startX=align==='left'?cx-maxW/2:cx-rowW/2;
        const y0=topY+sh/2;
        const [bg0,fg0,acc0,bd0,sh0]=skins[0];
        const [bg1,fg1,acc1,bd1,sh1]=skins[1%skins.length];
        drawSticker(specs[0],items[0],startX+specs[0].w/2,y0,-2.1,bg0,fg0,acc0,bd0,sh0);
        drawSticker(specs[1],items[1],startX+specs[0].w+gapX+specs[1].w/2,y0+4,2.0,bg1,fg1,acc1,bd1,sh1);
        if(items[2]){
          const [bg2,fg2,acc2,bd2,sh2]=skins[2%skins.length];
          const x2=align==='left'?cx-maxW/2+specs[2].w/2+12:cx;
          drawSticker(specs[2],items[2],x2,y0+sh+gapY+6,-1.1,bg2,fg2,acc2,bd2,sh2);
        }
      }else{
        const shifts=align==='left'?[0,18,6]:[-18,22,-8];
        items.forEach((lbl,j)=>{
          const sp=specs[j],[bg,fg,acc,bd,shd]=skins[j%skins.length];
          const x=align==='left'?cx-maxW/2+sp.w/2+shifts[j%3]:cx+shifts[j%3];
          const y=topY+sh/2+j*(sh+gapY);
          drawSticker(sp,lbl,x,y,angles[j%3],bg,fg,acc,bd,shd);
        });
      }
    }
    function statTray(items,x,y,rw,rh,bg,valCol,lblCol,divCol){
      if(!items.length)return;
      c.save();c.shadowColor='#00000030';c.shadowBlur=22;c.shadowOffsetY=8;
      rect(x,y,rw,rh,bg,28);c.restore();
      const cw=rw/items.length;
      items.forEach((it,j)=>{
        const mx=x+cw*(j+.5);
        if(j&&divCol)line(x+cw*j,y+rh*.22,x+cw*j,y+rh*.78,divCol,2);
        text(pretty(it.value),mx,y+rh*.39,Math.min(tall?62:wide?48:54,cw*.32),valCol,900,display,'center',cw-26);
        text(String(it.label).toUpperCase(),mx,y+rh*.74,Math.min(tall?24:wide?18:20,cw*.11),lblCol,750,sans,'center',cw-22);
      });
    }
    function logo(x,y,size,color,accent){
      c.save();c.translate(x,y);c.rotate(-.083);
      const full='WRAIPPED.',unit=size*.45;
      c.letterSpacing=-size*.045+'px';
      text(year,0,-.17*size,size,color,900,display,'center');
      c.letterSpacing=-unit*.045+'px';c.font='900 '+unit+'px '+display;
      const left=-c.measureText(full).width/2;
      for(const [chunk,prefix,tone] of [['WR','',color],['AI','WR',accent],['PPED.','WRAI',color]])
        text(chunk,left+c.measureText(prefix).width,.42*size,unit,tone,900,display);
      c.restore();
    }
    function footer(color,credit=color,pad=40){
      text('github.com/omdecku/wraipped',w-pad,h-37,wide?22:24,credit,600,sans,'right',w*.43);
    }
    function list(items,x,y,width,height,fg,value,rule,face=sans,lead='',dotted=false){
      const step=height/Math.max(1,items.length);
      items.forEach((r,j)=>{
        const top=y+step*j,mid=top+step/2;
        if(rule)line(x,top,x+width,top,rule,2,dotted?[12,10]:[]);
        const val=pretty(r.value),labelWidth=width*(val.length>9?.54:.62);
        if(lead)text(lead,x,mid,32,value,700,mono);
        block(r.label,x+(lead?43:0),mid,labelWidth-(lead?50:0),step*.84,
          Math.min(tall?56:44,step*.5),fg,face===mono?500:650,face);
        text(val,x+width,mid,Math.min(tall?90:72,step*.54),value,850,
          face===mono?mono:sans,'right',width-labelWidth-16);
      });
    }
    // The foil belongs to the paper. No tier tints, masks or filters on the artwork.
    function classPoster(){
      const tier=signal.rarity, tiers={
        original:['#10233c','#a0dfff','#fffbed','#b4d1f6',1],
        rare:['#073e48','#52fcd7','#fcff9c','#b5ffe1',2],
        epic:['#251358','#ff9bcc','#fffaaf','#d8baff',3],
        legendary:['#391220','#ff8144','#fff9b8','#ffcf61',4]
      };
      const [bg,hot,light,trim,n]=tiers[tier]||tiers.original;
      const trayItems=[
        sessions?{label:'Sessions',value:sessions.value}:null,
        prompts?{label:'Prompts',value:prompts.value}:null,
        activeDays?{label:'Active days',value:activeDays.value}:null
      ].filter(Boolean);
      const hasTray=trayItems.length>=2;
      const cx=wide?365:w/2,cy=wide?485:tall?560:395;
      rect(0,0,w,h,bg);
      const band=Math.min(w,h)*.38;
      signalRibbon(w*.12,h*.08,-22,band,[[0,hot+'00'],[.28,hot+'44'],[.52,light+'52'],[.74,trim+'2e'],[1,bg+'00']]);
      signalRibbon(w*.88,h*.92,-24,band,[[0,trim+'00'],[.30,hot+'3e'],[.54,trim+'46'],[.78,light+'28'],[1,bg+'00']]);
      contourArcs(w*1.04,-h*.04,Math.min(w,h)*.58,trim+'2a',20);
      // Soft diffraction at the edges. Static pixels in every downloaded PNG.
      for(let j=0;j<n;j++){
        c.save();c.translate(w*(.86-.08*j),h*(.04+j*.012));c.rotate(-.43);
        const sheen=grad(0,-91,0,90,[hot+'00',hot+'16',trim+'32',light+'19',trim+'00']);
        rect(-w,-91,w*2,181,sheen);c.restore();
      }
      // A soft negative fill shields the object from the wide foil streak.
      const flash=c.createRadialGradient(cx,cy,12,cx,cy,wide?646:866);
      flash.addColorStop(0,'#0e0627da');flash.addColorStop(.33,'#0e052595');
      flash.addColorStop(.6,'#11062a00');flash.addColorStop(1,bg+'00');
      rect(0,0,w,h,flash);
      logo(wide?176:tall?200:170,wide?86:tall?112:88,wide?88:tall?110:86,paper,hot);
      c.save();c.translate(cx,cy);
      const z=wide?1.54:tall?2.05:1.35;
      c.scale(z,z);
      const curArch=activeArch(), curImg=curArch.img;
      if(curImg && (curImg instanceof HTMLCanvasElement || (curImg.complete && curImg.naturalWidth))){
        c.save();c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';
        const radius=curArch.wire?205:195;
        c.shadowColor=curArch.wire?'#13072996':'#08041f70';c.shadowBlur=18*scale;c.shadowOffsetY=11*scale;
        c.drawImage(curImg,-radius,-radius,2*radius,2*radius);c.restore();
      }
      c.save();
      c.shadowColor=hot+'99';c.shadowBlur=14*scale;
      const flarePts=wide
        ? [[214,-120],[-204,78],[160,170],[-162,-152]]
        : [[214,-122],[-214,78],[160,174],[-170,-158]];
      flarePts.slice(0,n).forEach(([x,y],j)=>{
        sparkle(x,y,36*(1-.16*j),light);
      });
      c.restore();
      c.restore();
      const tx=wide?1148:w/2,tw=wide?760:w-96,more=facts.length>0;
      const tierLabel=('✦'.repeat(n)+' '+(tier||'original').toUpperCase());
      const rSize=wide?25:tall?30:25,rPad=wide?50:44;
      c.font='900 '+rSize+'px '+display;
      const badgeW=Math.min(w*.34,c.measureText(tierLabel).width+48),badgeH=rSize*1.85;
      const rx=w-rPad-badgeW,ry=wide?66:tall?92:68;
      c.save();c.shadowColor='#00000044';c.shadowBlur=18;c.shadowOffsetY=6;
      rect(rx,ry-badgeH/2,badgeW,badgeH,grad(rx,0,rx+badgeW,0,[trim,light,hot]),badgeH/2);
      c.restore();
      text(tierLabel,rx+badgeW/2,ry+1,rSize,bg,900,display,'center',badgeW-26);
      const titleY=wide?232:tall?1112:742;
      const archName=curArch.name;
      block(archName.toUpperCase(),tx,titleY,tw,wide?180:tall?210:136,wide?84:tall?104:82,paper,900,display,'center');
      const customStickers=Array.isArray(archStickers[archName])&&archStickers[archName].length?archStickers[archName].slice(0,3):null;
      const pills=customStickers||(more?facts.slice(0,3):[
        !curArch.custom&&!signal.archetype&&({conductor:'Hands off the wheel. Full auto.',marathon:"Sleep is optional. Streaks aren't.",
          foundry:'Delegated to the whole squad.',switchboard:'Three agents. Zero loyalty.',
          workbench:'GUI is just a rumor.',metronome:'Locked in. Every single day.',
          translator:'Two languages. One flow.',relay:'Always keep a backup copilot.',
          automator:'The schedule has it covered.',archivist:'A skill for every occasion.',
          voltage:'Scroll wheel working overtime.',spark:'Warm-up complete.'})[signal.class_id],
        follow?pretty(follow)+' follow-up messages':null
      ].filter(Boolean));
      const tagH=wide?64:tall?76:62;
      const pTop=wide?392:tall?1318:874;
      const aSkins=[
        ['#110a2be8',paper,light,light+'88','#05031270'],
        [paper,bg,bg,light+'99','#05031266'],
        ['#1b1244e8',paper,hot,hot+'88','#05031270']
      ];
      stickerCluster(pills,tx,pTop,wide?740:w-112,tagH,aSkins,'center');
      if(hasTray){
        const trayH=wide?142:tall?174:132;
        const trayY=h-(wide?232:tall?272:208);
        const trayX=wide?768:48,trayW=wide?760:w-96;
        statTray(trayItems,trayX,trayY,trayW,trayH,'#0b0c1d9e',light,trim,trim+'36');
      }
      footer(paper,'#e1daef');
    }
    // Original pocket terminal. The comic is drawn from primitives, never from story images.
    function rover(cx,cy,extent,foil){
      c.save();c.translate(cx,cy);c.scale(extent/400,extent/400);
      const shell=foil?grad(-180,-124,205,170,['#fffef2','#88f7ec','#5685ff','#ff9ef6','#fef379']):mint;
      const night='#071034',eye=foil?'#fff484':mint;
      const p=(x,y,a,b,color)=>rect((x-10)*20,(y-10)*20,a*20,b*20,color);
      p(9,1,2,4,night);p(9.5,2,1,3,shell);p(8,0,4,2,night);p(8.5,.4,3,1.3,eye);
      p(3,4,14,12,night);p(2,5,16,10,night);p(1,8,18,4,night);
      p(2,8.5,16,2.9,shell);p(3,5,14,10,shell);p(4,4.7,12,10,shell);
      p(4,5,12,.55,'#ffffff');p(4,6,12,7,night);p(5,5.75,10,7.5,night);
      p(5,6.6,10,.3,'#334584');p(6,7.5,2,2,eye);p(12,7.5,2,2,eye);
      p(6,8.5,1.3,1.5,eye);p(12,8.5,1.3,1.5,eye);
      p(8,10.5,1,1,eye);p(11,10.5,1,1,eye);p(9,11.5,2,.75,eye);
      p(5,13.8,4,.5,night);p(13.45,13.8,1.5,.6,night);
      p(4,16,4,2,night);p(12,16,4,2,night);p(3,17,5,2,night);p(12,17,5,2,night);
      p(3.5,17.4,4,1,shell);p(12.5,17.4,4,1,shell);
      c.restore();
    }
    function rpgTerminal(){
      rect(0,0,w,h,grad(0,0,w,h,['#1a355a','#0d1328','#0a332b']));
      dots(0,0,w,h,'#84ffd018',32,2);
      const x=wide?49:42,y=wide?44:48,b=h-88,right=w-x;
      c.save();c.shadowColor='#00000055';c.shadowBlur=40;c.shadowOffsetY=16;
      rect(x,y,right-x,b-y,'#09101a',26);c.restore();
      rect(x,y,right-x,64,'#192838',26);rect(x,y+30,right-x,34,'#192838');
      [red,'#fbd461',mint].forEach((col,j)=>rect(x+27+35*j,y+21,20,20,col,10));
      text('wraipped — '+year,w/2,y+33,wide?24:27,'#bfd0e1',700,mono,'center');
      const archLabel=signal?.archetype||signal?.class_name;
      if(archLabel)text(archLabel,right-28,y+33,wide?20:22,mint,700,mono,'right',(right-x)*.34);
      const cx=wide?312:w/2,sz=wide?310:tall?380:236,cy=wide?456:tall?392:298;
      const shadow=c.createRadialGradient(cx,cy,0,cx,cy,sz*.78);
      shadow.addColorStop(0,'#1ed8ac48');shadow.addColorStop(1,'#0c323300');
      rect(cx-sz,cy-sz,sz*2,sz*2,shadow);
      rover(cx,cy,sz,false);
      for(const d of [-1,1]){
        sparkle(cx+d*sz*.61,cy-d*sz*.22,sz*.067,mint);
        sparkle(cx+d*sz*.51,cy+d*sz*.29,sz*.031,'#70a4ff');
      }
      const ax=wide?596:x+54,aw=right-ax-(wide?46:54),ay=wide?140:tall?624:448;
      const col='#a9ebfa',knownDiff=reviewedInt(added)||reviewedInt(removed);
      text('$ wraipped --year '+year,ax,ay+22,wide?36:tall?44:34,col,800,mono,'left',aw);
      line(ax,ay+54,ax+aw,ay+54,'#8bd9ed44',2);
      let head=ay+92;
      const kvRows=[
        sessions?['sessions',pretty(sessions.value),mint]:null,
        prompts?['prompts',pretty(prompts.value),'#ffdf7b']:null,
        reviewedInt(streakLength)&&streakLength>1?['best streak',streakLength+' days','#ff9bcc']:null
      ].filter(Boolean);
      const kvStep=wide?44:tall?56:42,kvSize=wide?27:tall?33:26;
      kvRows.forEach(([k,v,vc])=>{
        text(k,ax,head,kvSize,'#95acc4',600,mono);
        line(ax+aw*.36,head,ax+aw*.66,head,'#8bd9ed33',2,[5,7]);
        text(v,ax+aw,head,kvSize,vc,800,mono,'right',aw*.34);
        head+=kvStep;
      });
      head+=wide?14:tall?24:14;
      if(knownDiff){
        text('VERIFIED CODE EDITS',ax,head,wide?21:24,'#8aa2be',700,mono,'left',aw);
        const marks=[reviewedInt(added)?['+'+pretty(added),mint]:null,reviewedInt(removed)?['−'+pretty(removed),'#ff8fa3']:null].filter(Boolean);
        marks.forEach(([value,color],i)=>text(value,ax+i*aw/2,head+(tall?62:48),wide?46:tall?60:48,color,850,mono,'left',aw/2-9));
        head+=wide?116:tall?152:118;
      }
      if(tools.length){
        text('TOP TOOL CATEGORIES',ax,head,wide?21:24,'#8aa2be',700,mono);
        const top=Math.max(1,...tools.map(t=>t.value));
        const spacing=wide?60:tall?84:58;
        const maxBars=wide?18:19, labelW=aw*.26, valueW=aw*.23;
        tools.slice(0,4).forEach((entry,k)=>{
          const my=head+spacing*(k+1);
          const n=Math.max(1,Math.round(entry.value/top*maxBars));
          text(entry.label,ax,my,wide?30:tall?36:29,'#eaf6ff',750,mono,'left',labelW-10);
          const cub=aw-labelW-valueW-22;
          const barFont=Math.min(wide?30:34,cub/maxBars*1.48);
          text('█'.repeat(maxBars),ax+labelW,my,barFont,'#193342',500,mono,'left',cub);
          text('█'.repeat(n),ax+labelW,my,barFont,k?mint:'#d8ff64',500,mono,'left',cub*n/maxBars);
          text(pretty(entry.value),ax+aw,my,wide?28:34,'#d7f0e2',800,mono,'right',valueW);
        });
      }else{
        const remain=Math.max(86,b-head-92);
        list(rows.slice(0,4),ax,head,aw,remain,'#eaf6ff',mint,'#334458',mono,'>');
      }
      text('$ ▌',ax,b-42,27,mint,700,mono);
      for(let j=y+68;j<b-20;j+=7)rect(x+2,j,right-x-4,2,'#00000018');
      footer(mint,'#c4dbe5');
    }
    function terminal(){
      const voidBlue='#06162b';
      rect(0,0,w,h,grad(0,0,w,h,['#183871',voidBlue,'#092732']));
      const x=wide?57:47,y=wide?49:66,b=h-93;
      rect(x,y,w-2*x,b-y,'#071423',31);
      rect(x+1,y+1,w-2*x-2,66,'#172a46',31);rect(x,y+30,w-2*x,39,'#172a46');
      [red,'#fbd461',mint].forEach((col,j)=>rect(x+29+41*j,y+23,23,23,col,12));
      
      const cx=wide?372:w/2,ly=wide?262:tall?324:258;
      logo(cx,ly,wide?134:tall?151:107,paper,mint);
      const ry=wide?572:tall?696:504,sz=wide?329:tall?404:246;
      const g=c.createRadialGradient(cx,ry,0,cx,ry,sz*.82);g.addColorStop(0,'#1ed8ac36');g.addColorStop(1,'#0c323300');
      rect(cx-sz,ry-sz,sz*2,sz*2,g);
      rover(cx,ry,sz,false);
      for(const d of [-1,1]){sparkle(cx+d*sz*.61,ry-d*sz*.22,sz*.09,mint);sparkle(cx+d*sz*.51,ry+d*sz*.29,sz*.04,'#70a4ff')}
      const listX=wide?682:103,listW=w-listX-(wide?119:103),start=wide?188:tall?979:668;
      text('$ sessions',listX,start,wide?52:tall?66:48,'#a8c9ff',700,mono);
      text(pretty(rows[0].value),listX,start+(wide?158:tall?200:144),wide?215:tall?281:207,mint,900,display,'left',listW);
      const mark=start+(wide?306:tall?405:277);
      const detail=rows.slice(1,3);
      if(detail.length)list(detail,listX,mark,listW,b-mark-(tall?78:35),paper,'#a7fadd','#365475',mono);
      for(let j=y+70;j<b-23;j+=7)rect(x+2,j,w-2*x-4,2,'#0000001e');
      footer(mint,'#c4dbe5');
    }
    function yearGrid(){
      // Theme 2 Cobalt Blue (matching the SIGNAL skills slide) with luminous ribbons & diagonal lines.
      const bg='#283bd3',fg='#fffaf0',lime='#d9ff65',pink='#ff94c8',coral='#ff976e',soft='#c5ceff';
      rect(0,0,w,h,grad(0,0,w,h,['#2233c4',bg,'#1c2ab5']));
      const band=Math.min(w,h)*.40;
      signalRibbon(w*.12,h*.08,-22,band,[[0,'#7b5eff00'],[.22,'#b86bff82'],[.44,'#ff7be58c'],[.58,'#9beeff96'],[.76,'#5e76ff38'],[1,'#283bd300']]);
      signalRibbon(w*.88,h*.92,-25,band,[[0,'#6e56f500'],[.24,'#a868ff76'],[.46,'#ff82e088'],[.60,'#8cf0ff8c'],[.78,'#566bff38'],[1,'#283bd300']]);
      diagHatch(w,h,Math.min(w,h)*.56,'#fffaf024',123,19);
      const px=wide?58:50;
      logo(px+(wide?112:tall?128:110),wide?68:tall?86:70,wide?68:tall?82:68,fg,lime);
      pill('CALENDAR',w-px-(wide?96:106),wide?68:tall?86:70,'#141e78',lime,-2,wide?22:24,240,22,10);
      line(px,wide?120:tall?146:122,w-px,wide?120:tall?146:122,'#fffaf044',2);
      const active=calendar.filter(n=>n>0).length;
      const pctYear=Math.round(100*active/daysInYear);
      const gx=wide?478:px, gy=wide?148:tall?492:418;
      const gw=w-gx-px, gh=h-gy-(wide?132:tall?160:136);
      const numY=wide?264:tall?266:232;
      // Subtle 3D offset echo behind the hero active-days number.
      const heroSize=wide?176:tall?206:166;
      text(String(active).padStart(2,'0'),px+10,numY+10,heroSize,'#141e78',900,display,'left',wide?390:360);
      text(String(active).padStart(2,'0'),px,numY,heroSize,lime,900,display,'left',wide?390:360);
      text('ACTIVE DAYS',px,numY+(wide?104:tall?124:98),wide?32:tall?40:32,fg,850,sans,'left',wide?390:400);
      const chips=[
        reviewedInt(streakLength)&&streakLength>1?streakLength+' days in a row':null,
        pctYear+'% of '+year,
        sessions&&activeDays?(Number(sessions.value)/Number(activeDays.value)).toFixed(1)+' sessions / day':null
      ].filter(Boolean);
      const cSkins=[
        ['#131c6ee8',fg,lime,lime+'88','#0c124f70'],
        [fg,'#141e78','#283bd3','#141e7855','#0c124f55'],
        ['#131c6ee8',fg,pink,pink+'88','#0c124f70']
      ];
      if(wide){
        stickerCluster(chips,px+195,436,390,60,cSkins,'left');
      }else{
        const sx=456,sw=w-px-sx;
        stickerCluster(chips,sx+sw/2,tall?188:156,sw,tall?68:58,cSkins,'left');
      }
      const months='JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(' ');
      const allMonths=[];
      let offset=0;
      for(let i=0;i<12;i++){
        const count=new Date(Date.UTC(+year,i+1,0)).getUTCDate();
        allMonths.push({i,offset,count,active:calendar.slice(offset,offset+count).some(v=>v>0)});
        offset+=count;
      }
      const shown=allMonths.filter(m=>m.active);
      const listM=shown.length?shown:allMonths;
      const mCount=listM.length;
      const cols=mCount<=2?mCount:mCount<=4?2:mCount<=6?(tall?2:3):mCount<=9?3:(wide?4:tall?3:4);
      const nrows=Math.ceil(mCount/cols), gap=wide?18:22;
      const mw=(gw-gap*(cols-1))/cols, mh=(gh-gap*(nrows-1))/nrows;
      const palette=['#233194','#4b5ce6','#8d9bff',pink,lime];
      const titleSize=Math.round(Math.min(tall?34:30,Math.max(22,mh*.1)));
      const headH=titleSize+24;
      listM.forEach((m,idx)=>{
        const x=gx+(idx%cols)*(mw+gap), y=gy+Math.floor(idx/cols)*(mh+gap);
        rect(x,y,mw,mh,'#141d6be6',16);
        c.save();c.strokeStyle='#b8c4ff2a';c.lineWidth=1.5;
        c.beginPath();c.roundRect(x,y,mw,mh,16);c.stroke();c.restore();
        text(months[m.i],x+16,y+headH*.52,titleSize,fg,800,mono);
        const d=new Date(Date.UTC(+year,m.i,1)), shift=(d.getUTCDay()+6)%7;
        const rowsNeeded=Math.ceil((shift+m.count)/7);
        const cell=Math.floor(Math.min((mw-28)/7,(mh-headH-18)/rowsNeeded));
        const cellGap=Math.max(4,Math.round(cell*.14)), rad=Math.min(8,Math.max(3,Math.round(cell*.18)));
        const gridH=rowsNeeded*cell, topPad=Math.round((mh-headH-gridH)/2);
        for(let j=0;j<m.count;j++){
          const col=(shift+j)%7,row=Math.floor((shift+j)/7), val=calendar[m.offset+j];
          const xx=x+Math.round((mw-cell*7)/2)+col*cell, yy=y+headH+topPad+row*cell;
          rect(xx,yy,cell-cellGap,cell-cellGap,palette[val]||palette[0],rad);
          if(reviewedInt(streakStart)&&reviewedInt(streakLength)&&m.offset+j>=streakStart&&m.offset+j<streakStart+streakLength){
            c.strokeStyle=fg;c.lineWidth=2.2;c.beginPath();c.roundRect(xx-1,yy-1,cell-cellGap+2,cell-cellGap+2,rad+1);c.stroke();
          }
        }
      });
      const ly=h-(wide?96:tall?108:94);
      text('Less',gx,ly,wide?20:22,soft,700,sans);
      palette.forEach((v,i)=>rect(gx+60+i*30,ly-10,21,21,v,4));
      text('More',gx+220,ly,wide?20:22,soft,700,sans);
      footer(fg,soft);
    }
    // Redraw the actual selected story beat. Only the canonical stencil travels:
    // neither source photos nor story strings, scene titles or captions are consulted.
    function echoPoster(){
      // Original minimal series: one lime/pink pair and the flat CRT for
      // every ID. Copy and drawings are local stencils, not story content.
      const code=activeEcho(), plum='#170e36',lime='#dfff69',pink='#ffb7d2',ice='#89f4e3';
      const [a,b]={
        buttons:['LOAD FASTER','CLICKS WORK'],
        puppet:['“I checked.”','“Check again.”'],
        drake:['One big rewrite','One small fix'],
        charlie:['Found the cause.','Found six more.'],
        fine:['The build is red.','Coffee is hot.'],
        harold:['All tests pass.','On my machine.'],
        dont_touch:['It works.','Nobody breathe.'],
        three_am:['Quick 5-min tweak.','Sun is coming up.'],
        refactor:['Small cleanup.','47 files changed.'],
        new_chat:['Remember our plan.','Hi! How can I help?'],
        automate:['5-min manual task.','4-hour script.'],
        mystery_fix:['No idea why it broke.','No idea why it works.'],
        signal_spin:['One last spin.','Another round.']
      }[code]||['“I checked.”','“Check again.”'];
      const tag=ECHO_LIST.find(row=>row[0]===code)?.[1]||'SPIN CYCLE';
      rect(0,0,w,h,grad(0,0,w,h,['#2a145c',plum,'#140a2e']));
      const band=Math.min(w,h)*.36;
      signalRibbon(w*.12,h*.07,-20,band,[[0,'#7352e900'],[.30,'#ff8cc64a'],[.55,'#ffc55644'],[.80,'#7352e928'],[1,'#170e3600']]);
      signalRibbon(w*.88,h*.94,-24,band,[[0,'#7352e900'],[.30,'#dfff6938'],[.55,'#ff8cc642'],[.82,'#7352e924'],[1,'#170e3600']]);
      contourArcs(w*1.04,-h*.04,Math.min(w,h)*.48,'#ffaed624',18);
      const px=wide?49:48,top=wide?136:tall?204:152,end=h-(tall?120:100),gutter=17;
      logo(px+(wide?116:tall?134:114),top*.5,wide?70:tall?84:70,paper,lime);
      pill(tag,w-px-(wide?120:132),top*.5,lime,plum,-2,wide?23:25,w*.42,22,10);
      const ww=(w-2*px-(wide?gutter:0))/(wide?2:1),hh=(end-top-(wide?0:gutter))/(wide?1:2);
      // A real font resize, not fillText's horizontal maxWidth squeeze.
      // Keep short one-liners like the reference and break only if needed.
      function headline(label,x,y,cap,limit,breakable=true){
        c.font='900 '+cap+'px '+display;
        let lines=[label];
        const words=label.split(' ');
        if(breakable&&words.length>2&&c.measureText(label).width>limit/.85){
          const options=words.slice(1).map((_,i)=>[words.slice(0,i+1).join(' '),words.slice(i+1).join(' ')]);
          const widest=pair=>Math.max(...pair.map(part=>c.measureText(part).width));
          lines=options.reduce((best,pair)=>widest(pair)<widest(best)?pair:best);
        }
        const measured=Math.max(...lines.map(part=>c.measureText(part).width));
        const size=Math.min(cap,cap*limit/Math.max(1,measured));
        c.textAlign='center';c.font='900 '+size+'px '+display;c.fillStyle=plum;
        lines.forEach((part,i)=>c.fillText(part,x,y+i*size*.99));
        return y+(lines.length-1)*size*.99+c.measureText(lines.at(-1)).actualBoundingBoxDescent;
      }
      function oval(x,y,rx,ry,col){
        c.beginPath();c.ellipse(x,y,rx,ry,0,0,tau);c.fillStyle=col;c.fill();
      }
      function swipe(points,width,color){
        c.beginPath();points.forEach(([x,y],j)=>j?c.lineTo(x,y):c.moveTo(x,y));
        c.strokeStyle=color;c.lineWidth=width;c.lineCap='round';c.lineJoin='round';c.stroke();
      }
      function key(x,y){
        oval(x,y+20,112,54,plum);oval(x,y+10,99,44,paper);
        oval(x,y+3,84,38,plum);rect(x-84,y-33,168,41,plum);
        oval(x,y-34,84,38,plum);rect(x-75,y-34,150,38,'#c53555');
        oval(x,y,75,31,'#c53555');oval(x,y-34,74,29,red);
        oval(x-19,y-46,34,7,'#ffc59c');
      }
      function mug(x,y,z){
        c.save();c.translate(x,y);c.scale(z,z);
        c.strokeStyle=plum;c.lineWidth=8;c.beginPath();c.arc(27,3,16,-1.25,1.25);c.stroke();
        rect(-29,-25,59,61,plum,12);rect(-22,-17,45,46,paper,8);
        rect(-22,-18,45,10,'#7d4323',4);
        swipe([[-10,-33],[-5,-45],[-10,-56]],5,plum);
        c.restore();
      }
      // Local space for both axes: each illustration uses a 500 × 260 safe
      // box centred below the speech line. Everything here is vector ink.
      function computer(tilt,pupil,worried,face='',leftArm=true){
        c.save();c.rotate(tilt);
        rect(-158,-100,316,222,plum,44);rect(-147,-90,294,195,paper,34);
        rect(-129,-76,258,146,plum,29);rect(-116,-65,232,123,'#143362',22);
        for(const x of [-55,55]){
          if(face==='happy'){
            swipe([[x-22,-7],[x-11,-23],[x,-28],[x+11,-23],[x+22,-7]],10,lime);
          }else if(face==='star'){
            sparkle(x,-12,40,lime);sparkle(x,-12,21,paper);
          }else if(face==='blank'){
            oval(x,-12,9,13,paper);
          }else{
            const r=face==='dawn'?5:face==='frozen'?9:16;
            oval(x,-17,31,34,paper);oval(x+pupil,-19,r,r+3,plum);
            if(r>9)oval(x+pupil-4,-23,5,5,paper);
            if(face==='dawn')swipe([[x-24,20],[x-4,25],[x+19,19]],5,pink);
            if(face==='side'){
              swipe([[x-25,-48],[x+21,-52]],7,plum);
            }else if(face==='puzzle'){
              const d=x>0?1:-1;
              swipe([[x-25,-54-d*6],[x+21,-52+d*5]],6,ice);
            }
          }
        }
        if(face==='frozen'){
          for(let y=-53;y<56;y+=11)rect(-109,y,218,3,'#89f4e34d');
          swipe([[-35,35],[-24,26],[-11,35],[0,26],[11,35],[24,26],[35,35]],6,paper);
          for(const d of [-1,1])rect(91*d-6,16,10,26,ice,2);
        }else if(face==='dawn')oval(0,37,9,10,pink);
        else if(face==='puzzle')swipe([[-26,31],[-6,37],[16,34],[28,22]],7,ice);
        else if(face==='blank')swipe([[-10,27],[0,32],[10,27]],5,ice);
        else if(face==='side')swipe([[-15,33],[16,30]],6,ice);
        else swipe([[-28,worried?40:27],[0,worried?25:40],[28,worried?40:27]],7,ice);
        rect(64,82,45,9,plum,4);
        if(worried){
          oval(163,-59,18,26,plum);oval(163,-60,12,20,'#4fc3ff');
          swipe([[158,-67],[164,-78]],5,paper);
          for(const d of (leftArm?[-1,1]:[1]))swipe([[d*165,-17],[d*190,-27],[d*211,-12]],9,plum);
        }
        c.restore();
      }
      function stamp(x,y,glow=false){
        c.save();c.translate(x,y);
        if(glow){
          c.shadowColor=lime;c.shadowBlur=22;
          for(let i=0;i<8;i++){swipe([[0,-46],[0,-55]],4,plum);c.rotate(tau/8)}
        }
        oval(0,0,42,42,plum);oval(0,0,35,35,lime);
        swipe([[-16,0],[-4,12],[18,-16]],9,plum);c.restore();
      }
      function gear(x,y,r,turn){
        c.save();c.translate(x,y);c.rotate(turn);c.scale(r/46,r/46);
        for(let i=0;i<8;i++){rect(-10,-47,20,19,plum,4);c.rotate(tau/8)}
        oval(0,0,37,37,plum);oval(0,0,27,27,ice);oval(0,0,18,18,plum);oval(0,0,8,8,paper);
        c.restore();
      }
      function folder(x,y,tilt,color){
        c.save();c.translate(x,y);c.rotate(tilt);
        rect(-46,-38,47,24,plum,7);rect(-46,-29,97,64,plum,9);
        rect(-39,-31,30,17,color,3);rect(-39,-22,82,50,color,4);
        rect(-33,-17,72,16,paper,3);rect(-44,-8,94,8,plum,4);rect(-30,8,29,6,plum,3);
        c.restore();
      }
      function panel(second){
        // A recognisable situation, not a reconstruction of private numbers.
        switch(code){
          case 'harold':
            computer(second ? .085 : -.072,second?10:0,second,second?'':'happy');
            if(second)sparkle(-186,-97,29,plum);
            break;
          case 'fine':
            if(second){
              c.save();c.translate(-31,0);computer(.085,10,false);c.restore();
              mug(164,51,1.45);
            }else{
              for(let k=-2;k<3;k++)sparkle(k*74,-21,135,red);
              computer(-.072,-10,false);sparkle(-186,-97,29,plum);
            }
            break;
          case 'dont_touch':
            computer(second?0:-.075,0,!!second,second?'frozen':'happy');
            if(second){
              for(const [x,y,z] of [[-194,-88,1],[-219,-54,.61],[205,-88,.64]]){
                c.save();c.translate(x,y);c.scale(z,z);c.beginPath();c.moveTo(0,-21);
                c.bezierCurveTo(3,-14,15,0,14,9);c.bezierCurveTo(12,27,-13,28,-14,9);
                c.quadraticCurveTo(-15,0,0,-21);c.fillStyle=ice;c.fill();
                c.strokeStyle=plum;c.lineWidth=5;c.stroke();c.restore();
              }
              for(const d of [-1,1])for(let i=0;i<2;i++)rect(d*(177+i*13)-3,19,6,39-i*10,plum,3);
            }else{
              stamp(153,45);sparkle(-190,-42,37,plum);sparkle(-214,6,15,plum);
            }
            break;
          case 'three_am':
            if(second){
              for(let i=0;i<11;i++){
                const a=(i+.5)*Math.PI/11;
                swipe([[Math.cos(a)*205,78-Math.sin(a)*160],[Math.cos(a)*246,78-Math.sin(a)*193]],7,plum);
              }
              oval(0,70,200,163,plum);oval(0,70,193,156,'#ffb13c');
              c.save();c.beginPath();c.rect(-220,72,440,180);c.clip();rect(-220,72,440,200,pink);c.restore();
              for(let k=0;k<3;k++)rect(-242+k*28,70+k*16,484-k*56,7,plum,4);
              c.save();c.translate(0,37);c.scale(.79,.79);computer(.05,0,false,'dawn');c.restore();
            }else{
              c.save();c.translate(-172,-56);c.rotate(-.53);c.beginPath();
              c.arc(0,0,58,-1.05,1.05,true);c.bezierCurveTo(-24,28,-25,-26,29,-50);
              c.closePath();c.fillStyle=plum;c.fill();c.restore();
              for(const [x,y,r] of [[-213,43,18],[-159,-62,19],[186,-73,28],[223,-45,12],[193,5,15]])sparkle(x,y,r,plum);
              c.save();c.translate(21,8);computer(-.04,-8,false);c.restore();
            }
            break;
          case 'refactor':
            if(!second){
              computer(-.045,-8,false);sparkle(-181,-56,52,plum);sparkle(-181,-56,30,paper);
              break;
            }
            for(const d of [-1,1])for(let k=0;k<2;k++)
              folder(d*(146+k*16),-73+57*k,d*(.13+.14*k),[ice,paper][k]);
            c.save();c.scale(.91,.91);computer(.12,12,true);c.restore();
            folder(-181,64,-.18,lime);folder(179,68,.22,ice);
            break;
          case 'new_chat':
            if(second){
              computer(0,0,false,'blank');
              for(let i=0;i<3;i++)oval(178+i*20,-69,5,5,plum);
              break;
            }
            c.save();c.translate(-45,34);c.scale(.8,.8);computer(-.06,9,false);c.restore();
            oval(46,-8,7,7,paper);oval(56,-20,11,11,plum);oval(56,-20,6,6,paper);
            for(const col of [plum,paper]){
              const inset=col===plum?0:6;
              for(const [x,y,r] of [[28,-66,40],[78,-79,45],[135,-72,45],[184,-67,38],[108,-57,41]])
                oval(x,y,r-inset,r-inset,col);
            }
            for(let k=0;k<2;k++){
              const y=-86+34*k;
              swipe([[36,-69],[64,y],[117,y],[159,-69],[182,-69]],5,plum);
              for(const x of [64,117]){rect(x-9,y-9,18,18,plum,4);rect(x-5,y-5,10,10,k?pink:ice,3)}
            }
            for(const x of [33,182]){oval(x,-69,12,12,plum);oval(x,-69,6,6,lime)}
            break;
          case 'automate':
            if(!second){
              computer(-.04,13,false);
              oval(191,-26,42,42,plum);oval(191,-26,34,34,paper);
              rect(180,-82,22,12,plum,3);swipe([[191,-47],[191,-26],[206,-19]],7,plum);
              break;
            }
            for(const d of [-1,1]){
              const x=d*175;
              swipe([[x,-108],[x-d*16,-76],[x+d*25,-84],[x+d*7,-44]],14,plum);
              swipe([[x,-108],[x-d*16,-76],[x+d*25,-84],[x+d*7,-44]],6,lime);
            }
            computer(.045,0,false,'star');
            gear(-193,31,53,.13);gear(-119,90,44,-.2);gear(179,66,61,-.3);gear(214,-5,29,.26);
            break;
          case 'mystery_fix':
            computer(.055,-8,false,'puzzle');
            if(second){
              stamp(-181,-49,true);sparkle(190,-78,46,plum);sparkle(190,-78,25,lime);sparkle(216,-14,15,plum);
            }else{
              for(const [x,y,r,a] of [[-192,-57,98,-.21],[184,-49,84,.2],[216,9,49,.35]]){
                c.save();c.translate(x,y);c.rotate(a);text('?',0,0,r,plum,900,display,'center');c.restore();
              }
            }
            break;
          case 'drake': {
            // Fixed optically aligned vectors. At the narrowest composition,
            // both marks clear the panel edge and the cream case.
            c.save();c.translate(24,0);
            computer(second ? .085 : -.072,second?10:-10,!second,'',false);
            c.restore();
            const mx=-210,my=-8,weight=15;
            if(second){
              swipe([[mx-28,my+1],[mx-8,my+22],[mx+31,my-26]],weight,'#116a42');
            }else{
              swipe([[mx-24,my-24],[mx+24,my+24]],weight,'#c92c47');
              swipe([[mx+24,my-24],[mx-24,my+24]],weight,'#c92c47');
            }
            break;
          }
          default:
            computer(second ? .085 : -.072,code==='puppet'?(second?15:-15):second?10:-10,
              code==='buttons',code==='puppet'&&second?'side':'');
            sparkle(-186,-97,29,plum);
        }
      }
      for(let j=0;j<2;j++){
        const x=px+(wide?j*(ww+gutter):0),y=top+(wide?0:j*(hh+gutter));
        c.save();c.translate(x,y);
        rect(0,0,ww,hh,j?pink:lime,29);c.beginPath();c.roundRect(0,0,ww,hh,29);c.clip();
        for(let i=0;i<32;i++){
          const angle=i*tau/32;c.beginPath();c.moveTo(ww*.5,hh*.55);
          for(const q of [angle,angle+.082])c.lineTo(ww*(.5+1.55*Math.cos(q)),hh*(.55+1.55*Math.sin(q)));
          c.fillStyle='#280b240a';c.fill();
        }
        if(code==='buttons'&&!j){
          const size=Math.min(ww*.057,hh*.094);
          headline(a,ww*.265,hh*.22,size,ww*.437,false);
          headline(b,ww*.735,hh*.22,size,ww*.443,false);
          c.translate(ww*.5,hh*.575);
          const z=Math.min(ww/660,hh/345);c.scale(z,z);key(-155,0);key(155,0);
          // The cursor is still exactly between the two red keys.
          c.beginPath();for(const [i,[tx,ty]]of [[-7,37],[-2,119],[18,102],[37,136],[56,125],[36,92],[65,87]].entries())i?c.lineTo(tx,ty):c.moveTo(tx,ty);
          c.closePath();c.fillStyle=paper;c.fill();c.strokeStyle=plum;c.lineWidth=7;c.stroke();
        }else{
          const words=code==='buttons'?'PICK ONE.':j?b:a;
          const below=headline(words,ww*.5,hh*.16,Math.min(ww*.086,hh*.132),ww*.91);
          const upper=code==='fine'&&!j?159:132, lower=146, artTop=below+12, artEnd=hh-12;
          const artWidth=code==='fine'&&!j?600:535;
          const z=Math.min(ww/artWidth,hh/390,(artEnd-artTop)/(upper+lower));
          const y=Math.min(artEnd-lower*z,Math.max(hh*.605,artTop+upper*z));
          c.translate(ww*.5,y);c.scale(z,z);
          if(code==='signal_spin'){
            rect(-111,-112,222,245,plum,26);rect(-100,-101,200,219,paper,15);rect(-83,-83,111,23,plum,5);
            oval(70,-72,13,13,red);oval(0,28,79,79,plum);oval(0,28,62,62,blue);sparkle(j?28:-28,j?3:55,30,paper);
            sparkle(j?-34:34,j?46:17,16,ice);
          }else if(code==='charlie'&&j){
              const pins=Array.from({length:6},(_,k)=>{
                const a=(k+.5)*tau/6;return [Math.cos(a)*172,Math.sin(a)*113];
              });
              pins.forEach(([x,y],k)=>swipe([[x,y],pins[(k+2)%6],[0,6]],5,'#ef5f51'));
              for(const [x,y] of pins){rect(x-25,y-15,50,30,paper,4);oval(x,y,6,6,red)}
          }else panel(j);
        }
        c.restore();
      }
      if(share?.sample===true)text('DEMO · SYNTHETIC DATA',px,h-37,wide?22:24,lime,800,sans);
      footer(paper,'#d4d4fd');
    }
    function calendarPrint(){
      // Dates below belong to the civil year, not a reconstruction of activity.
      // Calendar numbers show the civil year only. Weekend tint is fixed by ISO weekdays.
      const fg='#fffaf0',lime='#d9ff65',bg='#283bd3',mist='#c5ceff',pink='#ff94c8';
      const px=wide?62:58;
      rect(0,0,w,h,grad(0,0,w,h,['#2233c4',bg,'#1c2ab5']));
      const band=Math.min(w,h)*.40;
      signalRibbon(w*.12,h*.08,-22,band,[[0,'#7b5eff00'],[.22,'#b86bff82'],[.44,'#ff7be58c'],[.58,'#9beeff96'],[.76,'#5e76ff38'],[1,'#283bd300']]);
      signalRibbon(w*.88,h*.92,-25,band,[[0,'#6e56f500'],[.24,'#a868ff76'],[.46,'#ff82e088'],[.60,'#8cf0ff8c'],[.78,'#566bff38'],[1,'#283bd300']]);
      diagHatch(w,h,Math.min(w,h)*.56,'#fffaf024',123,19);
      const cx=wide?311:w/2,cy=wide?426:tall?405:297;
      const ray=wide?330:tall?395:276;
      c.save();c.translate(cx,cy);c.lineWidth=1.6;
      for(let j=0;j<23;j++){
        c.beginPath();c.ellipse(0,0,ray*(.73+j*.022),ray*(.27+j*.021),j*.024-.48,0,tau);
        c.strokeStyle='#fffaf020';c.stroke();
      }
      c.restore();
      const ascent=wide?120:tall?146:122;
      logo(px+(wide?112:tall?128:110),ascent*.56,wide?68:tall?82:68,fg,lime);
      pill('CALENDAR',w-px-(wide?96:106),ascent*.56,'#141e78',lime,-2,wide?22:24,240,22,10);
      line(px,ascent,w-px,ascent,'#fffaf050');
      text(pretty(activeDays.value),cx,cy-(wide?14:10),wide?206:tall?255:174,lime,900,display,'center',wide?498:720);
      text('ACTIVE DAYS',cx,cy+(wide?123:tall?146:101),wide?47:tall?66:46,fg,850,sans,'center');
      sparkle(cx-(wide?209:tall?305:246),cy-(wide?122:tall?142:97),wide?39:tall?50:34,pink);
      sparkle(cx+(wide?207:tall?310:236),cy-(wide?103:tall?142:81),wide?25:tall?35:23,lime);
      const cols=wide?4:3,rowCount=12/cols, x0=wide?613:px, y0=wide?148:tall?713:525;
      const gw=w-x0-px,gh=h-y0-(wide?102:tall?120:95);
      const gap=wide?21:34,mw=(gw-(cols-1)*gap)/cols,mh=gh/rowCount;
      const months='JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(' ');
      for(let i=0;i<12;i++){
        const mx=x0+(i%cols)*(mw+gap),my=y0+Math.floor(i/cols)*mh;
        const first=(new Date(Date.UTC(+year,i,1)).getUTCDay()+6)%7;
        const n=new Date(Date.UTC(+year,i+1,0)).getUTCDate();
        const size=Math.min(mw/7,mh*.127);
        const digits=Math.floor(Math.min(25,size*.82));
        text(months[i],mx,my+mh*.083,wide?22:tall?29:22,lime,800,mono);
        text(String(i+1).padStart(2,'0'),mx+mw,my+mh*.083,wide?20:tall?26:19,mist,700,mono,'right');
        line(mx,my+mh*.187,mx+mw,my+mh*.187,'#fffaf040',1.7);
        for(let day=0;day<n;day++){
          const idx=first+day,col=idx%7,row=Math.floor(idx/7);
          const x=mx+(col+.5)*mw/7,y=my+mh*.285+row*size;
          text(String(day+1),x,y,digits,col>=5?pink:fg,640,mono,'center',mw/7-1);
        }
      }
      const count=Number(activeDays.value),weeks=Math.floor(count/7),extra=count%7;
      if(weeks){
        const total=weeks+(weeks===1?' week':' weeks')+(extra?' + '+extra+(extra===1?' day':' days'):'')+' in all';
        text(total,cx,cy+(wide?211:tall?227:166),wide?37:tall?48:36,lime,750,sans,'center',wide?500:w-2*px);
      }
      footer(fg,mist);
    }
    // Summary is a typeset broadside on SIGNAL Theme 3 Coral-Orange.
    function broadside(){
      const coral='#ff976e',navy='#190f28',cobalt='#301179',lime='#e9ff6e';
      rect(0,0,w,h,grad(0,0,w,h,['#ff9268',coral,'#f57e56']));
      const band=Math.min(w,h)*.42;
      signalRibbon(w*.12,h*.08,-21,band,[[0,'#ff7aa800'],[.22,'#ff6fb070'],[.42,'#ffe46b94'],[.56,'#fff7d6aa'],[.74,'#ffb07c48'],[1,'#ff976e00']],'source-over');
      signalRibbon(w*.86,h*.92,-24,band,[[0,'#ff6b9800'],[.24,'#ff609878'],[.46,'#ffe26898'],[.60,'#fff5cf9c'],[.78,'#ff9b6e40'],[1,'#ff976e00']],'source-over');
      contourArcs(w*1.04,-h*.04,Math.min(w,h)*.62,'#190f2822',22);
      const x=wide?1160:w/2,y=wide?365:tall?870:586;
      const radius=wide?278:tall?375:266;
      c.save();c.translate(x,y);c.rotate(-.08);
      for(let i=0;i<60;i++){
        c.rotate(tau/60);
        const outer=radius*(1.04+.065*Math.cos(4*i*tau/60));
        line(0,-radius*.82,0,-outer,cobalt,i%5?2.45:6.5);
      }
      c.beginPath();c.arc(0,0,radius*.79,0,tau);c.fillStyle=navy;c.fill();
      text(pretty(prompts.value),0,-radius*.09,wide?104:tall?136:100,lime,900,display,'center',radius*1.41);
      text('MESSAGES',0,radius*.24,wide?40:tall?50:38,paper,850,sans,'center',radius*1.23);
      sparkle(-radius*.85,-radius*.63,46,navy);sparkle(radius*.97,radius*.22,34,paper);
      c.restore();
      const cx=wide?400:w/2,tw=wide?670:w-120;
      logo(cx,wide?148:tall?172:108,wide?128:tall?160:108,navy,cobalt);
      block(info.title,cx,wide?340:tall?378:244,tw,wide?170:tall?155:92,wide?76:tall?88:68,navy,900,display,'center');
      const more=rows.filter(q=>q.metric_id!=='prompts');
      const chips=[
        ...more.slice(0,2).map(({value,label})=>pretty(value)+' '+label.toLowerCase()),
        reviewedInt(streakLength)&&streakLength>1?streakLength+' days in a row':null,
        signal?.archetype||signal?.class_name||null
      ].filter(Boolean).slice(0,3);
      const sH=wide?62:tall?72:54;
      const sY=wide?486:tall?1348:910;
      const sSkins=[
        [navy,paper,lime,paper+'55','#190f2848'],
        [paper,navy,cobalt,navy+'55','#190f283c'],
        [cobalt,paper,lime,lime+'77','#190f2848']
      ];
      stickerCluster(chips,cx,sY,wide?660:w-112,sH,sSkins,'center');
      const trayItems=[
        sessions?{label:'Sessions',value:sessions.value}:null,
        activeDays?{label:'Active days',value:activeDays.value}:null,
        sessions&&prompts?{label:'Msgs / session',value:(Number(prompts.value)/Number(sessions.value)).toFixed(1)}:null
      ].filter(Boolean);
      if(trayItems.length>=2 && !wide){
        const trayH=tall?168:124,trayY=h-(tall?266:196);
        statTray(trayItems,48,trayY,w-96,trayH,navy,lime,paper+'cc',paper+'33');
      }else if(trayItems.length>=2 && wide){
        statTray(trayItems,792,h-194,756,126,navy,lime,paper+'cc',paper+'33');
      }
      footer(navy,'#382046');
    }
    function editorial(){
      const picture=id==='meme',bg=picture?ink:'#dbff56';
      const fg=picture?paper:ink,accent=picture?mint:'#2343bd';
      rect(0,0,w,h,bg);
      const cx=wide?386:w/2,tw=wide?641:w-148;
      logo(cx,wide?168:tall?224:153,wide?146:tall?199:150,fg,accent);
      sparkle(cx-(wide?276:tall?392:337),wide?152:tall?236:147,wide?39:54,accent);
      sparkle(cx+(wide?297:tall?391:319),wide?105:tall?149:114,wide?67:82,accent);
      const titleY=wide?425:tall?573:425,subY=wide?655:tall?793:604;
      block(info.title,cx,titleY,tw,wide?207:tall?245:205,wide?74:tall?110:84,fg,900,display,'center');
      block(info.subtitle,cx,subY,tw,wide?161:tall?154:113,wide?47:tall?62:46,accent,700,sans,'center');
      const x=wide?785:72,y=wide?94:tall?982:742,gw=w-x-72,gh=h-y-(wide?108:tall?145:99);
      if(picture){
        if(!meme.naturalWidth)return;
        const f=Math.min(gw/meme.naturalWidth,gh/meme.naturalHeight);
        const iw=meme.naturalWidth*f,ih=meme.naturalHeight*f;
        c.drawImage(meme,x+(gw-iw)/2,y+(gh-ih)/2,iw,ih);
      }else list(rows,x,y,gw,gh,fg,accent,fg);
      footer(fg,picture?'#d3d9ee':'#444454');
    }
    function trimBounds(img){
      const sw=img.naturalWidth,sh=img.naturalHeight;
      if(!sw||!sh)return [0,0,sw,sh];
      try{
        const tmp=node('canvas');
        const scale=Math.min(1,240/Math.max(sw,sh));
        const tw=Math.max(1,Math.round(sw*scale)),th=Math.max(1,Math.round(sh*scale));
        tmp.width=tw;tmp.height=th;
        const tc=tmp.getContext('2d',{willReadFrequently:true});
        tc.drawImage(img,0,0,tw,th);
        const px=tc.getImageData(0,0,tw,th).data;
        const rowWhite=y=>{
          let wCnt=0;
          for(let x=0;x<tw;x++){
            const o=(y*tw+x)*4;
            if(px[o]>238&&px[o+1]>238&&px[o+2]>238)wCnt++;
          }
          return wCnt/tw>.92;
        };
        const colWhite=(x,y0,y1)=>{
          let wCnt=0,tot=Math.max(1,y1-y0);
          for(let y=y0;y<y1;y++){
            const o=(y*tw+x)*4;
            if(px[o]>238&&px[o+1]>238&&px[o+2]>238)wCnt++;
          }
          return wCnt/tot>.92;
        };
        let top=0,bot=th-1,left=0,right=tw-1;
        while(top<bot&&rowWhite(top))top++;
        while(bot>top&&rowWhite(bot))bot--;
        while(left<right&&colWhite(left,top,bot+1))left++;
        while(right>left&&colWhite(right,top,bot+1))right--;
        const cw=right-left+1,ch=bot-top+1;
        if(cw>tw*.4&&ch>th*.3){
          return [Math.round(left/scale),Math.round(top/scale),Math.round(cw/scale),Math.round(ch/scale)];
        }
      }catch{}
      return [0,0,sw,sh];
    }
    function realMemePoster(){
      const plum='#170e36',lime='#dfff69',pink='#ffb7d2';
      rect(0,0,w,h,grad(0,0,w,h,['#2a145c',plum,'#140a2e']));
      const band=Math.min(w,h)*.36;
      signalRibbon(w*.12,h*.07,-20,band,[[0,'#7352e900'],[.30,'#ff8cc64a'],[.55,'#ffc55644'],[.80,'#7352e928'],[1,'#170e3600']]);
      signalRibbon(w*.88,h*.94,-24,band,[[0,'#7352e900'],[.30,'#dfff6938'],[.55,'#ff8cc642'],[.82,'#7352e924'],[1,'#170e3600']]);
      contourArcs(w*1.04,-h*.04,Math.min(w,h)*.48,'#ffaed624',18);
      const px=wide?54:48,top=wide?132:tall?196:146,end=h-(tall?116:96);
      logo(px+(wide?116:tall?134:114),top*.5,wide?70:tall?84:70,paper,lime);
      pill('MEME',w-px-(wide?88:96),top*.5,lime,plum,-2,wide?23:25,w*.32,22,10);
      line(px,top-6,w-px,top-6,'#fffaf036',2);
      const title=info.title||'',sub=info.subtitle||'';
      let fx,fy,fw,fh;
      if(wide){
        fx=px;fy=top+22;fw=w*.52;fh=end-fy-16;
      }else{
        fx=px;fy=top+(tall?40:26);fw=w-px*2;fh=tall?920:670;
      }
      let imgBottom=fy+fh;
      if(meme&&meme.naturalWidth){
        const [sx,sy,sw,sh]=trimBounds(meme);
        const r=Math.min(fw/sw,fh/sh);
        const iw=sw*r,ih=sh*r;
        const ix=fx+(fw-iw)/2,iy=wide?fy+(fh-ih)/2:fy+(fh-ih)*.35;
        imgBottom=iy+ih;
        c.save();
        c.shadowColor='#08041c99';c.shadowBlur=36;c.shadowOffsetY=14;
        rect(ix,iy,iw,ih,plum,26);
        c.restore();
        c.save();
        c.beginPath();c.roundRect(ix,iy,iw,ih,26);c.clip();
        c.drawImage(meme,sx,sy,sw,sh,ix,iy,iw,ih);
        c.restore();
        c.save();
        c.beginPath();c.roundRect(ix,iy,iw,ih,26);
        c.strokeStyle='#fffaf044';c.lineWidth=3;c.stroke();
        c.restore();
      }
      if(wide){
        const tx=fx+fw+44,colW=w-tx-px;
        block(title,tx+colW/2,top+190,colW,250,58,paper,900,display,'center');
        block(sub,tx+colW/2,top+430,colW,210,36,pink,700,sans,'center');
      }else{
        const tw=w-px*2,avail=Math.max(160,end-imgBottom-24);
        const tH=avail*.56,sH=avail*.38;
        const tY=imgBottom+26+tH*.48,sY=imgBottom+26+tH+sH*.48;
        block(title,w/2,tY,tw,tH,tall?66:56,paper,900,display,'center');
        block(sub,w/2,sY,tw,sH,tall?38:33,pink,700,sans,'center');
      }
      footer(paper,'#d4d4fd');
    }
    if(id==='class') classPoster();
    else if(id==='terminal') (tools.length||reviewedDiff()?rpgTerminal:terminal)();
    else if(id==='grid') (validCalendar?yearGrid:calendarPrint)();
    else if(id==='meme') (meme&&memeSide==='real'?realMemePoster:echoPoster)();
    else if(id==='summary'&&prompts)broadside();
    else editorial();
  }
  function drawPreview(){
    if(!front)return;
    const [w,h]=dim[format];
    front.parentNode.style.setProperty('--studio-aspect',w/h);
    front.parentNode.dataset.ratio=format;
    draw(preview,format,variant);
    if(cards)preview.dataset.collectible=posters[variant].id;
    const title=posters[variant].label+' · '+format;
    preview.dataset.poster=posters[variant].id;
    preview.dataset.rarity=posters[variant].id==='class'?signal.rarity:'';
    preview.dataset.form=posters[variant].id==='class'?signal.class_id:'';
    preview.dataset.stencil=posters[variant].id==='meme'&&memeSide==='echo'&&activeEcho()?activeEcho():'';
    preview.dataset.side=posters[variant].id==='meme'?memeSide:'';
    if(tweakBox)renderTweak();
    if(flipBtn){
      const show=posters[variant].id==='meme'&&canFlipMeme;
      flipBtn.hidden=!show;
      if(show){
        const toComic=memeSide==='real';
        flipBtn.lastChild.textContent=ru?(toComic?'Перевернуть · комикс':'Перевернуть · реальный мем')
          :(toComic?'Flip · comic side':'Flip · real meme');
        flipBtn.setAttribute('aria-pressed',String(!toComic));
      }
    }
    preview.setAttribute('aria-label',title+(ru?'. Увеличить':'. Enlarge'));
    for(const wing of wings){
      const j=offset(variant+Number(wing.dataset.dir));
      draw(wing.firstChild,format,j,.28);
      wing.setAttribute('aria-label',posters[j].label);
    }
    for(const b of choices){
      const selected=b.dataset.poster?b.dataset.poster===posters[variant].id:b.dataset.format===format;
      b.classList.toggle('selected',selected);b.setAttribute('aria-pressed',String(selected));
    }
  }
  function change(n,fmt=format){
    const shift=n===variant?0:n>variant?1:-1;
    variant=offset(n);format=fmt;
    drawPreview();prepareX();
    if(typeof signalSound!=='undefined')signalSound.cue('scrub');
    if(!reducedMotion.matches && front.animate){
      front.getAnimations().forEach(a=>a.cancel());
      front.animate([{transform:'translateX('+(shift*19)+'%) rotateY('+(shift*-24)+'deg) scale(.91)'},{transform:'none'}],
        {duration:320,easing:'cubic-bezier(.15,.83,.3,1)'});
    }
  }
  function flipMeme(){
    if(!canFlipMeme||posters[variant].id!=='meme')return;
    const swap=()=>{memeSide=memeSide==='real'?'echo':'real';drawPreview();prepareX()};
    if(typeof signalSound!=='undefined')signalSound.cue('scrub');
    if(reducedMotion.matches||!front||!front.animate){swap();return}
    front.getAnimations().forEach(a=>a.cancel());
    const out=front.animate([{transform:'rotateY(0deg) scale(1)'},{transform:'rotateY(90deg) scale(.94)'}],
      {duration:145,easing:'ease-in'});
    out.onfinish=()=>{
      swap();
      front.animate([{transform:'rotateY(-90deg) scale(.94)'},{transform:'rotateY(0deg) scale(1)'}],
        {duration:185,easing:'cubic-bezier(.15,.83,.3,1)'});
    };
  }
  function renderTweak(){
    const id=posters[variant]?.id;
    const isClass=id==='class'&&archCatalog.length>1;
    const isMeme=id==='meme'&&Boolean(echo);
    tweakBox.hidden=!(isClass||isMeme);
    if(tweakBox.hidden)return;
    const open=isClass?tweakOpen.class:tweakOpen.meme;
    tweakTrigger.hidden=open;
    tweakBar.hidden=!open;
    if(!open){
      tweakTrigger.textContent=isClass?(ru?'Не похож на тебя?':'Don’t feel like you?')
        :(ru?'Хочешь другой мем?':'Try another meme?');
      return;
    }
    if(isClass){
      const cur=activeArch();
      const idx=archIdx>=0?archIdx+1:0;
      tweakLabel.textContent=cur.display+(idx?' · '+idx+'/'+archCatalog.length:'');
      tweakReset.title=archIdx>=0?(ru?'Вернуть мой архетип':'Reset to my archetype'):(ru?'Свернуть':'Close');
      tweakReset.textContent=archIdx>=0?(ru?'Сброс':'Reset'):'×';
    }else{
      const code=activeEcho();
      const pos=ECHO_LIST.findIndex(r=>r[0]===code);
      const label=pos>=0?ECHO_LIST[pos][1]:code.toUpperCase();
      tweakLabel.textContent=label+(pos>=0?' · '+(pos+1)+'/'+ECHO_LIST.length:'');
      tweakReset.title=echoIdx>=0?(ru?'Вернуть исходный мем':'Reset to original meme'):(ru?'Свернуть':'Close');
      tweakReset.textContent=echoIdx>=0?(ru?'Сброс':'Reset'):'×';
    }
  }
  function stepTweak(dir){
    const id=posters[variant]?.id;
    if(id==='class'&&archCatalog.length){
      if(archIdx<0){
        const curName=(signal?.archetype||signal?.class_name||'').toLowerCase();
        const found=archCatalog.findIndex(x=>x.en.toLowerCase()===curName||x.ru.toLowerCase()===curName);
        archIdx=((found>=0?found:0)+dir+archCatalog.length)%archCatalog.length;
      }else{
        archIdx=(archIdx+dir+archCatalog.length)%archCatalog.length;
      }
      drawPreview();prepareX();
      if(typeof signalSound!=='undefined')signalSound.cue('scrub');
    }else if(id==='meme'&&echo){
      if(memeSide==='real')memeSide='echo';
      if(echoIdx<0){
        const found=ECHO_LIST.findIndex(r=>r[0]===echo);
        echoIdx=((found>=0?found:0)+dir+ECHO_LIST.length)%ECHO_LIST.length;
      }else{
        echoIdx=(echoIdx+dir+ECHO_LIST.length)%ECHO_LIST.length;
      }
      drawPreview();prepareX();
      if(typeof signalSound!=='undefined')signalSound.cue('scrub');
    }
  }
  async function blob(fmt=format,index=variant){
    await posterFonts;
    if(posters[index].id==='class'){const im=activeArch().img;if(im&&im.decode)await im.decode().catch(()=>{})}
    if(meme&&posters[index].id==='meme'&&memeSide==='real')await meme.decode();
    const canvas=node('canvas');draw(canvas,fmt,index);
    return new Promise((ok,fail)=>canvas.toBlob(b=>b?ok(b):fail(Error('PNG')),'image/png'));
  }
  function download(bytes,fmt,index){
    const url=URL.createObjectURL(bytes),a=node('a');
    a.href=url;a.download='wraipped-'+year+'-'+posters[index].id+'-'+fmt.replace(':','x')+'.png';
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),20000);
  }
  async function save(){
    const fmt=format,index=variant;
    try{download(await blob(fmt,index),fmt,index);toast(S.saved)}catch{toast(S.fail)}
  }
  async function copy(){
    const caption=share.caption||'';
    try{await navigator.clipboard.writeText(caption);toast(S.copied)}
    catch{
      const a=node('textarea');a.value=caption;a.setAttribute('aria-label',S.caption);
      a.style.cssText='position:fixed;left:8px;bottom:90px;z-index:20;width:90%;height:100px';
      document.body.append(a);a.focus();a.select();
      try{if(document.execCommand('copy')){a.remove();toast(S.copied);return}}catch{}
      a.addEventListener('blur',()=>a.remove(),{once:true});
    }
  }
  const canCopy=()=>Boolean(window.ClipboardItem && navigator.clipboard?.write);
  const xFormat='16:9';
  let xCache=null;
  function prepareX(){
    if(!xButton||!canCopy()||(xCache?.index===variant&&xCache?.side===memeSide&&xCache?.arch===archIdx&&xCache?.echo===echoIdx))return;
    // Keep at most one prepared landscape PNG. A late render cannot replace a newer selection.
    const record=xCache={index:variant,side:memeSide,arch:archIdx,echo:echoIdx,bytes:null};
    xButton.disabled=true;
    blob(xFormat,variant).then(bytes=>{record.bytes=bytes},()=>{}).finally(()=>{
      if(xCache===record)xButton.disabled=false;
    });
  }
  function post(){
    const index=variant,bytes=xCache?.index===index && xCache?.side===memeSide && xCache?.arch===archIdx && xCache?.echo===echoIdx && xCache.bytes || blob(xFormat,index);
    let copied;
    try{if(canCopy())copied=navigator.clipboard.write([new ClipboardItem({'image/png':bytes})])}catch{}
    const link=node('a');link.href='https://x.com/intent/post?text='+encodeURIComponent(share.caption||'');
    link.target='_blank';link.rel='noopener noreferrer';document.body.append(link);link.click();link.remove();
    const fallback=()=>Promise.resolve(bytes).then(b=>{
      download(b,xFormat,index);toast(ru?'PNG скачан. Прикрепи его в X.':'PNG downloaded. Attach it in X.');
    }).catch(()=>toast(S.fail));
    if(copied)copied.then(()=>toast(ru?'PNG скопирован. Вставь его в X.':'PNG copied. Paste it into X.'),fallback);
    else fallback();
  }
  function copyImage(){
    const fail=()=>toast(ru?'Не удалось скопировать. Используй «Скачать PNG».':'Could not copy. Use Download PNG.');
    try{
      if(!canCopy())return fail();
      navigator.clipboard.write([new ClipboardItem({'image/png':blob()})])
        .then(()=>toast(ru?'Картинка скопирована':'Image copied'),fail);
    }catch{fail()}
  }
  function shareUI(){
    const target=$('shareControls');if(!target||!preview)return;
    if(!share){target.append(node('p','body',ru?'Нет одобренных данных для публикации.':'No approved public data.'));return}
    const visual=preview.parentElement,options=node('div','share-options');
    const dots=node('div','variant-dots'),formats=node('div','formats'),buttons=node('div','share-buttons');
    const mkLabel=t=>{const p=node('p','studio-label',t);p.setAttribute('aria-hidden','true');return p};
    const mkIcon=paths=>{
      const s=document.createElementNS('http://www.w3.org/2000/svg','svg');
      s.setAttribute('viewBox','0 0 20 20');s.setAttribute('aria-hidden','true');s.classList.add('studio-ico');
      for(const d of paths){
        const p=document.createElementNS('http://www.w3.org/2000/svg','path');
        p.setAttribute('d',d);s.append(p);
      }
      return s;
    };
    const icons={
      download:['M10 3v9.5m0 0l-3.5-3.5M10 12.5l3.5-3.5M4 15.5h12'],
      share:['M7 7V4.5A1.5 1.5 0 0 1 8.5 3h7A1.5 1.5 0 0 1 17 4.5v7a1.5 1.5 0 0 1-1.5 1.5H13M4.5 7h7A1.5 1.5 0 0 1 13 8.5v7a1.5 1.5 0 0 1-1.5 1.5h-7A1.5 1.5 0 0 1 3 15.5v-7A1.5 1.5 0 0 1 4.5 7z'],
      copy:['M6 5.5h8M6 9.5h8M6 13.5h5M4.5 2.5h11a1.5 1.5 0 0 1 1.5 1.5v12a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 3 16V4a1.5 1.5 0 0 1 1.5-1.5z'],
      post:['M4 3.5l5.1 6.7L3.8 16.5h1.9l4.3-4.9 3.7 4.9h3.1l-5.4-7.1 4.9-5.9h-1.9l-3.9 4.6-3.4-4.6H4z'],
      flip:['M3.5 10a6.5 6.5 0 0 1 11.4-4.2L16.5 7.5M16.5 3.5v4h-4M16.5 10a6.5 6.5 0 0 1-11.4 4.2L3.5 12.5M3.5 16.5v-4h4']
    };
    for(const [group,caption] of [[dots,ru?'Карточка':'Poster'],[formats,ru?'Формат':'Aspect ratio']]){
      group.setAttribute('role','group');group.setAttribute('aria-label',caption);
      group.addEventListener('keydown',e=>{
        if(!['ArrowLeft','ArrowRight'].includes(e.key))return;
        e.preventDefault();e.stopPropagation();
        const all=[...group.children],next=(all.indexOf(e.target)+(e.key==='ArrowRight'?1:-1)+all.length)%all.length;
        all[next].focus();all[next].click();
      });
    }
    posters.forEach(({label,id},j)=>{
      const b=node('button','',label);b.dataset.poster=id;b.onclick=()=>change(j);
      choices.push(b);dots.append(b);
    });
    for(const fmt of Object.keys(dim)){
      const b=node('button','',fmt);b.dataset.format=fmt;b.onclick=()=>change(variant,fmt);
      choices.push(b);formats.append(b);
    }
    for(const [label,action,key] of [[S.share,copyImage,'share'],[S.download,save,'download'],[S.post,post,'post'],[S.copy,copy,'copy']]){
      const b=node('button',action===copyImage?'primary':'','');
      b.append(mkIcon(icons[key]),node('span','',label));
      b.dataset.action=key;b.onclick=action;
      if(action===post){xButton=b;b.title=ru?'Подпись и PNG 16:9 для X':'Caption and 16:9 PNG for X'}
      if(action===copyImage)b.title=ru?'Скопировать PNG':'Copy PNG';
      if(!share.caption && (action===copy||action===post))b.disabled=true;
      buttons.append(b);
    }
    if(!share.caption)xButton=null;
    if(cards)target.dataset.collectibles='true';
    const g1=node('div','studio-group'),g2=node('div','studio-group');
    g1.append(mkLabel(ru?'Карточка':'Card'),dots);
    if(canFlipMeme){
      flipBtn=node('button','studio-flip','');
      flipBtn.type='button';flipBtn.hidden=true;
      flipBtn.append(mkIcon(icons.flip),node('span','',ru?'Перевернуть · комикс':'Flip · comic side'));
      flipBtn.onclick=flipMeme;
      g1.append(flipBtn);
    }
    g2.append(mkLabel(ru?'Формат':'Aspect ratio'),formats);
    options.append(g1,g2);target.append(options,buttons);
    const deck=node('div','studio-deck');front=node('div','studio-front');
    visual.append(deck);front.append(preview);
    if(posters.length>1)for(const d of [-1,1]){
      const wing=node('button','studio-wing');wing.dataset.dir=d;wing.style.setProperty('--dir',d);
      const canvas=node('canvas');canvas.setAttribute('aria-hidden','true');wing.append(canvas);
      wing.onclick=()=>change(variant+d);deck.append(wing);wings.push(wing);
    }
    deck.append(front);
    tweakBox=node('div','studio-tweak');tweakBox.hidden=true;
    tweakTrigger=node('button','studio-tweak-trigger','');tweakTrigger.type='button';
    tweakTrigger.onclick=()=>{
      const id=posters[variant]?.id;
      if(id==='class'||id==='meme'){tweakOpen[id]=true;renderTweak()}
    };
    tweakBar=node('div','studio-tweak-bar');tweakBar.hidden=true;
    const prevTweak=node('button','studio-tweak-nav','‹');prevTweak.type='button';
    prevTweak.setAttribute('aria-label',ru?'Предыдущий вариант':'Previous option');
    prevTweak.onclick=()=>stepTweak(-1);
    const nextTweak=node('button','studio-tweak-nav','›');nextTweak.type='button';
    nextTweak.setAttribute('aria-label',ru?'Следующий вариант':'Next option');
    nextTweak.onclick=()=>stepTweak(1);
    tweakLabel=node('span','studio-tweak-label','');
    tweakReset=node('button','studio-tweak-reset','×');tweakReset.type='button';
    tweakReset.onclick=()=>{
      const id=posters[variant]?.id;
      if(id==='class'){
        if(archIdx>=0){archIdx=-1;drawPreview();prepareX()}
        else{tweakOpen.class=false;renderTweak()}
      }else if(id==='meme'){
        if(echoIdx>=0){echoIdx=-1;drawPreview();prepareX()}
        else{tweakOpen.meme=false;renderTweak()}
      }
    };
    tweakBar.append(prevTweak,tweakLabel,nextTweak,tweakReset);
    tweakBox.append(tweakTrigger,tweakBar);
    visual.append(tweakBox);
    const zoom=node('dialog','poster-zoom'),big=node('canvas'),close=node('button','','×');
    zoom.setAttribute('aria-label',ru?'Карточка крупно':'Enlarged poster');
    close.setAttribute('aria-label',S.close);zoom.append(big,close);document.body.append(zoom);
    preview.tabIndex=0;preview.setAttribute('role','button');
    function enlarge(){draw(big,format,variant);zoom.showModal()}
    zoom.onclick=()=>zoom.close();
    preview.onkeydown=e=>{
      if(!['Enter',' ','ArrowLeft','ArrowRight'].includes(e.key))return;
      e.preventDefault();e.stopPropagation();
      if(e.key==='Enter'||e.key===' ')enlarge();else change(variant+(e.key==='ArrowRight'?1:-1));
    };
    let start=null,skipClick=false;
    const resetTilt=()=>{front.style.removeProperty('--rx');front.style.removeProperty('--ry');front.classList.remove('lit')};
    reducedMotion.addEventListener('change',()=>{resetTilt();front.getAnimations().forEach(a=>a.cancel())});
    preview.addEventListener('pointermove',e=>{
      if(e.pointerType==='touch'||e.buttons||reducedMotion.matches)return;
      const box=deck.getBoundingClientRect();
      const p=Math.min(1,Math.max(0,(e.clientX-box.left)/box.width));
      const q=Math.min(1,Math.max(0,(e.clientY-box.top)/box.height));
      front.style.setProperty('--rx',(0.5-q)*13+'deg');front.style.setProperty('--ry',(p-.5)*18+'deg');
      front.style.setProperty('--glint',p*100+'% '+q*100+'%');front.classList.add('lit');
    });
    preview.addEventListener('pointerleave',resetTilt);
    preview.addEventListener('pointerdown',e=>{
      if(!e.isPrimary||e.button!==0)return;
      resetTilt();skipClick=false;
      start={x:e.clientX,y:e.clientY,id:e.pointerId};
      preview.setPointerCapture?.(e.pointerId);
    });
    preview.addEventListener('pointerup',e=>{
      if(!start||e.pointerId!==start.id)return;
      const dx=e.clientX-start.x,dy=e.clientY-start.y;start=null;
      skipClick=Math.max(Math.abs(dx),Math.abs(dy))>10;
      if(Math.abs(dx)>30&&Math.abs(dx)>Math.abs(dy)*1.5)change(variant+(dx<0?1:-1));
    });
    preview.addEventListener('pointercancel',()=>{start=null;skipClick=false;resetTilt()});
    preview.onclick=()=>{if(!skipClick)enlarge();skipClick=false};
    if(meme)meme.addEventListener('load',drawPreview);
    if(emblem && !emblem.complete)emblem.addEventListener('load',drawPreview,{once:true});
  }
  return {shareUI,drawPreview,prepareX};
})();
