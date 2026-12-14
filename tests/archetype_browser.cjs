/* Synthetic-only optical proof: exercise all four static poster treatments in every ratio. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright'),{pathToFileURL}=require('node:url');
const {createHash}=require('node:crypto'),sharp=require('sharp');
const source=path.resolve(process.argv[2]),folder=path.resolve(process.argv[3]);
const file=fs.readFileSync(source,'utf8');
const item=JSON.parse(file.match(/<script type="application\/json" id="data">(.*?)<\/script>/s)[1]);
assert.equal(item.share.sample,true,'synthetic optics test only');
assert.ok(item.share.signal);fs.mkdirSync(folder);
const proof={original:source.split(path.sep).at(-1),external:0,errors:[],prints:[]};
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const tiles=[];
 try{
  for(const [tier,color] of [['original','#10233c'],['rare','#073e48'],['epic','#251358'],['legendary','#391220']]){
   const ctx=await browser.newContext({viewport:{width:1440,height:900},offline:true,serviceWorkers:'block',reducedMotion:'reduce'});
   const page=await ctx.newPage();page.setDefaultTimeout(12500);
   page.on('pageerror',e=>proof.errors.push(e.message.slice(0,120)));
   page.on('console',e=>{if(e.type()==='error')proof.errors.push(e.text().slice(0,120))});
   await page.route(/^(https?|wss?):/,r=>{proof.external++;return r.abort()});
   await page.addInitScript(tier=>{
     // Only swap the synthetic projected ink key; leave all metrics, facts,
     // class names and story DOM identical. Never change a stats file.
     const parse=JSON.parse;JSON.parse=function(s,...more){
       const obj=parse.call(this,s,...more);
       if(obj?.share?.sample===true&&s===document.getElementById('data')?.textContent)obj.share.signal.rarity=tier;
       return obj;
     };
     const P=CanvasRenderingContext2D.prototype,orig=P.fillText;
     const log=new WeakMap();P.fillText=function(s,...rest){
       const a=log.get(this.canvas)||[];a.push(String(s));log.set(this.canvas,a);
       return orig.call(this,s,...rest);
     };
     const old=HTMLCanvasElement.prototype.toBlob;
     HTMLCanvasElement.prototype.toBlob=function(...args){
       window.parts=log.get(this)||[];return old.apply(this,args);
     };
   },tier);
   await page.goto(pathToFileURL(source).href);await page.evaluate(()=>document.fonts.ready);
   await page.locator('#progress button').last().click();await page.locator('button[data-poster="class"]').click();
   for(const [fmt,dims] of Object.entries({'4:5':[1080,1350],'16:9':[1600,900],'9:16':[1080,1920]})){
     await page.locator('.formats button[data-format="'+fmt+'"]').click();
     const [d]=await Promise.all([page.waitForEvent('download'),page.locator('button[data-action="download"]').click()]);
     const raw=fs.readFileSync(await d.path());await d.delete();
     const text=await page.evaluate(()=>window.parts.join(' '));
     assert.ok(text.includes(tier.toUpperCase()));assert.doesNotMatch(text,/\b(?:XP|LEVEL|LVL)\b/);
     const meta=await sharp(raw).metadata();assert.deepEqual([meta.width,meta.height],dims);
     const bg=await sharp(raw).extract({left:0,top:meta.height-1,width:1,height:1}).removeAlpha().raw().toBuffer();
     // Radial glow reaches the corner in some ratios; it may brighten, not replace the base.
     const paper=Buffer.from(color.slice(1),'hex');
     assert.ok(bg.every((v,k)=>Math.abs(v-paper[k])<=15),'paper '+bg.toString('hex')+' versus '+color);
     const sha=createHash('sha256').update(raw).digest('hex');
     proof.prints.push({tier,fmt,sha,color,actualCorner:bg.toString("hex")});console.log(tier,fmt,color);
     tiles.push({input:await sharp(raw).resize(312,335,{fit:'contain',background:'#0a0c15'}).png().toBuffer(),
                 left:(tiles.length%3)*313,top:Math.floor(tiles.length/3)*336});
   }
   await ctx.close();
  }
  assert.equal(new Set(proof.prints.map(p=>p.sha)).size,12);
  assert.equal(proof.external,0);assert.deepEqual(proof.errors,[]);
  await sharp({create:{width:939,height:1344,channels:3,background:'#080a12'}}).composite(tiles).png().toFile(path.join(folder,'tiers.png'));
 }finally{fs.writeFileSync(path.join(folder,'REPORT.json'),JSON.stringify(proof,null,2));await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
