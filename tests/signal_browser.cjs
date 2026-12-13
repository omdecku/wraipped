// Optional browser QA. Uses a locally available Playwright, pngjs and Chromium, no installs.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { pathToFileURL } = require('node:url');
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
function dep(name) {
  try { return require(name); }
  catch (error) {
    for (const dir of (process.env.NODE_REPL_NODE_MODULE_DIRS || '').split(path.delimiter).filter(Boolean)) {
      try { return require(path.join(dir, name)); } catch {}
    }
    throw error;
  }
}
const { chromium } = dep('playwright');
const { PNG } = dep('pngjs');
const active = '.slide.active', progress = '#progress button[aria-current="step"]';
const variants = '.variant-dots button';
const dims = { '4:5':[1080,1350], '16:9':[1600,900], '9:16':[1080,1920] };
const newScenes = ['busiest','terminal','autopilot','habits','waiting','artifacts','price','toolkit','badges'];
const baseScenes = ['rhythm','heatmap','class'];
const canary = 'SIGNAL_PRIVATE_CANARY_A440EC2';
const isCut = data => data.cards.some(c => c.insights==='comparison');
const isRpg = data => isCut(data)||data.cards.some(c => c.insights==='badges');
function localUrl(addr) {
  const url = new URL(addr);
  assert.equal(url.protocol,'http:','loopback serve uses HTTP');
  assert.equal(url.hostname,'127.0.0.1','reject non-loopback hosts');
  assert.ok(url.port && !url.search && !url.hash && !url.username && !url.password,'single edition capability URL');
  return url.href;
}
const networkDocument = href => href.startsWith('http:') ? localUrl(href) : '';
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const index = async page => +(await page.locator(active).getAttribute('data-index'));
const bar = async page => +(await page.locator(progress).evaluate(b => b.style.getPropertyValue('--progress')));
const btn = (page, action) => page.locator('#shareControls button[data-action="'+action+'"]');

function fixture(text) {
  const match = text.match(/<script[^>]+id="data"[^>]*>([\s\S]*?)<\/script>/);
  assert.ok(match, 'WRAIPPED payload missing');
  const data = JSON.parse(match[1]);
  assert.equal(data.share?.sample, true, 'Synthetic fixtures only: refuse to export private report');
  return data;
}

async function setup(browser, options={}, served='') {
  const context = await browser.newContext({ offline:!served, acceptDownloads:true, serviceWorkers:'block', ...options });
  const errors = [], external = [];
  await context.route(/^https?:/, route => {
    const req=route.request();
    if (req.url()===served && req.isNavigationRequest() && req.method()==='GET') return route.continue();
    // Do not write capability tokens or arbitrary query strings to the report.
    external.push(new URL(req.url()).origin);
    return route.abort();
  });
  const page = await context.newPage();
  page.setDefaultTimeout(5000);
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', e => { if (e.type()==='error') errors.push(e.text()); });
  return { context, page, checkClean:() => {
    assert.deepEqual(external, [], 'External HTTP(S) requests');
    assert.deepEqual(errors, [], 'Browser emitted runtime/console errors');
  } };
}

async function goto(page, href) {
  const response=await page.goto(href);
  assert.equal(response.status(),200,'edition returned HTTP 200');
  await page.evaluate(() => document.fonts.ready);
  return response;
}
async function matchServedFixture(browser,href,digest) {
  const {context,page,checkClean}=await setup(browser,{javaScriptEnabled:false},networkDocument(href));
  try {
    const response=await goto(page,href);
    assert.equal(sha(await response.body()),digest,'served bytes match the synthetic file');
    const headers=response.headers();
    assert.match(headers['content-security-policy']||'',/connect-src 'none'/);
    assert.equal(headers['cache-control'],'no-store');
    checkClean();
  } finally { await context.close(); }
}
async function chapter(page, i) {
  await page.locator('#menu').click();
  await page.locator('#overviewList button').nth(i).click();
  await page.waitForFunction(([selector,i]) => Number(document.querySelector(selector)?.dataset.index)===i,[active,i]);
}

function pngDimensions(bytes, label, expected) {
  assert.equal(bytes.subarray(0,8).toString('hex'),'89504e470d0a1a0a',label + ': PNG signature');
  const png = PNG.sync.read(bytes);
  assert.deepEqual([png.width,png.height],expected,label + ': pixels');
  const palette=new Set(), bands=[new Set(),new Set(),new Set(),new Set()];
  let opaque=0, sampled=0;
  for(let y=5; y<png.height; y+=17) for(let x=5; x<png.width; x+=19){
    const i=4*(y*png.width+x);
    const color=(png.data[i]<<16)|(png.data[i+1]<<8)|png.data[i+2];
    palette.add(color); bands[Math.min(3,Math.floor(y*4/png.height))].add(color);
    if(png.data[i+3]===255) opaque++;
    sampled++;
  }
  assert.ok(palette.size>25 && bands.slice(0,3).every(b=>b.size>5) && opaque/sampled>.95, label+': opaque composition, not a blank/mostly transparent PNG');
}
async function screenshot(page,out,name){
  await page.screenshot({path:path.join(out,name+'.png'),animations:'disabled'});
}
async function contactSheet(out,files,name,columns,tileWidth) {
  // Unretouched QA captures, fit to a contact sheet with one fixed margin.
  const cards=await Promise.all(files.map(async file=>PNG.sync.read(await fs.readFile(path.join(out,file)))));
  const tileHeight=Math.round(cards[0].height*tileWidth/cards[0].width);
  const gap=12, rows=Math.ceil(cards.length/columns);
  const sheet=new PNG({width:columns*tileWidth+(columns+1)*gap,height:rows*tileHeight+(rows+1)*gap});
  for(let k=0;k<sheet.data.length;k+=4){
    sheet.data[k]=10;sheet.data[k+1]=15;sheet.data[k+2]=27;sheet.data[k+3]=255;
  }
  cards.forEach((card,j)=>{
    assert.equal(card.height*cards[0].width,cards[0].height*card.width,'QA contact sheet requires one image ratio');
    const left=gap+(j%columns)*(gap+tileWidth), top=gap+Math.floor(j/columns)*(gap+tileHeight);
    for(let y=0;y<tileHeight;y++){
      const sy=Math.min(card.height-1,Math.floor((y+.5)*card.height/tileHeight));
      for(let x=0;x<tileWidth;x++){
        const sx=Math.min(card.width-1,Math.floor((x+.5)*card.width/tileWidth));
        const source=(sy*card.width+sx)*4,dest=((top+y)*sheet.width+left+x)*4;
        sheet.data[dest]=card.data[source];sheet.data[dest+1]=card.data[source+1];sheet.data[dest+2]=card.data[source+2];
      }
    }
  });
  await fs.writeFile(path.join(out,name),PNG.sync.write(sheet),{flag:'wx'});
}
function touch(client,x,y,mode){
  return client.send('Input.dispatchTouchEvent',{type:mode,touchPoints:mode==='touchEnd'?[]:[{x,y}]});
}

