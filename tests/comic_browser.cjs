/* Synthetic-only optical QA using installed local Chrome, Playwright and sharp.
   node tests/comic_browser.cjs <demo/WRAIPPED.html> <new-proof-dir> */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright'),{pathToFileURL}=require('node:url');
const {createHash}=require('node:crypto'),sharp=require('sharp');
const source=path.resolve(process.argv[2]),folder=path.resolve(process.argv[3]);
const match=fs.readFileSync(source,'utf8').match(/<script type="application\/json" id="data">(.*?)<\/script>/s);
const sample=match&&JSON.parse(match[1]).share;
assert.equal(sample?.sample,true,'refusing a private issue');
assert.equal(sample.echo,'signal_spin','requires fictional make_demo.py output');
assert.equal(sample.meme,undefined,'no rights-cleared artwork on this fixture');
const labels=new Map([
  ['buttons','TWO BUTTONS'],['puppet','SIDE EYE'],['drake','NO / YES'],
  ['charlie','THEORY BOARD'],['fine','ALL GOOD'],['harold','BRAVE SMILE'],
  ['dont_touch','PROD IS LIVE'],['three_am','3 AM FIX'],['refactor','TIDY UP'],
  ['new_chat','AMNESIA'],['automate','AUTOMATION'],['mystery_fix','MAGIC']
]);
const ids=[...labels.keys()];
const inks=[[223,255,105],[255,183,210]];
function patchCoords(fmt){
  if(fmt==='16:9')return [[77,159],[837,159]];
  if(fmt==='9:16')return [[76,227],[76,1034]];
  return [[76,175],[76,732]];
}
async function checkPaper(raw,fmt){
  // Untouched area outside the lettering and drawing; light rays can dim by 10/255.
  for(const [i,[left,top]] of patchCoords(fmt).entries()){
    const color=await sharp(raw).extract({left,top,width:1,height:1}).removeAlpha().raw().toBuffer();
    assert.ok(color.every((v,n)=>Math.abs(v-inks[i][n])<=10),'same lime / lilac paper '+fmt);
  }
}
const dims={'4:5':[1080,1350],'9:16':[1080,1920],'16:9':[1600,900]};
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const report={external:0,errors:[],prints:[],mobile:[]};
fs.mkdirSync(folder);

async function sheet(fmt){
  const [x,y]=dims[fmt], cols=fmt==='16:9'?3:4, width=cols===3?512:fmt==='9:16'?284:352;
  const height=Math.round(width*y/x), gap=10;
  const tiles=await Promise.all(report.prints.filter(p=>p.fmt===fmt).map(async (p,n)=>({
    input:await sharp(path.join(folder,p.file)).resize(width,height).png().toBuffer(),
    top:gap+Math.floor(n/cols)*(height+gap),left:gap+n%cols*(width+gap)
  })));
  await sharp({create:{width:cols*(width+gap)+gap,height:12/cols*(height+gap)+gap,channels:3,background:'#f4ecdf'}})
    .composite(tiles).png().toFile(path.join(folder,'sheet-'+fmt.replace(':','x')+'.png'));
}

