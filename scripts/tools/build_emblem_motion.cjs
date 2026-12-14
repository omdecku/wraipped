/* Optional build-time only. Repaint the seven approved wire masters at one
   fixed clock instant. Runtime and normal story generation need no artist tools.
   node scripts/build_crest_motion.cjs <fresh-output> */
'use strict';
const fs=require('node:fs/promises'),path=require('node:path');
const assert=require('node:assert/strict');
const {chromium}=require('playwright'),sharp=require('sharp');
const forms=['swarm','nautilus','ligature','ring','shuttle','iris','folio'];
const inks=['epic','original','rare','legendary'];
const width=960;
const fine=new Set(['nautilus','swarm','ligature']);
(async()=>{
  const output=process.argv[2];assert.ok(output,'Use a new output directory');
  const src=await fs.readFile(path.join(__dirname,'..','..','assets','js','emblem-motion.js'),'utf8');
  const source=src.split('/* Manual navigation')[0];
  assert.ok(source.includes('const paintCrest='));
  await fs.mkdir(output);
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const context=await browser.newContext({offline:true,serviceWorkers:'block'});
    const page=await context.newPage();
    await page.addScriptTag({content:source+'\nwindow.paint=paintCrest;'});
    for(const shape of forms){
      let master=null;
      for(const finish of inks){
        const uri=await page.evaluate(([shape,finish,n])=>{
          const canvas=document.createElement('canvas');canvas.width=canvas.height=n;
          canvas.getContext('2d',{willReadFrequently:true});
          window.paint(canvas,shape,finish,1.35);
          return canvas.toDataURL('image/png').split(',')[1];
        },[shape,finish,width]);
        const rgba=await sharp(Buffer.from(uri,'base64')).ensureAlpha().raw().toBuffer();
        let coverage=0;
        for(let i=3;i<rgba.length;i+=4){
          if(master){assert.ok(Math.abs(master[i]-rgba[i])<=1,'tier changed alpha');rgba[i]=master[i]}
          if(rgba[i])coverage++;
        }
        assert.ok(coverage>40000,'empty print');
        if(!master)master=rgba;
        const bytes=await sharp(rgba,{raw:{width,height:width,channels:4}}).webp({
          quality:fine.has(shape)?80:shape==='iris'?69:72,alphaQuality:fine.has(shape)?60:43,smartSubsample:true,effort:6,
        }).toBuffer();
        const file=shape+'-'+finish+'.webp';
        await fs.writeFile(path.join(output,file),bytes);
        console.log(file,bytes.length,'B',coverage,'px');
      }
    }
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
