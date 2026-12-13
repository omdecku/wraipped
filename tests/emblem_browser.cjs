/* Synthetic-only headless QA: all SIGNAL forms, the viewer, Studio, and real downloads. */
'use strict';
const fs = require('node:fs/promises');
const path = require('node:path');
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { pathToFileURL } = require('node:url');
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
const sharp = dep('sharp');
const dims = { '4:5': [1080, 1350], '16:9': [1600, 900], '9:16': [1080, 1920] };
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const active = '#slides > .slide.active';
const object = 'img.crest-object[data-form]';
const embedded = /^data:image\/(?:webp|svg\+xml);base64,/;
const fixed = { width: 1440, height: 900 };
const checks = [];

async function inspect(file, browser, viewport, output, baseline) {
  const { key, url } = file;
  const name = key + '-' + viewport.width;
  const context = await browser.newContext({
    viewport, offline: true, acceptDownloads: true, serviceWorkers: 'block', reducedMotion: 'reduce',
  });
  const errors = [], external = [];
  try {
    await context.route(/^(https?|wss?):/, route => {
      external.push(new URL(route.request().url()).origin);
      return route.abort();
    });
    const page = await context.newPage();
    page.setDefaultTimeout(7500);
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
    await page.addInitScript(() => {
      const byCanvas = new WeakMap(), byBlob = new WeakMap();
      const P = CanvasRenderingContext2D.prototype, drawImage = P.drawImage, clearRect = P.clearRect;
      const isArt = img => img instanceof HTMLImageElement && /^data:image\/(?:webp|svg\+xml);base64,/.test(img.currentSrc || img.src);
      P.drawImage = function (source, ...rest) {
        const result = drawImage.call(this, source, ...rest);
        if (isArt(source)) {
          const prior = byCanvas.get(this.canvas) || new Set();
          prior.add(source.currentSrc || source.src);
          byCanvas.set(this.canvas, prior);
        }
        return result;
      };
      P.clearRect = function (x, y, w, h) {
        if (x === 0 && y === 0 && w >= this.canvas.width && h >= this.canvas.height) byCanvas.delete(this.canvas);
        return clearRect.call(this, x, y, w, h);
      };
      const toBlob = HTMLCanvasElement.prototype.toBlob;
      HTMLCanvasElement.prototype.toBlob = function (callback, ...rest) {
        const art = [...(byCanvas.get(this) || [])];
        return toBlob.call(this, blob => {
          if (blob) byBlob.set(blob, art);
          callback(blob);
        }, ...rest);
      };
      const makeURL = URL.createObjectURL;
      let savedArt = [];
      URL.createObjectURL = function (blob) {
        if (blob?.type === 'image/png') savedArt = byBlob.get(blob) || [];
        return makeURL.call(this, blob);
      };
      window.__crestQA = {
        previewUses: (canvas, source) => (byCanvas.get(canvas) || new Set()).has(source),
        exportUses: source => savedArt.includes(source),
        reset: () => { savedArt = []; byCanvas.delete(document.getElementById('shareCanvas')); },
      };
    });
    const response = await page.goto(url);
    assert.ok(response?.ok(), name + ': local document loads');
    await page.evaluate(async () => {
      await document.fonts.ready;
      await Promise.all(['900 48px Unbounded','600 24px Golos'].map(font => document.fonts.load(font)));
    });
    const classSlide = page.locator('#slides > .slide.layout-class');
    const studioSlide = page.locator('#slides > .slide.share');
    assert.equal(await classSlide.count(), 1);
    assert.equal(await studioSlide.count(), 1);
    const goto = async slide => {
      const i = Number(await slide.getAttribute('data-index'));
      await page.locator('#progress button').nth(i).click();
      await page.waitForFunction(([selector, index]) => Number(document.querySelector(selector)?.dataset.index) === index, [active, i]);
    };
    await goto(classSlide);
    const crest = page.locator(active + ' .crest[data-role]');
    const img = crest.locator('.crest-dial ' + object);
    assert.equal(await crest.getAttribute('data-role'), key);
    assert.equal(await crest.getAttribute('data-rarity'), file.rarity);
    assert.equal(await img.count(), 1);
    assert.equal(await img.isVisible(),true,'Reduced motion uses a visible still');
    assert.equal(await crest.locator('canvas.crest-motion:visible').count(),0);
    await img.evaluate(el => el.decode());
    const form = await img.getAttribute('data-form'), source = await img.getAttribute('src');
    assert.equal(form, key, 'role-to-model binding');
    assert.match(source, embedded);
    const artHash = sha(Buffer.from(source.split(',')[1], 'base64'));
    if (baseline) assert.equal(artHash, baseline.artHash, name + ': mobile use is same original art');
    const b = await classSlide.evaluate((slide, objectSelector) => {
      function rect(e) { const { top, right, bottom, left, width, height } = e.getBoundingClientRect(); return { top,right,bottom,left,width,height }; }
      const copy = slide.querySelector('.copy');
      return {
        vw: innerWidth, vh: innerHeight, copy: rect(copy), crest: rect(slide.querySelector('.crest')),
        title: rect(copy.querySelector('.headline')), art: rect(slide.querySelector(objectSelector)),
        rarity: rect(slide.querySelector('.crest-mark')),
        imageWidth: slide.querySelector(objectSelector).naturalWidth,
      };
    }, object);
    assert.ok(b.imageWidth >= 200, name + ': image decoded to real art');
    function fits(box) { return box.width > 0 && box.height > 0 && box.left >= -2 && box.top >= -2 &&
      box.right <= b.vw + 2 && box.bottom <= b.vh + 2; }
    for (const label of ['copy', 'crest', 'title', 'art', 'rarity']) {
      assert.ok(fits(b[label]), name + ': outside viewport: ' + label + ' ' + JSON.stringify(b[label]));
    }
    const overlap = Math.min(b.copy.right, b.crest.right) - Math.max(b.copy.left, b.crest.left) > 2
      && Math.min(b.copy.bottom, b.crest.bottom) - Math.max(b.copy.top, b.crest.top) > 2;
    assert.equal(overlap, false, name + ': text and emblem overlap: ' + JSON.stringify(b));
    await page.screenshot({path: path.join(output, name + '-slide.png'), animations: 'disabled'});

    await goto(studioSlide);
    const classButton = page.locator('button[data-poster="class"]');
    await classButton.click();
    const canvas = page.locator('#shareCanvas[data-poster="class"]');
    assert.equal(await canvas.getAttribute('data-rarity'), file.rarity);
    assert.equal(await canvas.getAttribute('data-form'), key);
    const exports = {};
    let tile = null;
    const raw = png => sharp(png).ensureAlpha().raw({ depth: 'uchar' }).toBuffer();
    for (const [ratio, size] of Object.entries(dims)) {
      const label = name + ' ' + ratio;
      await page.evaluate(() => window.__crestQA.reset());
      const formatButton = page.locator('button[data-format="' + ratio + '"]');
      await formatButton.click();
      assert.equal(await formatButton.getAttribute('aria-pressed'), 'true');
      const p = await canvas.evaluate((el, expected) => ({
        dims: [el.width, el.height], factor: [...el.parentElement.parentElement.attributes].find(a => a.name === 'data-ratio')?.value,
        png: el.toDataURL(), uses: window.__crestQA.previewUses(el, expected),
      }), source);
      assert.equal(p.uses, true, label + ': preview drew same geometry as slide');
      assert.deepEqual(p.dims, size);
      assert.equal(p.factor, ratio);
      if (ratio === '4:5') await page.screenshot({path: path.join(output, name + '-studio.png'), animations: 'disabled'});
      const [dl] = await Promise.all([page.waitForEvent('download'), page.locator('button[data-action="download"]').click()]);
      assert.match(dl.suggestedFilename(), new RegExp('-class-' + ratio.replace(':','x') + '\\.png$'));
      const png = await fs.readFile(await dl.path());
      await dl.delete();
      assert.equal(await page.evaluate(expected => window.__crestQA.exportUses(expected), source), true,
        label + ': real PNG download drew same geometry as slide');
      const meta = await sharp(png).metadata();
      assert.equal(meta.format, 'png');
      assert.deepEqual([meta.width, meta.height], size);
      const previewBytes = Buffer.from(p.png.split(',')[1], 'base64');
      assert.ok(sha(await raw(previewBytes)) === sha(await raw(png)), label + ': preview/export pixel mismatch');
      exports[ratio] = sha(png);
      if (baseline) assert.equal(exports[ratio], baseline.exports[ratio], label + ': deterministic PNG across viewport widths');
      if (ratio === '4:5') tile = png;
    }
    assert.deepEqual(external, [], name + ': attempted network');
    assert.deepEqual(errors, [], name + ': runtime/console error');
    const result = { key, form, artHash, viewport, exports, external, errors };
    checks.push(result);
    console.log(name, form, '3/3 preview=PNG, offline');
    return { ...result, tile };
  } finally { await context.close(); }
}

