// Optional local Chrome check. Pass a rendered deck with the Playwright module on NODE_PATH.
const {chromium} = require('playwright')
const assert = require('node:assert/strict')
const {pathToFileURL} = require('node:url')

async function check(browser, url) {
  for (const [width, height] of [[320,680],[390,844],[1024,700],[1564,990]]) {
    const page = await browser.newPage({viewport:{width,height},offline:true,reducedMotion:'reduce'})
    const errors = []
    page.on('pageerror', e => errors.push(e.message))
    await page.goto(url)
    await page.evaluate(() => document.fonts.ready)
    const count = await page.locator('.slide').count()
    const scroll = []
    for (let i=0; i<count; i++) {
      const current = page.locator('.slide.active')
      assert.equal(await current.getAttribute('data-index'),String(i))
      const result = await current.evaluate(s => {
        const brand = document.querySelector('.topline .brand')
        const box = brand.getBoundingClientRect()
        const actions = document.querySelector('.top-actions').getBoundingClientRect()
        const rubric = s.querySelector('.story-rubric')
        const headline = s.querySelector('.story-heading .headline')
        const name = s.querySelector('.share-page-title')
        const r = rubric?.getBoundingClientRect()
        const h = headline?.getBoundingClientRect()
        return {
          header:brand.textContent.trim()==='WRAIPPED' && box.right<=actions.left && box.bottom<=s.getBoundingClientRect().top+parseFloat(getComputedStyle(s).paddingTop),
          rubric:!rubric || (r.height>0 && h && h.top>=r.bottom && h.top-r.bottom<=15 && rubric.parentElement===headline.parentElement),
          share:!s.matches('.share') || (name && name.getBoundingClientRect().height>0),
          overflow:s.scrollWidth-s.clientWidth,
          scroll:s.scrollHeight-s.clientHeight,
          motion:s.querySelectorAll('.project-calendar>div,.era-heading,.quiz-options,.collection li').length &&
            s.getAnimations({subtree:true}).some(a => ['rise','rail-in','rail-down'].includes(a.animationName))
        }
      })
      assert.ok(result.header && result.rubric && result.share && result.overflow<=1 && !result.motion,JSON.stringify({width,i,result}))
      if (result.scroll>1) scroll.push(i+1)
      if (i+1<count) await page.locator('#next').evaluate(b=>b.click())
    }
    assert.deepEqual(errors,[])
    console.log(width,count,'slides, review scroll:',scroll)
    await page.close()
  }
  const page = await browser.newPage({offline:true,reducedMotion:'no-preference'})
  await page.goto(url)
  const slides = page.locator('.slide')
  for(let i=0;i<await slides.count();i++){
    const active=page.locator('.slide.active')
    if(await active.locator('.collection li,.project-calendar>div,.era-heading,.quiz-options').count()){
      assert.ok(await active.evaluate(s=>s.getAnimations({subtree:true}).some(a=>a.animationName==='rise')))
    }
    if(i+1<await slides.count()) await page.locator('#next').evaluate(b=>b.click())
  }
  await page.locator('#prev').evaluate(b=>b.click())
  assert.equal(await page.locator('.slide.active').getAttribute('data-index'),String(await slides.count()-2))
  const plain=await browser.newPage({offline:true,javaScriptEnabled:false,viewport:{width:390,height:844}})
  await plain.goto(url)
  assert.equal(await plain.locator('.story-rubric:visible').count(),await page.locator('.story-rubric').count())
  assert.equal(await plain.locator('.slide:visible').count(),await slides.count())
  console.log('Motion, reverse navigation and static fallback OK')
}

chromium.launch({channel:'chrome',headless:true}).then(async browser=>{
  try { await check(browser,pathToFileURL(process.argv[2]).href) }
  finally { await browser.close() }
}).catch(e=>{ console.error(e); process.exitCode=1 })