(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    const ctx=await browser.newContext({viewport:{width:1440,height:940},offline:true,serviceWorkers:'block',reducedMotion:'reduce',acceptDownloads:true});
    const page=await ctx.newPage();page.setDefaultTimeout(7500);
    page.on('pageerror',e=>report.errors.push(e.message.slice(0,120)));
    page.on('console',e=>{if(e.type()==='error')report.errors.push(e.text().slice(0,120))});
    await page.route(/^(https?|wss?):/,r=>{report.external++;return r.abort()});
    await page.addInitScript(()=>{
      const proto=CanvasRenderingContext2D.prototype,orig=proto.fillText;
      const log=new WeakMap();proto.fillText=function(s,x,y,max){
        const arr=log.get(this.canvas)||[];
        const m=this.measureText(s),t=this.getTransform();
        const clipped=[x-m.actualBoundingBoxLeft,x+m.actualBoundingBoxRight].some(u=>
          [y-m.actualBoundingBoxAscent,y+m.actualBoundingBoxDescent].some(v=>{
            const pt=new DOMPoint(u,v).matrixTransform(t);
            return pt.x<0||pt.y<0||pt.x>this.canvas.width||pt.y>this.canvas.height;
          }));
        arr.push([String(s),Number.isFinite(max)&&m.width>max+1,clipped]);
        log.set(this.canvas,arr);
        return orig.apply(this,arguments);
      };
      const toBlob=HTMLCanvasElement.prototype.toBlob;
      HTMLCanvasElement.prototype.toBlob=function(...args){
        window.ink=log.get(this)||[];return toBlob.apply(this,args);
      };
    });
    await page.goto(pathToFileURL(source).href);await page.evaluate(()=>document.fonts.ready);
    const see=sel=>page.locator(sel),tap=sel=>see(sel).click();
    const canvas=see('#shareCanvas'),arrows=see('.studio-tweak-nav');
    const active=()=>canvas.getAttribute('data-stencil');
    const raster=async selector=>see(selector).evaluate(async node=>{
      const png=await new Promise(ready=>node.toBlob(ready,'image/png'));
      const hash=await crypto.subtle.digest('SHA-256',await png.arrayBuffer());
      return [...new Uint8Array(hash)].map(n=>n.toString(16).padStart(2,'0')).join('');
    });
    await tap('#menu');await see('#overviewList button').last().click();
    await tap('button[data-poster="meme"]');
    assert.equal(await active(),'signal_spin');
    assert.equal(await see('.studio-flip').count(),0);
    await tap('.studio-tweak-trigger');
    await arrows.first().click();
    for(const [fmt,dimensions] of Object.entries(dims)){
      await tap('button[data-format="'+fmt+'"]');
      for(const id of ids){
        await arrows.last().click();
        assert.equal(await active(),id);
        assert.equal((await see('.studio-tweak-label').textContent()).split(' · ')[0],labels.get(id));
        const before=await raster('#shareCanvas');
        const [download]=await Promise.all([page.waitForEvent('download'),tap('button[data-action="download"]')]);
        const raw=fs.readFileSync(await download.path());await download.delete();
        const meta=await sharp(raw).metadata();
        assert.deepEqual([meta.format,meta.width,meta.height],['png',...dimensions]);
        assert.equal(before,sha(raw),'PNG must equal preview '+id+' '+fmt);
        const ink=await page.evaluate(()=>window.ink);
        await checkPaper(raw,fmt);
        assert.ok(ink.some(([s])=>s===labels.get(id)),'print heading matches the selected stencil');
        if(id==='buttons')for(const title of ['LOAD FASTER','CLICKS WORK','PICK ONE.'])
          assert.ok(ink.some(([s])=>s===title),'original two buttons caption: '+title);
        assert.ok(ink.some(([s])=>s==='github.com/omdecku/wraipped'));
        const squashed=ink.filter(([,bad])=>bad).map(([s])=>s);
        assert.deepEqual(squashed,[],'no condensed text');
        assert.equal(ink.some(([,,cut])=>cut),false,'all text inside the PNG');
        assert.ok(ink.some(([s])=>s==='DEMO · SYNTHETIC DATA'));
        const file=id+'-'+fmt.replace(':','x')+'.png';
        fs.writeFileSync(path.join(folder,file),raw,{flag:'wx'});
        report.prints.push({id,fmt,file,sha:sha(raw),squashed,ink:ink.map(([s])=>s)});
      }
      await sheet(fmt);
      console.log(fmt,'12/12 PNG exports matched preview');
    }
    assert.equal(new Set(report.prints.map(p=>p.sha)).size,36);
    await tap('.studio-tweak-reset');assert.equal(await active(),'signal_spin');
    for(const [width,height] of [[320,680],[390,844]]){
      await page.setViewportSize({width,height});
      for(const fmt of Object.keys(dims)){
        await tap('button[data-format="'+fmt+'"]');
        await arrows.first().click();
        const id=await active(),reference=report.prints.find(p=>p.id===id&&p.fmt===fmt);
        const actual=await raster('#shareCanvas');
        assert.equal(actual,reference.sha,'mobile preview '+id);
        await canvas.click();
        assert.equal(await raster('.poster-zoom canvas'),actual,'enlargement '+id);
        await tap('.poster-zoom button');
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
        report.mobile.push({width,height,fmt,id});
      }
    }
    assert.equal(report.external,0);assert.deepEqual(report.errors,[]);
    await ctx.close();
  }finally{
    fs.writeFileSync(path.join(folder,'REPORT.json'),JSON.stringify(report,null,2));
    await browser.close();
  }
})().catch(err=>{console.error(err);process.exitCode=1});