async function noJs(file, browser) {
  const ctx = await browser.newContext({ viewport: fixed, offline: true, javaScriptEnabled: false, reducedMotion:'reduce' });
  try {
    const page = await ctx.newPage();
    await page.goto(file.url);
    const material = page.locator('.layout-class .crest-dial ' + object);
    assert.equal(await material.count(),1);
    await material.evaluate(el => el.decode());
    assert.equal(await material.isVisible(),true);
    assert.equal(await page.locator('.crest-motion:visible').count(),0);
    assert.match(await material.getAttribute('src'), embedded);
    return { key:file.key, shape:await material.getAttribute('data-form'), decoded:true };
  } finally { await ctx.close(); }
}

async function main() {
  const [, , src, dest] = process.argv;
  assert.ok(src && dest, 'Usage: node tests/emblem_browser.cjs <fixtures dir> <fresh out dir>');
  const names = (await fs.readdir(src, {withFileTypes:true}))
    .filter(x => x.isFile() && x.name.endsWith('.html')).map(x => x.name).sort();
  assert.ok(names.length >= 12, 'Expected at least 12 independently generated synthetic role fixtures');
  const files = [];
  for (const name of names) {
    assert.match(name, /^[a-z][a-z0-9-]*\.html$/);
    const file = path.resolve(src,name);
    const html = await fs.readFile(file,'utf8');
    const match = html.match(/<script type="application\/json" id="data">([\s\S]*?)<\/script>/);
    assert.ok(match, name + ': missing edition payload');
    const payload = JSON.parse(match[1]);
    assert.equal(payload.share?.sample, true, 'Refusing nonsynthetic edition: ' + name);
    const key = name.slice(0,-5);
    assert.equal(payload.share.signal.class_id, key);
    files.push({ key, url: pathToFileURL(file).href, rarity: payload.share.signal.rarity });
  }
  await fs.mkdir(dest);
  const browser = await chromium.launch({ channel:'chrome', headless:true });
  let fallback = null;
  try {
    const results = [];
    for (const file of files) results.push(await inspect(file, browser, fixed, dest));
    assert.equal(new Set(results.map(r => r.form)).size, files.length, 'Unique construction names');
    assert.equal(new Set(results.map(r => r.artHash)).size, 11, 'Eleven approved silhouettes');
    const art = key => results.find(r => r.key===key).artHash;
    assert.equal(art('conductor'),art('foundry'),'Only the two orchestration roles share Swarm');
    assert.notEqual(results.find(r=>r.key==='conductor').exports['4:5'],results.find(r=>r.key==='foundry').exports['4:5'],'Independent labels survive the shared artwork');
    const mobile = files.find(f => f.key === 'conductor') || files[0];
    const sample = results.find(r => r.key === mobile.key);
    for (const viewport of [{width:320,height:640},{width:390,height:844}]) {
      await inspect(mobile, browser, viewport, dest, sample);
    }
    fallback = [];
    for (const file of files) fallback.push(await noJs(file,browser));
    const gap = 14, tw = 264, th = 330, cols = 4;
    const tiles = await Promise.all(results.map(async (r,i) => ({
      input: await sharp(r.tile).resize(tw,th).png().toBuffer(),
      left: gap + (i % cols) * (tw + gap), top: gap + Math.floor(i / cols) * (th + gap),
    })));
    await sharp({create:{
      width: gap + cols * (tw + gap), height: gap + Math.ceil(tiles.length / cols) * (th + gap),
      channels: 3, background: '#10131d',
    }}).composite(tiles).png().toFile(path.join(dest,'contact-sheet.png'));
  } finally {
    await fs.writeFile(path.join(dest,'REPORT.json'), JSON.stringify({ checks, fallback }, null, 2));
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });

