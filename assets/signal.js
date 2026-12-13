// Read the chart's own immutable, server-rendered bins. No clock or zone inference in JS.
for(const chart of document.querySelectorAll('.signal-visual')){
 const slider=chart.querySelector('input[type=range]');
 if(!slider)continue;
 const bins=[...chart.querySelectorAll('[data-bin]')],out=chart.querySelector('output');
 function selectBin(){
  const bin=bins[slider.valueAsNumber],stamp=bin.dataset.stamp,value=bin.dataset.bin;
  chart.querySelector('.picked')?.classList.remove('picked');
  bin.classList.add('picked');
  if(bin.dataset.mood){
   const hand=chart.querySelector('.dial-peak'),tag=chart.querySelector('.dial-caption');
   const peak=slider.value===slider.defaultValue;
   hand.textContent=stamp;
   tag.textContent=ru?(peak?'Час пик':'На часах'):(peak?'Peak hour':'On the clock');
   const heading=chart.closest('.slide').querySelector('.headline');
   if(heading&&chart.closest('.slide').dataset.copy==='dial')heading.textContent=bin.dataset.mood;
  }
  out.querySelector('strong').textContent=stamp;
  out.querySelector('b').textContent=value;
  slider.setAttribute('aria-valuetext',stamp+' · '+out.dataset.unit+': '+value);
 }
 slider.addEventListener('input',selectBin);
 chart.addEventListener('click',event=>{
  const target=event.target.closest('.bin,.clock-track');
  if(!target)return;
  const j=bins.indexOf(target.matches('.clock-track')?target.nextElementSibling:target);
  if(j<0)return;
  slider.value=j;selectBin();
 });
}

// Badge rules are part of the static document. No state persists after a reload.
for (const wall of document.querySelectorAll('.rpg-wall')){
  const status=wall.querySelector('output');
  const pick=button=>{
    wall.querySelector('.chosen')?.classList.remove('chosen');
    button.classList.add('chosen');status.textContent=button.getAttribute('aria-label');
  };
  for (const button of wall.querySelectorAll('button')){
    button.addEventListener('focus',()=>pick(button));
    button.addEventListener('click',()=>pick(button));
  }
}

// Reprints: three overlapping verified windows. No synthesized hourly samples.
for(const dial of document.querySelectorAll('.period-clock')){
 const buttons=[...dial.querySelectorAll('[data-window]')];
 function choose(button){
  const scene=dial.closest('.slide');
  for(const key of buttons)key.setAttribute('aria-pressed',String(key===button));
  dial.dataset.windowNow=button.dataset.window;
  dial.querySelector('.dial-peak').textContent=button.dataset.amount;
  dial.querySelector('output').textContent=button.textContent+' · '+button.dataset.amount+(ru?' сообщений':' messages');
  scene.querySelector('.headline').textContent=button.dataset.voice;
  scene.querySelector('.body').textContent=button.dataset.blurb;
  if(!reducedMotion.matches){
   const lane=dial.querySelector('[data-zone="'+button.dataset.window+'"]');
   lane.animate([{strokeDashoffset:1},{strokeDashoffset:0}],{duration:480,easing:'ease-out'});
   dial.querySelector('.dial-peak').animate([{opacity:0},{opacity:1}],{duration:280});
  }
 }
 for(const button of buttons){
  button.addEventListener('click',()=>choose(button));
  button.addEventListener('keydown',e=>{
    if(!['ArrowLeft','ArrowRight'].includes(e.key))return;
    e.preventDefault();e.stopPropagation();
    const to=buttons[(buttons.indexOf(button)+buttons.length+(e.key==='ArrowRight'?1:-1))%buttons.length];
    to.focus();to.click();
  });
 }
}
