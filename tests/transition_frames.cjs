/* Offline motion proofs. Explicit filename + fresh private QA folder. No browser profile or network. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright'),sharp=require('sharp'),{pathToFileURL}=require('node:url');
const {createHash}=require('node:crypto');
const file=path.resolve(process.argv[2]),folder=path.resolve(process.argv[3]);
assert.equal(path.basename(file),'WRAIPPED.html');fs.mkdirSync(folder);
const url=pathToFileURL(file).href,claims={hash:createHash('sha256').update(fs.readFileSync(file)).digest('hex'),views:[],requests:0,errors:[]};
async function run(browser,w,h){
 const ctx=await browser.newContext({viewport:{width:w,height:h},isMobile:w<800,hasTouch:w<800,deviceScaleFactor:1,offline:true,serviceWorkers:'block',reducedMotion:'no-preference'});
 const page=await ctx.newPage();page.setDefaultTimeout(12500);
 page.on('pageerror',err=>claims.errors.push(err.message.slice(0,100)));
 page.on('console',e=>{if(e.type()==='error')claims.errors.push(e.text().slice(0,100))});
 await page.route(/^(https?|wss?):/,r=>{claims.requests++;return r.abort()});
 await page.addInitScript(()=>{
   const Native=AudioContext;window.begins=0;window.osc=0;
   window.AudioContext=class extends Native{
     constructor(...a){super(...a);window.begins++;window.score=this}
     createOscillator(){window.osc++;return super.createOscillator()}
   }
 });
 try{
   const reload=()=>page.goto(url).then(()=>page.evaluate(()=>document.fonts.ready));
   const speaker=page.locator('#sound');
   const starts=()=>page.evaluate(()=>window.begins);
   const armed=()=>speaker.getAttribute('aria-pressed');
   const first=async()=>w===1440?page.keyboard.press('ArrowRight'):page.locator('#next').tap();
   await reload();
   assert.equal(await starts(),0);assert.equal(await armed(),'true');
   // Synthetic events cannot start a context. First real action may be explicit mute.
   await page.evaluate(()=>document.body.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,isPrimary:true})));
   assert.equal(await starts(),0);await speaker.click();assert.equal(await armed(),'false');assert.equal(await starts(),0);
   await reload();assert.equal(await armed(),'false');await first();assert.equal(await starts(),0);
   await speaker.click();await page.waitForFunction(()=>window.score?.state==='running'&&window.osc>0);
   assert.equal(await starts(),1);
   await reload();assert.equal(await armed(),'true');assert.equal(await starts(),0);
   await first();await page.waitForFunction(()=>window.score?.state==='running'&&window.osc>0);
   await speaker.click();await page.waitForFunction(()=>window.score.state==='suspended');
   assert.equal(await armed(),'false');
   await page.locator('#next').click();assert.equal(await starts(),1);
   await reload();assert.equal(await armed(),'false');assert.equal(await starts(),0);
   const result={w,h,audio:'gesture, mute, saved preference, reload, resume: PASS',frames:[]};
   for(const direction of [1,-1]){
     const from=direction===1?1:2,to=direction===1?2:1;
     await page.emulateMedia({reducedMotion:'reduce'});
     await page.evaluate(from=>document.querySelectorAll('#progress button')[from].click(),from);
     await page.emulateMedia({reducedMotion:'no-preference'});
     const turns=await page.evaluate(to=>{
       document.querySelectorAll('#progress button')[to].click();
       const transitions=document.getAnimations();for(const a of transitions){a.pause();a.currentTime=0}
       window.turns=transitions;
       return transitions.filter(a=>a.effect.getTiming().duration===460).length
     },to);
     assert.equal(turns,3);
     const shots=[];
     for(const t of [0,63,137,300,455]){
       const state=await page.evaluate(async t=>{
         window.turns.forEach(a=>a.currentTime=t);
         await new Promise(r=>requestAnimationFrame(r));
         return [...document.querySelectorAll('.chrome,.bottom')].every(e=>{
           const c=getComputedStyle(e);
           return c.backgroundImage==='none'&&c.backgroundColor==='rgba(0, 0, 0, 0)'&&c.boxShadow==='none'&&c.backdropFilter==='none'
         })
       },t);
       assert.equal(state,true,'a persistent full-width gradient or shadow would leave a band');
       shots.push(await page.screenshot({type:'png'}));
       const info={direction,t};
       if([63,300].includes(t)){
         // Change ONLY blank chrome containers, not the ink wave or any slide layer.
         const css=await page.addStyleTag({content:'.chrome>*,.bottom>*{visibility:hidden!important}'});
         const withShell=await page.screenshot({type:'png'});
         const hide=await page.addStyleTag({content:'.chrome,.bottom{visibility:hidden!important}'});
         const noShell=await page.screenshot({type:'png'});
         const a=await sharp(withShell).removeAlpha().raw().toBuffer(),b=await sharp(noShell).removeAlpha().raw().toBuffer();
         let top=0,bottom=0;
         for(let j=0;j<a.length;j+=3){
           if(a[j]===b[j]&&a[j+1]===b[j+1]&&a[j+2]===b[j+2])continue;
           if(j<110*w*3)top++;else if(j>(h-100)*w*3)bottom++
         }
         assert.equal(top+bottom,0,'blank top/bottom chrome changes the wave');
         info.topDiff=top;info.bottomDiff=bottom;
         await css.evaluate(n=>n.remove());await hide.evaluate(n=>n.remove());
       }
       result.frames.push(info);
     }
     const width=w>1000?540:Math.round(w*.84),height=Math.round(width*h/w);
     const layers=await Promise.all(shots.map(async(v,i)=>({input:await sharp(v).resize(width,height).png().toBuffer(),top:0,left:i*width})));
     await sharp({create:{width:width*5,height,channels:3,background:'#191827'}}).composite(layers).png().toFile(path.join(folder,w+'-'+(direction===1?'forward':'back')+'.png'));
     await page.emulateMedia({reducedMotion:'reduce'});
     await page.waitForFunction(()=>!document.querySelector('#viewer').classList.contains('turning'));
   }
   assert.equal(await starts(),0);
   claims.views.push(result);
   console.log(w,'audio, mute, reduced motion; 10 captured frames and 4 edge pairs');
 }finally{await ctx.close()}
}
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    claims.chrome=browser.version();
    for(const dims of [[1440,900],[390,844],[320,680]])await run(browser,...dims);
    assert.deepEqual(claims.errors,[]);assert.equal(claims.requests,0);
    console.log('PASS',claims.hash)
  }finally{fs.writeFileSync(path.join(folder,'REPORT.json'),JSON.stringify(claims,null,2));await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