// Pin down the interaction contract, not just a still of the final scene.
async function undertow(page,card,out,vw) {
  const turn=await page.evaluate(()=>{
    document.querySelector('#next').click();
    const slide=document.querySelector('.slide.active');
    slide.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,isPrimary:true,pointerId:991}));
    return [...document.querySelectorAll('.wave-ink,.arriving')].map(e=>{
      const a=e.getAnimations().find(a=>a.effect.getKeyframes()[0].clipPath);
      return [a.effect.getTiming().duration,a.effect.getKeyframes()[0].clipPath.split(',')[0]];
    });
  });
  assert.equal(turn.length,3,'next sheet plus two ink edges');
  for(const [ms,start] of turn){assert.equal(ms,460);assert.match(start,/^polygon\(0(?:px|%)? 0%$/)}
  const pose=()=>page.evaluate(()=>{
    const meadow=document.querySelector('.active .field-negative');
    return [document.querySelector('.active .metric-value')?.textContent,
      getComputedStyle(meadow).scale, getComputedStyle(document.querySelector('.arriving')).clipPath,
      meadow.getAnimations().find(a=>a.animationName==='settle-field')?.playState];
  });
  await delay(80);
  const a=await pose();
  assert.equal(a[3],'paused','meadow pauses on hold');
  await delay(255);
  assert.deepEqual(await pose(),a,'holding freezes wave, meadow and counter');
  await page.evaluate(()=>window.dispatchEvent(new PointerEvent('pointerup',{isPrimary:true,pointerId:991})));
  await page.waitForFunction(()=>!document.querySelector('.turning'));
  assert.equal(await index(page),1);
  assert.equal(await page.locator('.active .field-negative').evaluate(e=>e.getAnimations().find(a=>a.animationName==='settle-field')?.effect.getTiming().duration),1700);
  await page.waitForFunction(raw=>document.querySelector('.active .metric-value').textContent===raw,card.metric);
  await page.waitForFunction(()=>document.querySelector('.active .field-negative').getAnimations().every(x=>x.playState==='finished'));
  await screenshot(page,out,vw+'-cycle');
  const reverse=await page.evaluate(()=>{
    const click=id=>document.querySelector('#'+id).click();
    click('prev');
    const start=document.querySelector('.arriving').getAnimations().find(a=>a.effect.getKeyframes()[0].clipPath).effect.getKeyframes()[0].clipPath;
    click('next');
    return [start.split(',')[0], document.querySelectorAll('.printing,.turning,.outgoing,.arriving').length];
  });
  assert.match(reverse[0],/^polygon\(0(?:px|%)? 100%$/,'reverse reveals from bottom');
  assert.equal(reverse[1],0,'interrupt leaves no stale layers');
  await page.locator('#prev').click();
  await page.waitForFunction(()=>!document.querySelector('.turning'));
  assert.equal(await index(page),0);
}

async function player(browser,href,out,mobile,data,boundSignal) {
  const vw=mobile?390:1440, vh=mobile?844:900;
  const { context,page,checkClean }=await setup(browser,{viewport:{width:vw,height:vh},isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1},networkDocument(href));
  try {
    await page.addInitScript(() => {
      window._audioStarts=0;window._contexts=[];window._tones=0;
      const AC=window.AudioContext||window.webkitAudioContext;
      if(AC){
        const TracedAudioContext = class extends AC {
          constructor(...args){ super(...args); window._audioStarts++; window._contexts.push(this); }
          createOscillator(){ window._tones++; return super.createOscillator(); }
        };
        if (window.AudioContext) window.AudioContext=TracedAudioContext;
        if (window.webkitAudioContext) window.webkitAudioContext=TracedAudioContext;
      }
    });
    await goto(page,href);
    assert.equal(await index(page),0,'cover starts active');
    assert.equal(await page.locator('#pause').getAttribute('aria-pressed'),'false','manual playback default');
    assert.equal(await page.locator('#sound').getAttribute('aria-pressed'),'true','sound is armed on first visit');
    assert.equal(await page.evaluate(()=>window._audioStarts),0,'no AudioContext without activation');
    const strip=await page.locator('#progress').boundingBox();
    assert.ok(strip && strip.y<vh*.18,'segmented progress at top');
    assert.equal(await page.locator('#progress button').count(),data.cards.length);
    await screenshot(page,out,vw+'-cover');
    if(data.cards[1]?.layout==='cycle'&&data.cards[1].kind==='metric')await undertow(page,data.cards[1],out,vw);

    const x=vw*.87, left=vw*.13,y=vh*.53;
    if(mobile) await page.touchscreen.tap(x,y);
    else await page.mouse.click(x,y);
    assert.equal(await index(page),1,mobile?'right tap advances':'right click advances');
    await page.waitForFunction(()=>!document.querySelector('.slide.active.arriving'));
    if(mobile) await page.touchscreen.tap(left,y);
    else await page.mouse.click(left,y);
    assert.equal(await index(page),0,mobile?'left tap returns':'left click returns');
    await page.waitForFunction(()=>!document.querySelector('.slide.active.arriving'));
    await page.keyboard.press('ArrowRight');
    assert.equal(await index(page),1,'keyboard advances');
    await page.keyboard.press('ArrowLeft');
    assert.equal(await index(page),0,'keyboard reverses');
    const cover=page.locator(active);
    if(await cover.evaluate(s=>s.scrollHeight-s.clientHeight>7)) {
      await cover.evaluate(s=>s.scrollTop=s.scrollHeight-s.clientHeight);
      await delay(700);
    }

    // Timed advancement runs from genuine UI activation, not programmatic tick calls.
    await page.locator('#pause').click();
    assert.equal(await page.locator('#pause').getAttribute('aria-pressed'),'true');
    const b0=await bar(page);
    await page.waitForFunction(([sel,b])=>+document.querySelector(sel)?.style.getPropertyValue('--progress')>b+.008,[progress,b0]);
    const client=mobile?await context.newCDPSession(page):null;
    if(mobile) await touch(client,x,y,'touchStart'); else { await page.mouse.move(x,y); await page.mouse.down(); }
    const beforeHold=await bar(page);
    await delay(540);
    assert.ok(Math.abs((await bar(page))-beforeHold)<.004,'hold pauses progress');
    if(mobile) await touch(client,x,y,'touchEnd'); else await page.mouse.up();
    assert.equal(await index(page),0,'long hold does not turn the page');
    await page.waitForFunction(([sel,b])=>+document.querySelector(sel)?.style.getPropertyValue('--progress')>b+.008,[progress,beforeHold]);
    await page.waitForFunction(sel=>Number(document.querySelector(sel)?.dataset.index)===1,active,{timeout:27000});
    if ((await page.locator('#pause').getAttribute('aria-pressed'))==='true') await page.locator('#pause').click();
    assert.equal(await page.evaluate(()=>window._audioStarts),1,'trusted first navigation starts one score');
    await page.waitForFunction(()=>window._audioStarts===1&&window._contexts[0].state==='running'&&window._tones>=1);
    assert.equal(await page.locator('#sound').getAttribute('aria-pressed'),'true');
    await page.locator('#sound').click();
    assert.equal(await page.locator('#sound').getAttribute('aria-pressed'),'false','manual mute');
    await page.waitForFunction(()=>window._contexts[0].state==='suspended');

    const quiz=page.locator('.slide.layout-quiz').first();
    assert.ok(await quiz.count(),'fixture includes quiz');
    const q=+(await quiz.getAttribute('data-index'));
    await chapter(page,q);
    await screenshot(page,out,vw+'-quiz');
    const choices=page.locator(active+' .quiz-choice');
    assert.ok(await choices.count()>=2,'interactive quiz choices');
    const quizStatus=page.locator(active+' .quiz-feedback [role="status"]');
    assert.equal((await quizStatus.textContent()).trim(),'','no spoiler before the guess');
    await page.locator('#pause').click();
    const beforeQuiz=await bar(page);
    await delay(300);
    assert.equal(await bar(page),beforeQuiz,'unanswered quiz gates autoplay');
    const answer=String(data.cards[q+1]?.metric);
    const correct=data.cards[q].items.findIndex(o=>String(o.value)===answer);
    assert.ok(correct>=0,'Quiz answer must match collector-bound answer card');
    const guess=mobile?(correct+1)%3:correct;
    if(mobile) await choices.nth(guess).tap();
    else {
      await choices.nth(guess).click();
      await page.waitForFunction(()=>document.querySelector('#confetti')?.width>0);
    }
    assert.ok((await quizStatus.innerText()).includes(answer),'feedback shows measured answer after either a correct or a wrong guess');
    await page.locator(active+' .quiz-next').click();
    assert.equal(await index(page),q+1,'answer chapter follows quiz');
    const expected=data.cards[q+1];
    if(expected?.metric) {
      const current=page.locator(active+' .metric-value');
      await page.waitForFunction(([selector,m])=>document.querySelector(selector)?.textContent.replace(/[^\d]/g,'')===String(m).replace(/[^\d]/g,''),[active+' .metric-value',expected.metric]);
      assert.equal((await current.innerText()).replace(/[^\d]/g,''),String(expected.metric).replace(/[^\d]/g,''));
    }
    if ((await page.locator('#pause').getAttribute('aria-pressed'))==='true') await page.locator('#pause').click();

    const details=page.locator('.slide .deep-dive').first();
    assert.ok(await details.count(),'fixture includes a disclosure');
    const di=await details.evaluate(d=>Number(d.closest('.slide').dataset.index));
    await chapter(page,di);
    assert.equal(await details.evaluate(d=>d.open),false,'details collapsed at both widths');
    await details.locator('summary').click();
    await page.waitForFunction(sel=>document.querySelector(sel)?.open,active+' .deep-dive');
    await page.locator('#pause').click();
    const beforeDetails=await bar(page);
    await delay(400);
    assert.equal(await bar(page),beforeDetails,'opened detail gates autoplay');
    await screenshot(page,out,vw+'-open-detail');
    await page.locator('#pause').click();
    await page.keyboard.press('Escape');
    assert.equal(await details.evaluate(d=>d.open),false,'Escape closes detail');

    const scroll=[],palette=new Set(), shots=[];
    const rpg=isRpg(data);
    const required=isCut(data)?['comparison','terminal','autopilot','busiest','waiting','price','badges']:(rpg?newScenes:[]);
    const keySlides=[...baseScenes,...required].map(k=>'layout-'+k);
    if(isCut(data))assert.equal(data.cards.length,20,'rhythm fixture stays inside the issue budget');
    const seen=new Set();
    for(let i=0;i<data.cards.length;i++){
      await chapter(page,i);
      await page.waitForFunction(()=>!document.querySelector('.slide.active.arriving'));
      const slide=page.locator(active);
      const geometry=await slide.evaluate(s=>({
        horizontally:s.scrollWidth-s.clientWidth,
        document:document.documentElement.scrollWidth-innerWidth,
        scroll:s.scrollHeight-s.clientHeight,
        details:[...s.querySelectorAll('.deep-dive')].every(d=>!d.open),
        classes:[...s.classList],
        current:s.getAttribute('aria-hidden')!=='true'&&!s.inert,
        ink:getComputedStyle(s).color, paper:getComputedStyle(s).backgroundColor,
        clip:getComputedStyle(s).overflowX,
        clippedText:[...s.querySelectorAll('.headline,.body,.story-rubric,.signal-visual output,.signal-visual :is(h2,h3,dd,dt,li,p,small),.share-controls button,.share-page-title')].filter(el=> {
          if(!el.getClientRects().length)return false;
          const box=el.getBoundingClientRect();
          const envelope=s.getBoundingClientRect();
          return box.width>0 && (box.left<envelope.left-1 || box.right>envelope.right+1);
        }).map(el=>el.className || el.nodeName)
      }));
      assert.ok(geometry.document<=2 && geometry.details && geometry.current && !geometry.clippedText.length && (geometry.horizontally<=2 || ['hidden','clip'].includes(geometry.clip)),JSON.stringify({vw,i,geometry}));
      const luminance=color=>{
        const values=color.match(/\d+(?:\.\d+)?/g).slice(0,3).map(n=>Number(n)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
        return .2126*values[0]+.7152*values[1]+.0722*values[2];
      };
      const pair=[luminance(geometry.ink),luminance(geometry.paper)].sort((a,b)=>a-b);
      assert.ok((pair[1]+.05)/(pair[0]+.05)>=4.5,'Nominal background/body contrast too low: chapter '+i);
      palette.add(geometry.paper);
      if(geometry.scroll>2) scroll.push({chapter:i+1,kicker:data.cards[i].kicker,pixels:geometry.scroll});
      const key=keySlides.find(k=>geometry.classes.includes(k));
      if(key){
        seen.add(key);
        if(key==='layout-class') {
          const plate=slide.locator('.crest');
          assert.equal(await plate.count(),1);
          assert.equal(await plate.getAttribute('data-rarity'),data.share.signal.rarity);
          assert.equal(await plate.getAttribute('data-role'),data.share.signal.class_id);
          const model=plate.locator('.crest-object');
          assert.equal(await model.getAttribute('data-form'),data.share.signal.class_id);
          assert.match(await model.getAttribute('src'),/^data:image\/webp;base64,/);
          assert.equal(await model.evaluate(async img=>{await img.decode();return img.naturalWidth}),960);
          assert.equal(await slide.locator('.rpg-medal,.rpg-matrix,progress,[data-xp]').count(),0);
          assert.doesNotMatch(await slide.innerText(),/\b(XP|LVL|LEVEL)\b/i);
        } else if (['layout-rhythm','layout-heatmap'].includes(key)) {
          const n=key==='layout-rhythm'?24:((data.year%4===0&&data.year%100!==0)||data.year%400===0?366:365);
          const values=await slide.locator('[data-bin]').evaluateAll(nodes=>nodes.map(el=>Number(el.dataset.bin)));
          const isRhythm=key==='layout-rhythm';
          assert.equal(values.length,n,'visual has one bin for each time interval');
          if(boundSignal) assert.deepEqual(values,boundSignal[isRhythm?'hours':'days'],'all displayed counts exactly match the collector fixture');
          else{
            assert.equal(values.reduce((accum,v)=>accum+v,0),2588,'fixture prompt total');
            const peak=Math.max(...values);
            assert.equal(peak,isRhythm?705:56,'fixture peak count');
            assert.equal(values.indexOf(peak),isRhythm?23:213,'fixture peak hour/date');
          }
          const scrub=slide.locator('.signal-visual input[type=range]');
          assert.equal(await scrub.count(),1,'native keyboard-accessible scrub control');
          const output=slide.locator('.signal-visual output');
          const prev=await output.innerText();
          const control=await scrub.evaluate(e=>({value:e.value,min:e.min,max:e.max}));
          await scrub.focus();
          await page.keyboard.press(control.value===control.min?'End':'Home');
          await page.waitForFunction(([selector,prev])=>document.querySelector(selector)?.textContent.trim()!==prev.trim(),[active+' .signal-visual output',prev]);
          assert.equal(await index(page),i,'scrubbing stays in the chart');
          assert.ok(await output.isVisible(),'scrub value is visible in an output');
        }
        if (key==='layout-comparison'){
          const rows=await slide.locator('.mix li').allTextContents();
          assert.equal(rows.length,3,'compare all three simulated agents');
          for(const who of ['Claude Code','Codex','Antigravity'])assert.ok(rows.some(x=>x.includes(who)&&x.includes('%')),who);
        }
        if(rpg && required.includes(key.replace(/^layout-/,''))) {
          assert.equal(await slide.locator('.signal-visual').count(),1,key+' has a rendered metric panel');
          const labels=(await slide.locator('.signal-visual').innerText()).trim();
          assert.ok(labels.length>12,key+' has real rendered data, not a blank panel');
          if(key==='layout-busiest'){
            assert.equal(await slide.locator('.day-spectrum .record').count(),1,'one measured peak');
            assert.ok(await slide.locator('.day-spectrum i').count()<=15,'bounded window');
            assert.match(labels,/сесси|session/i);
          }
          if(key==='layout-badges'){
            const badges=await slide.locator('[data-badge]').evaluateAll(items=>items.map(e=>[e.dataset.badge,e.dataset.unlocked]));
            assert.ok(badges.length>=20&&badges.length<=25,'full RPG badge catalogue');
            assert.equal(new Set(badges.map(x=>x[0])).size,badges.length,'unique badge IDs');
            assert.ok(badges.every(([,unlocked])=>['0','1'].includes(unlocked)),'binary observed badge state');
            assert.ok(badges.some(([,unlocked])=>unlocked==='1'),'fixture earns at least one badge');
            assert.ok(badges.some(([,unlocked])=>unlocked==='0'),'fixture does not falsely earn every badge');
            assert.equal(await slide.locator('.rpg-locked').count(),0,'badge status lives on each button, never in a second list');
          }
        }
        // Capture authored peak state, not the range value selected by the interaction test.
        if (['layout-rhythm','layout-heatmap'].includes(key)) {
          const selected=slide.locator('.signal-visual input[type=range]');
          const peak=await selected.getAttribute('value');
          await selected.evaluate((e,value)=>{e.value=value;e.dispatchEvent(new Event('input',{bubbles:true}));},peak);
          await slide.evaluate(s=>s.scrollTop=0);
        }
        const snap=vw+'-'+key;
        await screenshot(page,out,snap);
        shots.push(snap+'.png');
        if(geometry.scroll>2 && rpg){
          await slide.evaluate(s=>s.scrollTop=s.scrollHeight-s.clientHeight);
          await screenshot(page,out,snap+'-bottom');
        }
      } else if (rpg && ['layout-eras','layout-meme'].some(x=>geometry.classes.includes(x))) {
        await screenshot(page,out,vw+'-'+geometry.classes.find(x=>['layout-eras','layout-meme'].includes(x)));
      }
    }
    assert.deepEqual([...seen].sort(),keySlides.sort(),'fixture exercises all SIGNAL insight types');
    if(rpg){
      assert.ok(await page.locator('.layout-eras').count(),'Project Eras remain in the synthetic story');
      const original=page.locator('.template-signal_spin img');
      assert.ok(await original.count(),'The original meme is embedded');
      assert.match(await original.first().getAttribute('src'),/^data:image\/svg\+xml;base64,/,'Only original offline art expected for SIGNAL fixture meme');
      assert.equal(await original.first().evaluate(img=>img.complete&&img.naturalWidth>0),true,'original art decoded');
    }
    assert.ok(palette.size>=6,'use at least six genuinely distinct rendered backgrounds');

    const studio=page.locator('#shareCanvas');
    const chosen=page.locator(variants+'[aria-pressed=true]');
    const initial=await chosen.getAttribute('data-poster');
    await studio.scrollIntoViewIfNeeded();
    const freshBox=await studio.boundingBox();
    assert.ok(freshBox && freshBox.width>140 && freshBox.height>170,'readable active preview');
    if(mobile){
      const tc=await context.newCDPSession(page);
      const mid=freshBox.y+freshBox.height*.52;
      await touch(tc,freshBox.x+freshBox.width*.8,mid,'touchStart');
      await touch(tc,freshBox.x+freshBox.width*.51,mid,'touchMove');
      await touch(tc,freshBox.x+freshBox.width*.2,mid,'touchMove');
      await touch(tc,0,0,'touchEnd');
      assert.notEqual(await chosen.getAttribute('data-poster'),initial,'touch coverflow swipe');
    }else{
      await studio.focus();
      await page.keyboard.press('ArrowRight');
      assert.notEqual(await chosen.getAttribute('data-poster'),initial,'keyboard coverflow stays on studio');
      assert.equal(await index(page),data.cards.length-1);
      await page.keyboard.press('ArrowLeft');
      assert.equal(await chosen.getAttribute('data-poster'),initial);
      const wing=page.locator('.studio-wing[data-dir="1"]');
      await wing.click();
      assert.notEqual(await chosen.getAttribute('data-poster'),initial,'clicking the neighbor rotates the coverflow');
      const front=page.locator('.studio-front');
      await page.mouse.move(vw*.45,30);
      const before=await front.evaluate(e=>getComputedStyle(e).transform);
      const p=await studio.boundingBox();
      await page.mouse.move(p.x+p.width*.16,p.y+p.height*.28);
      await page.waitForFunction(([selector,orig])=>getComputedStyle(document.querySelector(selector)).transform!==orig,['.studio-front',before]);
      await page.mouse.move(vw*.45,30);
    }
    await screenshot(page,out,vw+'-studio');
    shots.push(vw+'-studio.png');
    if(rpg) await contactSheet(out,shots,vw+'-overview.png',mobile?4:3,mobile?214:490);
    checkClean();
    return {width:vw,height:vh,chapters:data.cards.length,palette:[...palette],verticalScroll:scroll,screenshots:shots};
  } finally { await context.close(); }
}

async function staticAndReduced(browser,href,data) {
  const s=await setup(browser,{viewport:{width:390,height:844},javaScriptEnabled:false},networkDocument(href));
  try {
    await goto(s.page,href);
    assert.equal(await s.page.locator('.slide:visible').count(),data.cards.length,'all slides readable without JS');
    assert.equal(await s.page.locator('.deep-dive[open]').count(),0,'static details start collapsed');
    if(data.cards[1]?.layout==='cycle'&&data.cards[1].kind==='metric'){
      assert.ok(await s.page.locator('.layout-cycle .field-negative').first().isVisible(),'meadow is static markup');
      assert.equal(await s.page.locator('.layout-cycle .metric-value').first().textContent(),data.cards[1].metric);
    }
    const summary=s.page.locator('.deep-dive summary').first();
    await summary.click();
    assert.equal(await s.page.locator('.deep-dive[open]').count(),1,'native static disclosure works');
    s.checkClean();
  } finally { await s.context.close(); }
  const r=await setup(browser,{viewport:{width:390,height:844},reducedMotion:'reduce'},networkDocument(href));
  try {
    await goto(r.page,href);
    for(let i=0;i<data.cards.length;i++) {
      await chapter(r.page,i);
      const running=await r.page.locator(active).evaluate(s=>s.getAnimations({subtree:true}).filter(a=>a.playState==='running'&&a.effect?.getTiming().duration>30).map(a=>a.animationName||a.transitionProperty||'unnamed'));
      assert.deepEqual(running,[],'reduced motion still animates chapter '+(i+1));
      assert.equal(await r.page.locator('.turning,.arriving,.outgoing,.printing').count(),0);
    }
    const q=await r.page.locator('.slide.layout-quiz').first().getAttribute('data-index');
    await chapter(r.page,+q);
    const correct=data.cards[+q].items.findIndex(o=>String(o.value)===String(data.cards[+q+1].metric));
    assert.ok(correct>=0);
    await r.page.locator(active+' .quiz-choice').nth(correct).click();
    const lit=await r.page.locator('#confetti').evaluateAll(cs=>cs.some(c=>{
      const style=getComputedStyle(c);
      if(!c.width || !c.height || c.hidden || style.display==='none' || style.visibility==='hidden' || +style.opacity===0)return false;
      const ctx=c.getContext('2d');
      return !!ctx?.getImageData(0,0,c.width,c.height).data.some((v,i)=>i%4===3&&v>0);
    }));
    assert.equal(lit,false,'reduced motion draws no confetti');
    r.checkClean();
  } finally { await r.context.close(); }
}

async function download(page){
  const [d]=await Promise.all([page.waitForEvent('download',{timeout:10000}),btn(page,'download').click()]);
  assert.equal(await d.failure(),null,'browser download completed');
  const name=d.suggestedFilename();
  assert.match(name,/^wraipped-[0-9]{4}-[\w.-]+\.png$/i);
  return {name, bytes:await fs.readFile(await d.path())};
}

function assertCollectible(id,labels,data,format){
  const c=data.share.collectibles, title=id+' '+format;
  assert.ok(c,'SYNTHETIC showcase intentionally reviews public collectibles');
  const joined=labels.join(' '), normalized=joined.replace(/\s+/g,' ').toUpperCase();
  const includes=pattern=>assert.match(normalized,pattern,title+': expected collectible visuals');
  assert.doesNotMatch(normalized,/SIGNAL\s*\/\s*CLASS|MON\s*.\s*SUN|ACTIVITY DATES PRIVATE|\b(?:XP|LVL|LEVEL)\b/);
  if(id==='class'){
    assert.ok(normalized.includes(data.share.signal.rarity.toUpperCase()));
    assert.ok(normalized.includes((data.share.signal.archetype||data.share.signal.class_name).toUpperCase()));
    assert.doesNotMatch(normalized,/\b(XP|LVL|LEVEL)\b/);
    assert.ok(!('level' in c)&&!('stars' in c)&&!('modifier' in c));
    assert.equal(c.facts.length,3,'showcase deliberately selects three clear highlights');
    c.facts.forEach(f=>assert.ok(normalized.includes(f.toUpperCase()),title+': reviewed sticker rendered'));

  }else if(id==='terminal'){
    if(isCut(data))assert.ok(!/OBSERVED PATCH LINES/.test(normalized));
    else{
    includes(/OBSERVED PATCH LINES/);
    assert.ok(joined.includes('+'+c.added.toLocaleString('en-US')),title+': reviewed added lines shown');
    assert.ok(joined.includes('−'+c.removed.toLocaleString('en-US')),title+': reviewed removed lines shown');
    }
    includes(/█/);
    includes(/TOP TOOL CATEGORIES/);
  }else if(id==='meme'&&isCut(data)){
    assert.equal(data.share.echo,'signal_spin'); includes(/FOLLOW-UP MESSAGES/); includes(/ANOTHER ROUND/);
    assert.ok(!data.share.meme,'the private fixture template is not an export source');
  }else if(id==='grid'&&isCut(data)){
    includes(/ACTIVE DAYS/); includes(/WEEKS.*IN ALL/);
    assert.ok(!c.year_shape&&!c.hour_shape,'the neutral calendar carries no series');
  }else if(id==='grid'){
    includes(/YEAR GRID/);
    includes(/LOCAL DAYS WITH RECORDS/);
    includes(/RELATIVE ACTIVITY/);
    assert.ok(c.year_shape.length===365||c.year_shape.length===366);
  }
}
async function exportsQA(browser,href,out,data,expectMeme,mobile=false) {
  const rpg=isRpg(data), inject=!rpg||mobile;
  const {context,page,checkClean}=await setup(browser,{
    viewport:mobile?{width:390,height:844}:{width:1440,height:900},
    deviceScaleFactor:1,isMobile:mobile,hasTouch:mobile,reducedMotion:'reduce'
  },networkDocument(href));
  try{
    await page.addInitScript(({inject,canary})=>{
      if(inject){
        // Insert canaries before player initialization, without altering the reviewed share object.
        const parse=JSON.parse;
        JSON.parse=function(str,...args){
          const value=parse.call(this,str,...args);
          const dataNode=document.getElementById('data');
          if(str===dataNode?.textContent && value?.share?.sample===true){
            const privateExtra={title:canary,commands:[{label:canary,value:979797}],x:[canary]};
            value._signal=privateExtra;value.x=privateExtra;
            value.cards[0].title=canary;value.cards[0]._signal=privateExtra;
            dataNode.dataset.qaCanary='injected';
          }
          return value;
        };
      }
      const drawLog=new WeakMap();
      const p=CanvasRenderingContext2D.prototype;
      for(const key of ['fillText','strokeText']){
        const original=p[key];
        p[key]=function(value,...args){
          const log=drawLog.get(this.canvas)||[];
          log.push(String(value)); drawLog.set(this.canvas,log);
          return original.call(this,value,...args);
        };
      }
      window._pngDrawClaims=[];
      for(const key of ['toBlob','toDataURL']){
        const original=HTMLCanvasElement.prototype[key];
        HTMLCanvasElement.prototype[key]=function(...args){
          if(this.width>=1080 && this.height>=900) window._pngDrawClaims.push({
            width:this.width,height:this.height,text:drawLog.get(this)||[]
          });
          return original.apply(this,args);
        };
      }
    },{inject,canary});
    await goto(page,href);
    if(inject) assert.equal(await page.locator('#data').getAttribute('data-qa-canary'),'injected','private payload canary reached the player');
    await chapter(page,data.cards.length-1);
    const buttons=page.locator(variants);
    const labels=(await buttons.allTextContents()).map(s=>s.trim());
    const keys=await buttons.evaluateAll(nodes=>nodes.map(b=>b.dataset.poster));
    assert.deepEqual(keys,data.share.echo||data.share.meme?['class','meme','grid','summary','terminal']:['class','grid','summary','terminal'],
      'five reviewed designs, with a drawn comic and unmarked civil calendar unless expressly cleared');
    assert.equal(new Set(labels).size,labels.length,'each variant has distinct name');
    if(inject) await page.locator('.slide:not(.share) .headline').first().evaluate((h,c)=>{h.textContent=c;},canary);
    const hashes=new Set(), rendered=[];
    const activate=b=>mobile?b.tap():b.click();
    for (let j=0;j<labels.length;j++) {
      await activate(buttons.nth(j));
      assert.equal(await buttons.nth(j).getAttribute('aria-pressed'),'true','selected variant announced');
      for (const [fmt,size] of Object.entries(dims)) {
        const format=page.locator('#shareControls .formats button[data-format="'+fmt+'"]');
        await activate(format);
        assert.equal(await format.getAttribute('aria-pressed'),'true','selected format announced');
        if(fmt==='4:5' || (rpg&&!mobile&&fmt==='9:16')) await screenshot(page,out,
          (mobile?'mobile-':'')+'studio-'+keys[j]+(fmt==='4:5'?'':'-9x16'));
        const priorClaims=await page.evaluate(()=>window._pngDrawClaims.length);
        const {name,bytes}=await download(page);
        const claim=await page.evaluate(n=>window._pngDrawClaims.slice(n).at(-1),priorClaims);
        assert.ok(claim,labels[j]+' '+fmt+': text/privacy instrumentation saw an actual export canvas');
        assert.equal(claim.width,size[0]);
        assert.equal(claim.height,size[1]);
        const joined=claim.text.join(' ').toUpperCase();
        assert.match(joined,/SYNTHETIC/,labels[j]+': visible demo disclosure drawn into PNG');
        assert.match(joined,/GITHUB\.COM\/OMDECKU\/WRAIPPED/,labels[j]+': repository credit drawn into PNG');
        assert.ok(!joined.includes(canary) && !joined.includes('979797'),labels[j]+': no injected private canary in PNG');
        if(keys[j]==='summary'){
          assert.match(joined,/Prompts/i);
          assert.doesNotMatch(joined,/Sessions|Messages \/ session\b/i);
        }
        if(keys[j]==='terminal')assert.doesNotMatch(joined,/Messages \/ active day|One-word prompts|^Prompts$/i);
        if(rpg) assertCollectible(keys[j],claim.text,data,fmt);
        pngDimensions(bytes,labels[j]+' '+fmt,size);
        const digest=sha(bytes);
        assert.ok(!hashes.has(digest),'unique rendering: '+name);
        hashes.add(digest);
        if(!mobile) await fs.writeFile(path.join(out,name),bytes,{flag:'wx'});
        rendered.push({poster:keys[j],label:labels[j],format:fmt,file:name,dimension:size,bytes:bytes.length,sha256:digest});
      }
    }
    if(rpg && !mobile) for(const format of ['4:5','9:16'])
      await contactSheet(out,rendered.filter(x=>x.format===format).map(x=>x.file),
        'deck-'+format.replace(':','x')+'-overview.png',4,320);
    checkClean();
    return rendered;
  } finally { await context.close(); }
}

async function clipboard(browser,url,data,virtual=true,references=[]) {
  const target=new URL(localUrl(url));
  const { context,page,checkClean }=await setup(browser,{viewport:{width:1440,height:900}},target.href);
  try{
    // Do not touch the user's desktop clipboard. Real Clipboard API tests require a test-only OS session.
    if(!virtual) await context.grantPermissions(['clipboard-read','clipboard-write'],{origin:target.origin});
    await page.addInitScript(virtual=>{
      window._clip={writes:[]};
      window._intents=[];
      document.addEventListener('click',e=>{
        const link=e.target.closest?.('a');
        if(link?.href.startsWith('https://x.com/intent/')){ e.preventDefault(); window._intents.push(link.href); }
      },true);
      if(!virtual)return;
      class FakeItem {
        constructor(map){ this.map=map; this.types=Object.keys(map); }
        getType(type){ return Promise.resolve(this.map[type]); }
      }
      window.ClipboardItem=FakeItem;
      const clipboard={
        data:[], text:'',
        async write(items){this.data=items; window._clip.writes.push('image');},
        async writeText(s){this.text=s; window._clip.writes.push('text');},
        async read(){return this.data;}, async readText(){return this.text;}
      };
      Object.defineProperty(navigator,'clipboard',{value:clipboard,configurable:true});
    },virtual);
    const response=await page.goto(url);
    assert.equal(response.status(),200);
    const remote=fixture(await response.text());
    assert.deepEqual(remote.share,data.share,'localhost test must serve this synthetic fixture');
    assert.equal(await page.evaluate(()=>isSecureContext),true,'clipboard origin must be trustworthy');
    await chapter(page,data.cards.length-1);
    await page.locator('#shareControls .formats button[data-format="9:16"]').click();
    await btn(page,'share').click();
    await page.waitForFunction(async()=>!!(await navigator.clipboard.read()).some(item=>item.types.includes('image/png'))).catch(e=>{throw new Error('clipboard PNG unavailable: '+e.message);});
    const bytes=Buffer.from(await page.evaluate(async()=>{
      const item=(await navigator.clipboard.read()).find(i=>i.types.includes('image/png'));
      return [...new Uint8Array(await (await item.getType('image/png')).arrayBuffer())];
    }));
    pngDimensions(bytes,'clipboard PNG',dims['9:16']);
    const poster=await page.locator(variants+'[aria-pressed=true]').getAttribute('data-poster');
    const vertical=references.find(x=>x.poster===poster&&x.format==='9:16');
    if(vertical) assert.equal(sha(bytes),vertical.sha256,'virtual clipboard matches the reviewed PNG download');
    await btn(page,'copy').click();
    assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),data.share.caption);
    const x=btn(page,'post');
    if(await x.count()){
      const writes=virtual?await page.evaluate(()=>window._clip.writes.length):0;
      await x.click();
      if(virtual) await page.waitForFunction(k=>window._clip.writes.length>k,writes);
      const intent=await page.evaluate(()=>window._intents.at(-1));
      assert.ok(intent,'X draft intent intercepted before navigation');
      assert.equal(new URL(intent).searchParams.get('text'),data.share.caption);
      if(virtual) {
        const xPng=Buffer.from(await page.evaluate(async()=>{
          const item=(await navigator.clipboard.read()).find(row=>row.types.includes('image/png'));
          return [...new Uint8Array(await (await item.getType('image/png')).arrayBuffer())];
        }));
        pngDimensions(xPng,'X clipboard PNG',dims['16:9']);
        const horizontal=references.find(x=>x.poster===poster&&x.format==='16:9');
        if(horizontal) assert.equal(sha(xPng),horizontal.sha256,'X PNG matches the reviewed PNG download');
      }
    }
    checkClean();
    return virtual?'virtualized clipboard via real localhost feature UI; no OS clipboard access':'actual Clipboard API in a test-only OS session';
  } finally {await context.close();}
}

