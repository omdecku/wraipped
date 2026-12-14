import json, tempfile, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
def fixture(folder):
    cards=[
        dict(kind='metric',kicker='Count',rubric='Привычки в цифрах',title='Здесь наконец есть число',
             body='Зафиксированные сообщения в доступных сессиях.',metric_id='count',visual='afterglow'),
        dict(kind='text',kicker='Eras',rubric='Твои эры',title='Другой экран', body='Обычный текст без большого номера.')]
    (folder/'story.json').write_text(json.dumps(dict(year=2026,coverage='Synthetic',language='ru',cards=cards)),encoding='utf8')
    (folder/'stats.json').write_text(json.dumps(dict(year=2026,synthetic_demo=True,share_metrics=dict(count=1234567))),encoding='utf8')
    target=folder/'story.html'
    subprocess.run([sys.executable,'-B',str(ROOT/'scripts/render.py'),str(folder/'story.json'),str(target),
                    '--stats',str(folder/'stats.json')],check=True)
    return target

def check(doc):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        for w,h in [(1630,850),(390,844),(320,680)]:
            p=browser.new_page(viewport=dict(width=w,height=h),offline=True,reduced_motion='reduce')
            errors=[]
            p.on('pageerror',lambda e: errors.append(str(e)))
            p.goto(doc.as_uri())
            p.evaluate('document.fonts.ready')
            total=p.locator('.slide').count()
            visuals=p.locator('.slide.layout-afterglow').count()
            assert 1<=visuals<=2 and p.locator('.story-rubric').count()>0
            for i in range(total):
                s=p.locator('.slide.active')
                assert s.get_attribute('data-index')==str(i)
                for q in ('.story-rubric','.metric-value'):
                    part=s.locator(q)
                    if part.count():
                        assert part.evaluate('(e)=>Math.max(e.scrollWidth-e.clientWidth,e.getBoundingClientRect().right-innerWidth,-e.getBoundingClientRect().left)')<=3,(w,i,q)
                if 'layout-afterglow' in s.get_attribute('class'):
                    m=s.locator('.metric-value')
                    assert m.evaluate('e=>[...e.textContent].every(c=>c>=0 && c<=9)')
                    exp=s.locator('.exposure')
                    assert exp.count()==1
                    assert exp.evaluate('(e)=>getComputedStyle(e).animationName')=='none'
                    assert exp.evaluate('(e)=>e.getContext("2d").getImageData(0,0,e.width,e.height).data.some((v,i)=>i%4===3 && v>0)')
                if i<total-1: p.locator('#next').evaluate('e=>e.click()')
            assert not errors,errors
            print(w,'px:',total,'slides,',visuals,'accents, no JS errors')
            p.close()
        p=browser.new_page(viewport=dict(width=390,height=844),offline=True,java_script_enabled=False)
        p.goto(doc.as_uri())
        assert p.locator('.layout-afterglow .metric-value').first.is_visible()
        assert p.locator('.story-rubric').first.is_visible()
        p.close()
        p=browser.new_page(viewport=dict(width=1630,height=850),offline=True,reduced_motion='no-preference')
        p.goto(doc.as_uri())
        for _ in range(total):
            if p.locator('.slide.active.layout-afterglow').count(): break
            p.locator('#next').evaluate('e=>e.click()')
        assert p.locator('.slide.active .exposure').evaluate('(e)=>getComputedStyle(e).animationName')=='develop'
        print('Static fallback and opt-in motion OK')

if __name__=='__main__':
    if len(sys.argv)>1: check(Path(sys.argv[1]).resolve())
    else:
        with tempfile.TemporaryDirectory(prefix='wraipped-afterglow-synthetic-') as tmp: check(fixture(Path(tmp)))
