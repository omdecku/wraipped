// Optional local build step. Do not fetch or upscale the work. A scene gets one native plate.
'use strict';
const sharp = require('sharp'), path = require('node:path'),fs=require('node:fs');
const file = name => path.join(__dirname, '..', 'assets',name);
const groups={archive:['wizard','files','phone','door'],objects:['monitor','eye','loop','trophy'],terrain:['pointer','paper','brain','road']};
(async()=>{
 fs.mkdirSync(file('plates'),{recursive:true});
 for(const [name,names] of Object.entries(groups)){
   const master=sharp(file(name+'.jpg')),m=await master.metadata();
   if(m.width!==1254||m.height!==1254)throw Error('Review the four-up master');
   for(const [i,subject]of names.entries()){
     const panel=master.clone().extract({left:(i%2)*627+2,top:Math.floor(i/2)*627+2,width:623,height:623});
     const result=await panel.avif({quality:68,effort:5,chromaSubsampling:'4:4:4'}).toFile(file('plates/'+subject+'.avif'));
     console.log(subject,result.width,result.height,result.size);
   }
 }
 const scene=sharp(file('terminal.png')),m=await scene.metadata();
 if(m.width!==1672||m.height!==941)throw Error('Unexpected original meadow');
 const result=await scene.avif({quality:61,effort:5,chromaSubsampling:'4:4:4'}).toFile(file('plates/meadow.avif'));
 console.log('meadow',result.width,result.height,result.size);
})().catch(err=>{console.error(err);process.exitCode=1;});