async function main(){
  const [html,outPath,...flags]=process.argv.slice(2);
  assert.ok(html&&outPath,'Usage: node tests/signal_browser.cjs synthetic.html NEW-output-folder [--served http://127.0.0.1:PORT/... ] [--stats synthetic-stats.json] [--meme] [--clipboard http://127.0.0.1:PORT/... ] [--player-only|--exports-only]');
  const source=await fs.readFile(path.resolve(html));
  const data=fixture(source.toString('utf8')),fileUrl=pathToFileURL(path.resolve(html)).href,out=path.resolve(outPath);
  const servedIndex=flags.indexOf('--served');
  const href=servedIndex>=0?localUrl(flags[servedIndex+1]):fileUrl;
  const rpg=isRpg(data);
  assert.ok(!rpg||networkDocument(href),'RPG QA requires offline loopback --serve, not just file://');
  const meme=flags.includes('--meme')||rpg;
  assert.ok(source.length<=2500000,'synthetic HTML must stay within the 2.5 MB offline budget');
  let boundSignal;
  const statsIndex=flags.indexOf('--stats');
  if(statsIndex>=0){
    const fixtureStats=JSON.parse(await fs.readFile(flags[statsIndex+1],'utf8'));
    assert.equal(fixtureStats.synthetic_demo,true,'only read an explicitly synthetic stats fixture');
    assert.equal(fixtureStats.year,data.year);
    boundSignal=fixtureStats.signal;
  }
  await fs.mkdir(out); // Refuse to overwrite any existing artifacts.
  const browser=await chromium.launch(process.env.CHROME ? { executablePath:process.env.CHROME,headless:true } : { channel:'chrome',headless:true });
  try {
    const report={chrome:browser.version(),path:path.resolve(html),htmlBytes:source.length,htmlSha256:sha(source),
      mode:networkDocument(href)?'loopback served':'offline file'};
    if(networkDocument(href)) await matchServedFixture(browser,href,report.htmlSha256);
    if(!flags.includes('--exports-only')&&!flags.includes('--clipboard-only')){
      report.viewports=[];
      // Serial contexts preserve foreground focus, which autoplay correctly needs.
      for (const mobile of [false,true]) {
        const result=await player(browser,href,out,mobile,data,boundSignal);
        report.viewports.push(result);
        console.log('PASS player',result.width+'×'+result.height);
      }
      await staticAndReduced(browser,fileUrl,data);
      report.reducedMotionAndNoJs='pass via offline file';
    }
    if(!flags.includes('--player-only')&&!flags.includes('--clipboard-only')){
      report.exports=await exportsQA(browser,href,out,data,meme);
      if(rpg){
        const mobile=await exportsQA(browser,href,out,data,meme,true);
        assert.deepEqual(mobile,report.exports,'mobile private-payload-and-DOM canary cannot change any exported image byte');
        report.exportsMobile=mobile.length;
        report.exportPrivacy='all '+mobile.length+' PNG downloads match between clean desktop and private-canary mobile';
      }
    }
    const clip=flags.indexOf('--clipboard');
    const clipboardUrl=clip>=0 ? flags[clip+1] : networkDocument(href);
    if(clipboardUrl) report.clipboard=await clipboard(browser,clipboardUrl,data,
      rpg||process.env.SIGNAL_ISOLATED_CLIPBOARD!=='1',report.exports);
    report.externalHttpRequests=0;
    report.consoleErrors=0;
    const json=JSON.stringify(report,null,2);
    await fs.writeFile(path.join(out,'REPORT.json'),json+'\n',{flag:'wx'});
    console.log(JSON.stringify({chrome:report.chrome,bytes:report.htmlBytes,viewports:report.viewports,exports:report.exports?.length,mobileExports:report.exportsMobile,clipboard:report.clipboard,report:path.join(out,'REPORT.json')}));
  } finally {await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
