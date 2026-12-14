/* Optional local developer tool. No installation, calls or imports at runtime.
 * node scripts/tools/build_opal.cjs <fresh-output>
 * Output mirrors assets/emblems/{opal,studio/opal}. Review before copying it.
 * The 12 metal full-size prints already exist in the original opal finish.
 */
'use strict';
const fs=require('node:fs/promises'),path=require('node:path');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const {chromium}=require('playwright'),sharp=require('sharp');
const root=path.resolve(__dirname,'../..');
const {wire,metal}=JSON.parse(execFileSync(process.env.PYTHON || (process.platform==='win32'?'py':'python3'),
  ['-B','-c','import json, archetypes as a; print(json.dumps(dict(wire=list(a.WIRE.values()), metal=list(a.SOLID.values()))))'],
  {cwd:path.join(root,'scripts'),encoding:'utf8'}));
assert.equal(new Set([...wire,...metal]).size,24);
const output=process.argv[2];assert.ok(output,'Use a fresh destination');
async function encode(input,thumbnail=false) {
  // Budget each file. The base image is never recompressed; only manual picker
  // alternatives need compact metal prints. Wires are plotted at export time.
  const ceiling=thumbnail?14700:123500;
  let lo=2,hi=thumbnail?82:83,best;
  while(lo<=hi){
    const q=(lo+hi)>>1;
    const bytes=await input.clone().webp({quality:q,alphaQuality:thumbnail?70:Math.min(76,q),
      effort:5,smartSubsample:true}).toBuffer();
    if(bytes.length<=ceiling){best=bytes;lo=q+1}else hi=q-1;
  }
  assert.ok(best,'unable to meet offline budget');
  return best;
}
(async()=>{
  await fs.mkdir(output);
  await fs.mkdir(path.join(output,'opal'));
  await fs.mkdir(path.join(output,'studio','opal'),{recursive:true});
  const source=(await fs.readFile(path.join(root,'assets','js','emblem-motion.js'),'utf8')).split('/* Manual navigation')[0];
  const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:true});
  try{
    const page=await browser.newPage({offline:true,serviceWorkers:'block'});
    await page.addScriptTag({content:source+'\nwindow.paint=paintCrest;'});
    for(const id of wire){
      const image=await page.evaluate(id=>{
        const c=document.createElement('canvas');c.width=c.height=960;
        c.getContext('2d',{willReadFrequently:true});window.paint(c,id,'opal',1.35);
        return c.toDataURL('image/png').split(',')[1];
      },id);
      const frame=sharp(Buffer.from(image,'base64'));
      const rgba=await frame.clone().ensureAlpha().raw().toBuffer();
      let ink=0;
      for(let i=3;i<rgba.length;i+=4){
        if(!rgba[i])continue;
        const x=(i>>2)%960,y=Math.floor((i>>2)/960);
        assert.ok(x>1 && y>1 && x<958 && y<958,'clipped '+id);
        ink+=rgba[i];
      }
      assert.ok(ink>6000000,id+' too sparse');
      const bytes=await encode(frame);
      await fs.writeFile(path.join(output,'opal',id+'.webp'),bytes);
      console.log(id,bytes.length);
    }
  }finally{await browser.close()}
  for(const id of metal){
    const source=path.join(root,'assets','emblems',id+'-epic.webp');
    const bytes=await encode(sharp(source).resize(448,448),true);
    await fs.writeFile(path.join(output,'studio','opal',id+'.webp'),bytes);
    console.log(id,bytes.length);
  }
})().catch(err=>{console.error(err);process.exitCode=1});

