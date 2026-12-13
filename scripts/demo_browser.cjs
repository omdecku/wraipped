// Optional developer check. Uses a fresh offline browser and only the synthetic fixture.
const { chromium } = require('playwright')
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const os = require('node:os')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const { execFileSync } = require('node:child_process')

const root = path.resolve(__dirname, '..')
const screenshots = process.argv.includes('--shots')
const output = path.join(root, 'docs', 'images')

async function openDemo(browser, file, width, height) {
  const page = await browser.newPage({
    viewport: { width, height }, deviceScaleFactor: 2, locale: 'en-US',
    colorScheme: 'light', reducedMotion: 'reduce', offline: true,
    serviceWorkers: 'block', acceptDownloads: true,
  })
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('request', r => { if (/^https?:/.test(r.url())) errors.push(r.url()) })
  await page.goto(pathToFileURL(file).href)
  await page.evaluate(() => document.fonts.ready)
  const data = await page.locator('#data').evaluate(el => JSON.parse(el.textContent))
  assert.equal(data.language, 'en')
  assert.equal(data.share.sample, true, 'Never photograph a private issue')
  assert.equal(data.share.scope, 'DEMO · SYNTHETIC DATA')
  const go = async name => {
    const index = data.cards.findIndex(c => c.kicker === name)
    assert.notEqual(index, -1, name)
    await page.locator('#progress button').nth(index).evaluate(b => b.click())
    await page.locator('.slide.active[data-index="' + index + '"]').waitFor()
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))))
  }
  return { page, go, errors }
}

// Compose a real page capture as a rounded card with soft shadow on transparent padding.
async function shot(page, name) {
  if (!screenshots) return
  const png = await page.screenshot({ animations: 'disabled', caret: 'hide' })
  const result = await page.evaluate(async url => {
    const img = new Image()
    img.src = url
    await img.decode()
    const c = document.createElement('canvas')
    const pad = 38, w = 1450, h = Math.round(img.height / img.width * w)
    c.width = w + pad * 2
    c.height = h + pad * 2
    const ctx = c.getContext('2d')
    const box = (x, y, width, height, radius) => {
      ctx.beginPath()
      ctx.roundRect(x, y, width, height, radius)
    }
    ctx.save()
    ctx.shadowColor = 'rgba(0, 15, 42, .27)'
    ctx.shadowBlur = 25
    ctx.shadowOffsetY = 11
    box(pad, pad, w, h, 16)
    ctx.fillStyle = '#090d18'
    ctx.fill()
    ctx.restore()
    ctx.save()
    box(pad, pad, w, h, 16)
    ctx.clip()
    ctx.imageSmoothingQuality = 'high'
    ctx.drawImage(img, pad, pad, w, h)
    ctx.restore()
    for (const quality of [.91, .88, .85, .82]) {
      const data = c.toDataURL('image/webp', quality)
      if (data.length < 396000 || quality === .82) return data
    }
  }, 'data:image/png;base64,' + png.toString('base64'))
  assert.ok(result.startsWith('data:image/webp;base64,'))
  const webp = Buffer.from(result.split(',')[1], 'base64')
  assert.ok(webp.length < 1_000_000)
  await fs.mkdir(output, { recursive: true })
  await fs.writeFile(path.join(output, name + '.webp'), webp)
  console.log(name, webp.length, 'bytes')
}

async function verifyExports(page) {
  const variants = page.locator('.variant-dots button')
  assert.equal(await variants.count(), 2)
  const names = ['summary', 'highlights']
  const formats = [['4:5', 1080, 1350], ['16:9', 1600, 900], ['9:16', 1080, 1920]]
  for (const [i, name] of names.entries()) {
    await variants.nth(i).click()
    for (const [ratio, w, h] of formats) {
      await page.locator('.formats').getByRole('button', { name: ratio, exact: true }).click()
      const [download] = await Promise.all([
        page.waitForEvent('download', { timeout: 5000 }),
        page.getByRole('button', { name: 'Download PNG' }).click(),
      ])
      const bytes = await fs.readFile(await download.path())
      assert.equal(bytes.subarray(1, 4).toString(), 'PNG')
      assert.equal(bytes.readUInt32BE(16), w)
      assert.equal(bytes.readUInt32BE(20), h)
      assert.ok(download.suggestedFilename().includes(name))
      assert.ok(bytes.length > 10000)
      await download.delete()
      console.log(name, ratio, w, h, 'OK')
    }
  }
}

async function run(browser, file) {
  const { page, go, errors } = await openDemo(browser, file, 1180, 704)
  assert.equal(await page.locator('.brand').isVisible(), false)
  await shot(page, 'cover')
  await go('Activity')
  const mode = page.locator('.pulse-tools button').last()
  await mode.click()
  assert.equal(await mode.getAttribute('aria-pressed'), 'true')
  await page.locator('.pulse-tools button').first().click()
  await shot(page, 'activity')
  await go('The roast · Skyline')
  const more = page.locator('.slide.active details')
  await more.locator('summary').click()
  assert.ok(await more.evaluate(el => el.open))
  await shot(page, 'roast')
  await go('Share cards')
  await page.waitForFunction(() => document.querySelector('#shareCanvas').width > 0)
  await page.waitForFunction(() => !document.querySelector('.share-buttons button:last-child').disabled)
  await shot(page, 'studio')
  await verifyExports(page)
  assert.deepEqual(errors, [])
  await page.close()
  const mobile = await openDemo(browser, file, 320, 680)
  await mobile.go('Share cards')
  const bounds = await mobile.page.locator('.slide.active').evaluate(el => {
    const q = s => document.querySelector(s).getBoundingClientRect()
    return {
      verticalScroll: el.scrollHeight - el.clientHeight, horizontalScroll: el.scrollWidth - el.clientWidth,
      preview: Math.round(q('.share-visual').height),
      actionsBottom: Math.round(q('.share-buttons').bottom), bottomBar: Math.round(q('.bottom').top),
    }
  })
  console.log('Compact Share Studio', bounds)
  assert.ok(bounds.horizontalScroll <= 1)
  assert.ok(bounds.verticalScroll <= 1 && bounds.actionsBottom <= bounds.bottomBar)
  assert.deepEqual(mobile.errors, [])
  await mobile.page.close()
  console.log('Demo verified offline; no web requests or page errors.')
}

async function main() {
  const work = await fs.mkdtemp(path.join(os.tmpdir(), 'wraipped-demo-'))
  const file = path.join(work, 'WRAIPPED.html')
  let browser
  try {
    execFileSync(process.env.PYTHON || 'python', [
      '-B', 'scripts/render.py', 'examples/demo.json', file, '--stats', 'examples/demo-stats.json',
    ], { cwd: root })
    browser = await chromium.launch({
      channel: 'chrome', headless: true,
      args: ['--disable-background-networking', '--disable-component-update', '--disable-sync'],
    })
    await run(browser, file)
  } finally {
    if (browser) await browser.close()
    // Clean only the two known outputs in the directory created by this command.
    for (const name of ['WRAIPPED.html', 'WRAIPPED.md']) {
      try { await fs.unlink(path.join(work, name)) } catch (e) { if (e.code !== 'ENOENT') throw e }
    }
    await fs.rmdir(work)
  }
}
main().catch(e => { console.error(e); process.exitCode = 1 })
