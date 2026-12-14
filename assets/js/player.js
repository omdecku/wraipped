/* SIGNAL playback controller. Inlined into the offline viewer; offline, only the explicit sound preference may persist. */
const reducedMotion=matchMedia('(prefers-reduced-motion: reduce)');
let initialized=false, motionId=0, stopCounter, pendingTick=0;
const portraitAtRest=()=>slides[i].matches('.layout-quiz,.share') ||
  !!slides[i].querySelector('.dive-reveal:not([data-read])');
function detailOpen(){return !!slides[i].querySelector('.deep-dive[open]')}

/* A sixteenth-note scheduler with a small lookahead. Oscillators and gain envelopes only.
   Arm the score by default; only a trusted browser gesture may start it. */
const signalSound=(()=>{
 const button=node('button','iconbtn');button.id='sound';
 $('pause').before(button);
 const AudioEngine=window.AudioContext||window.webkitAudioContext;
 const key='wraipped.sound';
 let context, master, enabled=!!AudioEngine, step=0, when=0, timer=0, quiet=false, revision=0;
 try{if(localStorage.getItem(key)==='off')enabled=false}catch{}
 const chords=[[50,57,60,65,69],[46,53,60,62,69],[53,57,60,67,72],[48,55,62,64,69]];
 const rate=60/98/4;
 function paint(){
  button.setAttribute('aria-pressed',String(enabled));
  button.title=enabled?(ru?'Выключить звук':'Mute sound'):(ru?'Включить звук':'Enable sound');
  button.setAttribute('aria-label',button.title);
  button.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 9h4l5-4v14l-5-4H3Z"/><path d="'+
   (enabled?'M16 8q3 4 0 8 M19 5q6 7 0 14':'M16 10l5 5m0-5-5 5')+'"/></svg>';
 }
 function note(midi,at,length,gain,wave='sine',to=null){
  const osc=context.createOscillator(), envelope=context.createGain();
  const hz=n=>440*2**((n-69)/12);
  osc.type=wave;osc.frequency.setValueAtTime(hz(midi),at);
  if(to!==null)osc.frequency.exponentialRampToValueAtTime(hz(to),at+length);
  envelope.gain.setValueAtTime(.0001,at);
  envelope.gain.linearRampToValueAtTime(gain,at+Math.min(.014,length/4));
  envelope.gain.exponentialRampToValueAtTime(.0001,at+length);
  osc.connect(envelope).connect(master);osc.start(at);osc.stop(at+length+.02);
 }
 function tickMusic(){
  if(!enabled || quiet || document.hidden || context?.state!=='running')return;
  const now=context.currentTime;
  if(when<now)when=now+.02;
  const mixDepth=slides[i].matches('.share,.art-trophy,.layout-class,.layout-achievement,.layout-badges')?3:
   slides[i].matches('.metric,.layout-activity,.layout-quiz')?2:slides[i].matches('.prose,.quote')?0:1;
  while(when<now+.14){
   const chord=chords[(step>>4)%chords.length], t=step%16;
   if(!t)chord.slice(0,4).forEach((pitch,j)=>note(pitch,when+j*.032,2.4,.032));
   if(mixDepth && !(t%8))note(chord[0]-12,when,1.1,.07,'triangle');
   if(mixDepth>=2 && [3,6,10,14].includes(t))note(chord[(t%4)+1]+12,when,.42,.032);
   if(mixDepth>=3 && !(t%4))note(47,when,.14,.08,'sine',27);
   when+=rate;step++;
  }
 }
 function cue(type){
  if(!enabled||quiet||document.hidden||context?.state!=='running')return;
  const now=context.currentTime+.006;
  if(type==='turn')note(53,now,.18,.07,'triangle',72);
  if(type==='scrub')note(76,now,.095,.074,'sine',80);
  if(type==='count'){note(84,now,.45,.055);note(91,now+.03,.34,.023)}
  if(type==='win')[62,69,72,77,81].forEach((m,j)=>note(m,now+j*.087,.66,.054,'triangle'));
 }
 function dim(value){
  quiet=value;
  if(!context)return;
  master.gain.setTargetAtTime(enabled&&!quiet ? .52 : 0,context.currentTime,.017);
 }
 async function start(){
  if(!enabled || !AudioEngine || document.hidden || (timer && context?.state==='running'))return;
  const nonce=++revision;
  try{
   if(!context){
    context=new AudioEngine();master=context.createGain();master.gain.value=0;master.connect(context.destination);
   }
   await context.resume();
   if(nonce!==revision||!enabled||context.state!=='running')return;
   dim(quiet);when=context.currentTime+.025;clearInterval(timer);
   cue('scrub');tickMusic();timer=setInterval(tickMusic,55);
  }catch{
   if(nonce!==revision)return;
   clearInterval(timer);timer=0;enabled=false;paint();if(master)master.gain.value=0;
   toast(ru?'Звук недоступен':'Audio unavailable');
  }
 }
 function gesture(e){
  if(!e.isTrusted||button.contains(e.target)||e.repeat||e.ctrlKey||e.altKey||e.metaKey)return;
  if(e.type==='pointerup' && (e.button!==0||!e.isPrimary))return;
  if(e.type==='keydown' && ![' ','Enter','ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;
  if(enabled && !timer)start();
 }
 // Pointer-up covers touch and a swipe. Keyboard navigation is a first-class activation, too.
 for(const type of ['pointerup','keydown'])document.addEventListener(type,gesture,true);
 button.onclick=e=>{
  if(!e.isTrusted)return;
  enabled=!enabled;paint();++revision;
  try{localStorage.setItem(key,enabled?'on':'off')}catch{}
  if(enabled){start();return}
  clearInterval(timer);timer=0;dim(quiet);
  if(context)context.suspend().catch(()=>{});
 };
 function hide(){if(context&&enabled)context.suspend().catch(()=>{})}
 function restore(){if(context&&enabled&&!document.hidden&&timer)context.resume().catch(()=>{})}
 document.addEventListener('visibilitychange',()=>document.hidden?hide():restore());
 window.addEventListener('pagehide',hide);window.addEventListener('pageshow',restore);
 paint();button.disabled=!AudioEngine;
 return {cue,dim};
})();

/* A short, one-shot burst; no permanent animation loop. */
const burst=node('canvas');burst.id='confetti';burst.setAttribute('aria-hidden','true');viewer.append(burst);
function endBurst(){
 cancelAnimationFrame(motionId);motionId=0;
 if(burst.width)burst.width=0;
}
function celebrate(){
 signalSound.cue('win');
 if(reducedMotion.matches)return;
 endBurst();
 const ctx=burst.getContext('2d');if(!ctx)return;
 const w=viewer.clientWidth,h=viewer.clientHeight,dpr=Math.min(2,window.devicePixelRatio||1);
 burst.width=w*dpr;burst.height=h*dpr;ctx.scale(dpr,dpr);
 const colors=['#ff704d','#fff3dc','#c0ff49','#848bff','#55ffcc','#ff98d5'];
 const chips=Array.from({length:Math.min(110,Math.floor(w/6))},(_,j)=>{
  const side=j%2;
  return {x:w*side,vx:(side?-1:1)*(.12+Math.random()*.54)*w,y:h*(.64+Math.random()*.24),
   vy:h*(.63+Math.random()*.92),size:5+Math.random()*6,phase:Math.random()*6,color:colors[j%colors.length]}
 });
 const start=performance.now();
 function frame(t){
  const s=Math.max(0,(t-start)/1000);
  if(s>1.8||reducedMotion.matches||document.hidden)return endBurst();
  ctx.clearRect(0,0,w,h);
  ctx.globalAlpha=Math.max(0,Math.min(1,(1.8-s)*2.7));
  for(const p of chips){
   ctx.save();ctx.translate(p.x+p.vx*s,p.y-p.vy*s+h*.88*s*s);
   ctx.rotate(p.phase+6*s);ctx.fillStyle=p.color;ctx.fillRect(-p.size/2,-2,p.size,5*Math.cos(p.phase+11*s));ctx.restore();
  }
  motionId=requestAnimationFrame(frame);
 }
 motionId=requestAnimationFrame(frame);
}

/* Never use a literal or inferred "correct" answer. Keep an unbound quiz readable
   as a static question, including when JavaScript is unavailable. */
function makeQuiz(slide,j){
 const answer=cards[j+1],options=cards[j].items;
 if(answer?.kind!=='metric'||!answer.metric_id||!/^\d+$/.test(String(answer.metric))||
    new Set(options.map(o=>o.value)).size!==3||!options.some(o=>String(o.value)===String(answer.metric)))return;
 const rows=slide.querySelectorAll('.quiz-options li'),feedback=node('div','quiz-feedback');
 slide.style.setProperty('--option-digits',Math.max(...options.map(o=>String(o.value).length)));
 const status=node('span'),more=node('button','quiz-next',S.next+' →');
 status.setAttribute('role','status');feedback.append(status,more);more.hidden=true;
 more.onclick=()=>show(j+1);slide.querySelector('.visual').append(feedback);
 let answered=false;
 rows.forEach((row,k)=>{
  const b=node('button','quiz-choice');
  b.append(...row.childNodes);row.append(b);
  b.onclick=()=>{
   if(answered)return;
   answered=true;
   const hit=String(options[k].value)===String(answer.metric);
   rows.forEach((r,t)=>{
    const choice=r.firstChild;
    choice.setAttribute('aria-disabled','true');choice.setAttribute('aria-pressed',String(t===k));
    choice.classList.toggle('correct',String(options[t].value)===String(answer.metric));
   });
   status.textContent=(hit?(ru?'Точно! ':'Exactly! '):(ru?'Правильный ответ: ':'Answer: '))+answer.metric;
   more.hidden=false;
   if(hit)celebrate();else signalSound.cue('count');
  };
 });
}
slides.forEach((slide,j)=>{if(slide.matches('.layout-quiz'))makeQuiz(slide,j)});


/* Undertow: the next sheet is printed behind a travelling double edge.
   CSS percentages keep the same crest on resize. All three masks belong
   to one cancellable turn. No timer, outgoing snapshot or page clones. */
const turnLayers=[node('div','wave-ink'),node('div','wave-ink wave-echo')];
for(const edge of turnLayers){edge.setAttribute('aria-hidden','true'); $('slides').append(edge)}
let currentTurn=null;
function finishTurn(){
 const turn=currentTurn;
 if(!turn)return;
 currentTurn=null;
 for(const animation of turn.motion)animation.cancel();
 turn.from.classList.remove('outgoing');
 turn.to.classList.remove('arriving');viewer.classList.remove('turning');
 for(const edge of turnLayers)edge.classList.remove('printing');
}
function holdTurn(value){
 const turn=currentTurn;
 if(!turn||turn.held===value)return;
 turn.held=value;
 for(const animation of turn.motion)value?animation.pause():animation.play();
}
function waveTurn(from,to,back,fast){
 if(reducedMotion.matches||!to.animate||!window.CSS?.supports('clip-path','polygon(0 0,100% 0,0 100%)'))return;
 // Skip rather than queue a cascade of stale transitions on key repeat.
 if(fast)return;
 const side=back?100:0,sign=back?-1:1;
 const crests=[[-23,0,0],[12,.64,.20],[43,1,.415],[73,.88,.65],[99,.47,.86],[118,0,1]];
 const vertices=crests.map(([height,amp,offset])=>{
  const line=[];
  for(let n=0;n<=48;n++){
   const x=n/48,phase=(back?1-x:x)-.34*offset;
   // Broad tide, a shorter overtone and a tall asymmetric "signal" peak.
   const wave=10*Math.sin(6.283*phase)+5*Math.sin(12.566*phase+.3)+
     8*Math.exp(-((phase-.41)**2)/.008);
   line.push(height+amp*wave);
  }
  return {line,offset};
 });
 const motion=[];
 const turn=currentTurn={from,to,motion,held:false};
 from.classList.add('outgoing');to.classList.add('arriving');viewer.classList.add('turning');
 try{
  [...turnLayers,to].forEach((surface,index)=>{
   const lead=[4.4,2.85,0][index];
   const frames=vertices.map(({line,offset})=>{
    const points=line.map((value,n)=>(n*100/48).toFixed(2)+'% '+(side+sign*(value+lead)).toFixed(2)+'%');
    return {offset,clipPath:'polygon(0 '+side+'%, '+points.join(',')+', 100% '+side+'%)'};
   });
   if(index<2)surface.classList.add('printing');
   motion.push(surface.animate(frames,{duration:460,easing:'cubic-bezier(.27,.58,.34,1)',fill:'both'}));
  });
  motion[2].onfinish=()=>{if(currentTurn===turn)finishTurn()};
 }catch{finishTurn()} // Native instant cut if the browser lacks animated clipping.
}

let finishMeters;
function fillMeters(slide){
 finishMeters?.();
 const rows=[...slide.querySelectorAll('.layout-meters .rankbar')].map(bar=>{
  const label=bar.closest('li').querySelector('.rankvalue');
  const target=bar.style.getPropertyValue('--w');
  const value=label.textContent;
  return {bar,label,target,value,count:value===parseFloat(target)+'%'};
 });
 if(!rows.length||reducedMotion.matches)return;
 const start=performance.now();
 function frame(now){
  const finish=reducedMotion.matches||!slide.classList.contains('active');
  let pending=false;
  rows.forEach(({bar,label,target,value,count},j)=>{
   const t=finish?1:Math.max(0,Math.min(1,(now-start-140-j*85)/950));
   const amount=parseFloat(target)*(1-(1-t)**2);
   bar.style.setProperty('--w',t===1?target:amount+'%');
   if(count)label.textContent=t===1?value:Math.floor(amount)+'%';
   if(t<1)pending=true;
  });
  if(pending){
   const id=requestAnimationFrame(frame);
   finishMeters=()=>{cancelAnimationFrame(id);frame(Infinity)};
  }else finishMeters=null;
 }
 frame(start);
}
/* A scan of the actual display lettering becomes a long exposure behind it.
   Cache one raster per visited slide. Only the compositor animates it. */
function expose(slide){
 if(!slide.matches('.layout-afterglow'))return;
 const label=slide.querySelector('.cover-art b,.metric-value,.glyph');
 if(!label||slide.querySelector('.exposure'))return;
 const value=label.textContent,canvas=node('canvas','exposure');
 canvas.setAttribute('aria-hidden','true');
 const w=900,h=630,ctx=canvas.getContext('2d');
 if(!ctx)return;
 canvas.width=w;canvas.height=h;
 ctx.font=slide.classList.contains('layout-afterglow')?'italic 900 260px Golos':'900 260px Golos';ctx.textAlign='center';ctx.textBaseline='middle';
 ctx.fillText(value,w/2,170,690);
 const pixels=ctx.getImageData(0,0,w,330).data;
 const img=ctx.createImageData(w,h),out=img.data;
 const palette=slide.matches('.theme-1,.theme-3,.theme-4')?
 [[255,252,238],[156,246,232],[71,136,255],[94,51,196],[19,19,30]]:
 [[255,250,222],[255,181,97],[254,92,104],[128,61,195],[33,17,51]];
 let seed=127;
 for(let y=0;y<h;y++){
   const t=y/h,k=t*3.999,a=Math.floor(k),f=k-a;
   const rgb=palette[a].map((v,n)=>v+(palette[a+1][n]-v)*f);
   const shift=105*t*Math.sin(7*t)+21*Math.sin(t*13);
   const scale=1-.33*t+.09*Math.sin(t*8);
   const row=4*w*Math.floor(value==='“'?85+9*Math.sin(t*4.2):143+57*Math.sin(t*4.2));
   for(let x=0;x<w;x++){
     seed=(1664525*seed+1013904223)>>>0;
     const noise=seed/4294967296-.5;
     const u=Math.floor((x-w/2-shift)/scale+w/2+noise*(3+t*35));
     if(u<0||u>=w)continue;
     const amount=pixels[row+4*u+3],j=4*(y*w+x);
     out[j]=rgb[0]+noise*65;out[j+1]=rgb[1]+noise*56;out[j+2]=rgb[2]+noise*60;
     out[j+3]=amount*(1-t*t)*(.67+noise*.54)*Math.min(1,t*8);
   }
 }
 ctx.putImageData(img,0,0);
 const strip=node('div','film-strip');strip.append(canvas);slide.querySelector('.visual').prepend(strip);
}


/* Single playback state: "paused" means manual mode; a temporary gate never
   silently turns a reader's pause into autoplay. */
const position=node('span','story-position'),notice=node('span','story-announcement');
position.setAttribute('aria-hidden','true');notice.setAttribute('role','status');
viewer.querySelector('.chrome').prepend(progress);
$('next').before(position);viewer.append(notice);
const coverage=document.querySelector('.shell>.coverage');
if(coverage)overview.append(coverage.cloneNode(true));
const navIcons=['<path d="m9 5 10 7-10 7z"/>','<path d="M9 5v14M15 5v14"/>'];
let activeDuration=8000,scrollGate=false,readingTimer=0,windowAway=false;
function gate(){
 return paused||held||menuOpen||detailOpen()||document.hidden||windowAway||scrollGate||
   portraitAtRest()||i===slides.length-1;
}
function updatePause(){
 const blocked=gate(), play=$('pause'),ended=i===slides.length-1;
 viewer.classList.toggle('paused',blocked);
 viewer.classList.toggle('holding',held);
 const frozen=held||menuOpen||document.hidden||windowAway;
 viewer.classList.toggle('frozen',frozen);holdTurn(frozen);
 syncCrest(slides[i],frozen||detailOpen(),reducedMotion.matches);
 const name=ended?S.again:paused?(ru?'Автопоказ':'Play stories'):S.pause;
 play.setAttribute('aria-label',name);play.title=name;
 const state=String(!paused&&!ended);
 if(play.getAttribute('aria-pressed')!==state){
  play.setAttribute('aria-pressed',state);
  play.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24">'+(ended?
   '<path d="M4 10a8 8 0 1 1 2 8M4 4v6h6"/>':navIcons[+!paused])+'</svg>';
 }
 signalSound.dim(held||menuOpen||document.hidden||windowAway||detailOpen());
 if(blocked){cancelAnimationFrame(pendingTick);pendingTick=0;last=0}
 else if(!pendingTick)pendingTick=requestAnimationFrame(tick);
}
function tick(t){
 pendingTick=0;
 if(gate())return;
 if(last)elapsed+=Math.min(150,t-last);
 last=t;
 if(elapsed>=activeDuration){show(i+1);return}
 progress.children[i].style.setProperty('--progress',elapsed/activeDuration);
 pendingTick=requestAnimationFrame(tick);
}
function checkReading(){
 const s=slides[i];
 // Don't flip a chapter whose last lines the user has not scrolled into view.
 const scene=s.querySelector('.scene');
 const contentEnd=scene?scene.offsetTop+scene.offsetHeight+parseFloat(getComputedStyle(s).paddingBottom):s.scrollHeight;
 scrollGate=Math.min(s.scrollHeight,contentEnd)-s.clientHeight-s.scrollTop>7;
 updatePause();
}
function pauseForReading(){
 scrollGate=true;updatePause();clearTimeout(readingTimer);
 readingTimer=setTimeout(checkReading,650);
}
function togglePlay(){
 if(i===slides.length-1){paused=false;show(0);return}
 paused=!paused;
 if(!paused&&(portraitAtRest()||detailOpen()||scrollGate)){
  if(detailOpen())toast(ru?'Закрой подробности, чтобы продолжить':'Close details to continue');
  else if(slides[i].matches('.layout-quiz'))toast(ru?'Выбери ответ или листай дальше':'Pick an answer or skip ahead');
  else if(scrollGate)toast(ru?'Прокрути до конца карточки':'Scroll to the end of the card');
  else toast(ru?'Открой ответ или листай дальше':'Reveal the answer or skip ahead');
 }
 updatePause();
}
function countUp(slide,card){
 const label=slide.querySelector('.metric-value'),raw=String(card.metric);
 if(!label||!/^\d{1,9}$/.test(raw)||Number(raw)===0||reducedMotion.matches)return;
 let lastFrame=performance.now(),played=0,request;
 label.setAttribute('aria-label',raw);
 function frame(now){
  if(viewer.classList.contains('frozen')){
   lastFrame=0;request=requestAnimationFrame(frame);return;
  }
  if(lastFrame)played+=Math.max(0,now-lastFrame);
  lastFrame=now;
  const q=Math.min(1,played/820);
  label.textContent=q===1?raw:String(Math.round(Number(raw)*(1-(1-q)**3)));
  if(q<1)request=requestAnimationFrame(frame);
  else{stopCounter=null;signalSound.cue('count')}
 }
 request=requestAnimationFrame(frame);
 stopCounter=()=>{cancelAnimationFrame(request);label.textContent=raw;stopCounter=null};
}
function show(n){
 const next=Math.max(0,Math.min(slides.length-1,n)),old=i,change=initialized&&next!==old;
 const slide=slides[next],card=cards[next];
 const interrupted=!!currentTurn;
 finishTurn();clearTimeout(readingTimer);endBurst();stopCounter?.();
 viewer.dataset.direction=next<old?'back':'forward';
 i=next;elapsed=0;last=0;
 if(i===slides.length-1)paused=true;
 viewer.dataset.tone=slide.dataset.rarity || slide.dataset.class || slide.dataset.print || (slide.matches('.share')?'studio':slide.matches('.cover')?'cover':slide.className.match(/\btheme-(\d+)/)?.[1] || String(i%6));
 const durationText=slide.matches('.rpg')?slide.innerText:(card.title||'')+(card.body||'')+(card.items||[]).map(x=>x.label+(x.value??'')).join('');
 activeDuration=Math.min(24000,Math.max(8000,3200+durationText.length*47));
 if(change||!initialized){
  expose(slide);
  slide.querySelectorAll('details').forEach(d=>{d.open=false;delete d.dataset.read});
  slides.forEach((s,j)=>{
   s.classList.toggle('active',j===i);s.setAttribute('aria-hidden',String(j!==i));s.inert=j!==i||menuOpen;
  });
  slide.scrollTop=0;fillMeters(slide);
  if(change){
   signalSound.cue('turn');
   waveTurn(slides[old],slide,next<old,interrupted);
   if(slide.matches('.layout-badges'))celebrate();
   if(card.kind==='metric')countUp(slide,card);
  }
 }
 [...progress.children].forEach((b,j)=>{
  b.tabIndex=j===i?0:-1;
  b.style.setProperty('--progress',j<i||i===slides.length-1?'1':'0');
  b.setAttribute('aria-current',j===i?'step':'false');
  $('overviewList').children[j].setAttribute('aria-current',j===i?'step':'false');
 });
 position.textContent=String(i+1).padStart(2,'0')+' / '+String(slides.length).padStart(2,'0');
 notice.textContent=position.textContent+' · '+card.kicker;
 $('prev').disabled=i===0;
 const nextLabel=i===slides.length-1?S.again:S.next;
 $('next').setAttribute('aria-label',nextLabel);$('next').title=nextLabel+' (→)';
 if(card.kind==='share'){drawPreview();prepareX()}
 initialized=true;checkReading();requestAnimationFrame(checkReading);
}
function openMenu(open){
 menuOpen=open;
 viewer.querySelector('.chrome').inert=open;viewer.querySelector('.bottom').inert=open;
 overview.classList.toggle('open',open);overview.setAttribute('aria-hidden',String(!open));
 overview.inert=!open;slides[i].inert=open;$('menu').setAttribute('aria-expanded',String(open));
 updatePause();
 if(open){
  $('closeOverview').focus({preventScroll:true});
  $('overviewList').children[i].scrollIntoView({block:'nearest'});
 }else $('menu').focus({preventScroll:true});
}
for(let j=0;j<cards.length;j++){
 const b=node('button'),o=node('button');
 b.setAttribute('aria-label',(j+1)+'. '+cards[j].kicker);b.title=cards[j].kicker;
 b.onclick=()=>{signalSound.cue('scrub');show(j)};progress.append(b);
 o.append(node('span','',String(j+1).padStart(2,'0')),document.createTextNode(cards[j].kicker));
 o.onclick=()=>{openMenu(false);show(j)};$('overviewList').append(o);
 slides[j].addEventListener('scroll',()=>{if(j===i)pauseForReading()},{passive:true});
}
$('prev').setAttribute('aria-label',S.prev);$('overviewTitle').textContent=S.menu;
for(const el of [overview,$('menu'),progress])el.setAttribute('aria-label',S.menu);
$('closeOverview').setAttribute('aria-label',S.close);
document.querySelectorAll('.coverageLabel').forEach(x=>x.textContent=S.sources);
$('prev').title=S.prev+' (←)';
$('prev').onclick=()=>show(i-1);$('next').onclick=()=>show(i===cards.length-1?0:i+1);
$('pause').onclick=togglePlay;$('menu').onclick=()=>openMenu(true);$('closeOverview').onclick=()=>openMenu(false);overview.inert=true;
const interactive='button,a,canvas,input,summary,details,textarea,select,[role=button],[contenteditable],.signal-visual:has(input),.period-clock,.share-visual,.share-controls';
document.addEventListener('keydown',e=>{
 if(e.defaultPrevented||e.metaKey||e.altKey||e.ctrlKey||document.querySelector('dialog[open]'))return;
 if(e.key==='Escape'){
  if(menuOpen)openMenu(false);
  else if(detailOpen())slides[i].querySelector('.deep-dive').open=false;
  return;
 }
 if(menuOpen||e.target.closest('input,textarea,select,[contenteditable],.signal-visual,.share-controls,.share-visual'))return;
 if(e.key===' '){if(!e.target.closest(interactive)){e.preventDefault();togglePlay()}return}
 const vertical=e.key==='ArrowDown'||e.key==='ArrowUp';
 if(!vertical&&e.key!=='ArrowLeft'&&e.key!=='ArrowRight')return;
 e.preventDefault();
 const dir=e.key==='ArrowDown'||e.key==='ArrowRight'?1:-1;
 if(vertical&&slides[i].scrollHeight>slides[i].clientHeight+7){slides[i].scrollBy(0,65*dir);return}
 show(i+dir);
 if(progress.contains(e.target))progress.children[i].focus({preventScroll:true});
});
function release(){
 const d=down;
 down=null;held=false;updatePause();return d;
}
viewer.addEventListener('pointerdown',e=>{
 if(menuOpen||e.button!==0||!e.isPrimary||e.target.closest(interactive)||slides[i].matches('.share'))return;
 // A fast reverse tap may land on the viewer before the wave reveals that point.
 const waveGap=slides[i].classList.contains('arriving')&&(e.target===viewer||e.target===$('slides'));
 if(!waveGap&&!e.target.closest('.slide.active'))return;
 down={id:e.pointerId,x:e.clientX,y:e.clientY,t:performance.now(),at:i};
 held=true;updatePause();
});
window.addEventListener('pointerup',e=>{
 if(!down||e.pointerId!==down.id)return;
 const d=release(),dx=e.clientX-d.x,dy=e.clientY-d.y;
 if(d.at!==i||menuOpen||window.getSelection()?.toString())return;
 if(Math.abs(dx)>44&&Math.abs(dx)>Math.abs(dy)*1.3){show(i+(dx<0?1:-1));return}
 if(Math.abs(dy)>44&&Math.abs(dy)>Math.abs(dx)*1.3&&slides[i].scrollHeight<=slides[i].clientHeight+7&&!detailOpen()){
  show(i+(dy<0?1:-1));return;
 }
 if(Math.hypot(dx,dy)>13||performance.now()-d.t>=240||e.target.closest(interactive)||detailOpen())return;
 const r=viewer.getBoundingClientRect(),x=(e.clientX-r.left)/r.width;
 if(x>=0&&x<=1)show(i+(x<.5?-1:1));
});
window.addEventListener('pointercancel',e=>{if(down?.id===e.pointerId)release()});
window.addEventListener('blur',()=>{windowAway=true;release()});
window.addEventListener('focus',()=>{windowAway=false;updatePause()});
window.addEventListener('resize',checkReading);
document.addEventListener('visibilitychange',()=>{if(document.hidden){endBurst();release()}else checkReading()});
document.fonts.ready.then(checkReading);
for(const d of document.querySelectorAll('.deep-dive')){
 d.addEventListener('toggle',()=>{
  if(d.closest('.slide')!==slides[i])return;
  if(d.open){
   d.dataset.read='true';elapsed=0;updatePause();
   d.scrollIntoView({block:'nearest',behavior:reducedMotion.matches?'instant':'smooth'});
  }else requestAnimationFrame(checkReading);
 });
}
for(const pane of document.querySelectorAll('.pulse-chart,.signal-visual')){
 pane.addEventListener('input',()=>{elapsed=0;pauseForReading();signalSound.cue('scrub')});
 pane.addEventListener('click',()=>{elapsed=0;pauseForReading();signalSound.cue('scrub')});
}
reducedMotion.addEventListener('change',()=>{
 if(!reducedMotion.matches){updatePause();return}
 endBurst();finishMeters?.();stopCounter?.();
 finishTurn();
 paused=true;updatePause();
});
