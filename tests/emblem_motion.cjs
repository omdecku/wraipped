/* Synthetic-only acceptance. Real browser animation, holds, menu, reduced
   motion, all 12 semantic keys and all 7 animated artwork sources. */
'use strict';
const fs=require('node:fs/promises'),path=require('node:path');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright'),sharp=require('sharp');
const roles={conductor:'swarm',marathon:'nautilus',foundry:'swarm',switchboard:'ligature',
  workbench:'keycap',metronome:'ring',translator:'helix',relay:'shuttle',
  automator:'iris',archivist:'folio',voltage:'bolt',spark:'cursor'};
const still=new Set(['keycap','cursor','bolt','helix']);
const [dir,out]=process.argv.slice(2);
const report={issues:[],network:[],roles:[],projections:{}};
const active='#slides>.layout-class.active';
async function visit(browser,key) {
  const shape=roles[key],wire=!still.has(shape),file=path.resolve(dir,key+'.html');
  const html=await fs.readFile(file,'utf8');
  const payload=JSON.parse(html.match(/<script type="application\/json" id="data">([\s\S]*?)<\/script>/)[1]);
  assert.equal(payload.share.sample,true,'synthetic only');assert.equal(payload.share.signal.class_id,key);
  const c=await browser.newContext({viewport:{width:1440,height:900},reducedMotion:'no-preference',offline:true,serviceWorkers:'block'});
  try {
    await c.route(/^(https?|wss?):/,r=>{report.network.push(new URL(r.request().url()).origin);return r.abort()});
    const p=await c.newPage();p.setDefaultTimeout(7500);
    p.on('pageerror',e=>report.issues.push(e.message));p.on('console',e=>{if(e.type()==='error')report.issues.push(e.text())});
    await p.addInitScript(()=>{
      const draw=CanvasRenderingContext2D.prototype.clearRect;
      window.count=0;window.stale=0;
      CanvasRenderingContext2D.prototype.clearRect=function(...args){
        if(this.canvas.matches('.crest-motion')){
          count++;if(!this.canvas.closest('.slide.active'))stale++;
        }
        return draw.apply(this,args);
      };
      window.frameInk=()=>{
        const surface=document.querySelector('.crest-motion');
        const c=document.createElement('canvas');c.width=c.height=124;
        const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(surface,0,0,124,124);
        const px=x.getImageData(0,0,124,124).data;let hash=7411,total=0;
        for(let i=3;i<px.length;i+=4){hash=Math.imul(hash^px[i],16777619)>>>0;total+=px[i]}
        return {hash,total};
      };
    });
    await p.goto(pathToFileURL(file).href);
    await p.evaluate(async()=>{await document.fonts.ready;await document.querySelector('.crest-object').decode()});
    const go=selector=>p.evaluate(s=>document.querySelector('#progress').children[+document.querySelector(s).dataset.index].click(),selector);
    assert.equal(await p.evaluate(()=>count),0);
    await go('#slides>.layout-class');
    const dial=p.locator(active+' .crest-dial');assert.equal(await dial.getAttribute('data-shape'),shape);
    const line=dial.locator('canvas');assert.equal(await line.count(),+wire);
    const check={key,shape,layouts:[]};
    if(wire){
      await p.waitForFunction(()=>count>=3);
      const f=await p.evaluate(()=>frameInk());await p.waitForTimeout(280);
      const g=await p.evaluate(()=>frameInk());assert.notEqual(f.hash,g.hash,shape+' entry');assert.ok(g.total>13000);
      await p.waitForTimeout(1010);
      const pose=await p.evaluate(()=>frameInk());await p.waitForTimeout(320);
      const end=await p.evaluate(()=>frameInk());
      assert.equal(pose.hash!==end.hash,shape!=='ring','A0 rests after drawing; six others keep moving');
      check.entry=[f.hash,g.hash];check.hold=[pose.hash,end.hash];
      assert.equal(await line.isVisible(),true);assert.equal(await dial.locator('img').isVisible(),false);
      const frame=await p.evaluate(()=>count);await p.evaluate(()=>document.getElementById('menu').click());
      const gap=await p.evaluate(()=>count);await p.waitForTimeout(170);assert.equal(await p.evaluate(()=>count),gap);
      await p.evaluate(()=>document.getElementById('closeOverview').click());
      if(shape!=='ring')await p.waitForFunction(n=>count>n,frame);
      if(key==='conductor'){
        const box=await dial.boundingBox();await p.mouse.move(box.x+box.width*.50,box.y+box.height*.52);
        await p.mouse.down();assert.ok(await p.locator('.viewer.frozen').count());
        const hold=await p.evaluate(()=>count);await p.waitForTimeout(290);assert.equal(await p.evaluate(()=>count),hold);
        await p.mouse.up();await p.waitForFunction(n=>count>n,hold);
        await p.evaluate(()=>window.dispatchEvent(new Event('blur')));
        const blur=await p.evaluate(()=>count);await p.waitForTimeout(190);assert.equal(await p.evaluate(()=>count),blur);
        await p.evaluate(()=>window.dispatchEvent(new Event('focus')));await p.waitForFunction(n=>count>n,blur);
        check.holdAndBlur=true;
      }
    }else{
      const opt=()=>dial.locator('img').evaluate(el=>+getComputedStyle(el).opacity);
      const a=await opt();await p.waitForTimeout(850);const b=await opt();
      assert.ok(a<.99999&&b>.99,shape+' sculpted entrance');check.entry=[a,b];
    }
    await p.screenshot({path:path.join(out,key+'-motion.png')});
    await go('#slides>.share');await p.waitForTimeout(90);const off=await p.evaluate(()=>count);
    await p.waitForTimeout(200);assert.equal(await p.evaluate(()=>count),off);assert.equal(await p.evaluate(()=>stale),0);
    await go('#slides>.layout-class');if(wire)await p.waitForFunction(n=>count>=n+3,off);
    await p.emulateMedia({reducedMotion:'reduce'});await p.waitForTimeout(90);
    assert.equal(await dial.locator('img').isVisible(),true);assert.equal(await dial.locator('canvas:visible').count(),0);
    const rest=await p.evaluate(()=>count);await p.waitForTimeout(120);assert.equal(await p.evaluate(()=>count),rest);
    for(const viewport of [{width:320,height:680},{width:390,height:844},{width:1440,height:900}]){
      await p.setViewportSize(viewport);
      await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
      const fit=await p.locator(active).evaluate(slide=>{
        const boxes=['.copy','.headline','.crest','.crest-object','.crest-mark'].map(s=>slide.querySelector(s).getBoundingClientRect());
        const a=boxes[0],b=boxes[2];
        return boxes.every(v=>v.width>1&&v.height>1&&v.left>=-1&&v.top>=-1&&v.right<=innerWidth+1&&v.bottom<=innerHeight+1)
          && (Math.min(a.right,b.right)-Math.max(a.left,b.left)<2 ||Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)<2);
      });
      assert.ok(fit,key+' '+viewport.width+' layout');check.layouts.push(viewport.width);
      if(viewport.width===320)await p.screenshot({path:path.join(out,key+'-320.png')});
    }
    await p.emulateMedia({reducedMotion:'no-preference'});
    if(wire)await p.waitForFunction(n=>count>n,rest);
    report.roles.push(check);console.log(key,shape,'OK');
  }finally{await c.close()}
}
async function masters(browser){
  const folder=path.join(__dirname,'..','assets');
  const source=(await fs.readFile(path.join(folder,'js','emblem-motion.js'),'utf8')).split('/* Manual navigation')[0];
  const ctx=await browser.newContext({offline:true,serviceWorkers:'block'});
  try{
    const p=await ctx.newPage();await p.addScriptTag({content:source+'\nwindow.paint=paintCrest;'});
    const composite=[];
    const forms=[...new Set(Object.values(roles))].filter(k=>!still.has(k));
    for(let i=0;i<forms.length;i++){
      const shape=forms[i],measures=[];
      for(let j=0;j<4;j++){
        const tier=['original','rare','epic','legendary'][j],file=path.join(folder,'emblems',shape+'-'+tier+'.webp');
        const png=await p.evaluate(([shape,tier])=>{
          const c=document.createElement('canvas');c.width=c.height=960;c.getContext('2d',{willReadFrequently:true});
          window.paint(c,shape,tier,1.35);return c.toDataURL('image/png').split(',')[1];
        },[shape,tier]);
        const rgba=input=>sharp(input).ensureAlpha().raw().toBuffer();
        const raw=await rgba(Buffer.from(png,'base64')),encoded=await rgba(file);
        assert.equal(raw.length,encoded.length);
        let edge=0,ink=0,err=0,n=0;
        for(let k=3;k<raw.length;k+=4){
          if(raw[k]||encoded[k]){
            const x=(k>>2)%960,y=Math.floor((k>>2)/960);
            if(x<2||y<2||x>957||y>957)edge++;
            ink+=raw[k];err+=Math.abs(raw[k]-encoded[k]);n++;
          }
        }
        assert.equal(edge,0,shape+' clips');assert.ok(ink>6000000,shape+' empty');assert.ok(err/ink<.045,shape+' alpha drift '+err/ink);
        measures.push({tier,ink:n,edge,drift:Math.round(err*100000/ink)/1e5});
        const bg=['#11233b','#073e48','#251358','#391220'][j];
        const src=await sharp(file).resize(196,196).flatten({background:bg}).png().toBuffer();
        composite.push({input:src,left:196*i,top:196*j});
      }
      report.projections[shape]=measures;
    }
    await sharp({create:{width:196*forms.length,height:196*4,channels:3,background:'#100c22'}}).composite(composite).png().toFile(path.join(out,'inks.png'));
    const times=await p.evaluate(()=>{
      const c=document.createElement('canvas');c.width=c.height=320;const ctx=c.getContext('2d',{willReadFrequently:true});
      const draw=ctx.ellipse.bind(ctx),frames=[];
      for(const t of [.1,.45,1.35,3.8,5.1]){
        let paths=0,perimeter=0;
        ctx.ellipse=(...args)=>{paths++;perimeter+=ctx.getLineDash()[0];draw(...args)};
        window.paint(c,'ring','epic',t);frames.push([paths,Math.round(perimeter)]);
      }
      return frames;
    });
    assert.ok(times.every(v=>v[0]===48));assert.deepEqual(times[0],times[4]);assert.deepEqual(times[2],times[3]);
    assert.ok(times[0][1]<times[1][1]&&times[1][1]<times[2][1]);report.ring=times;
  }finally{await ctx.close()}
}
(async()=>{
  assert.ok(dir&&out,'Usage: node tests/crest_motion.cjs <fixtures> <fresh-output>');
  await fs.mkdir(out);const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    await masters(browser);
    for(const key of Object.keys(roles))await visit(browser,key);
    assert.deepEqual(report.issues,[]);assert.deepEqual(report.network,[]);
    report.pass=true;console.log('PASS');
  }finally{await browser.close();await fs.writeFile(path.join(out,'motion.json'),JSON.stringify(report,null,2))}
})().catch(err=>{console.error(err);process.exitCode=1});
