"""Compare native paint command colors against computed styles on local pages."""
import shutil
from playwright.sync_api import sync_playwright
from audit44ae4 import SignedView,document,program,regression,patch

def run():
    with patch.object(regression,'document',document),patch.object(regression,'sign44e',SignedView),patch.object(regression,'program',program):
        n=regression.native()
    fixture='''<section class="hot" id="top"><div class="hot"><section>
    <p class="item intro">A</p></section><p class="item">B</p></div>
    <p class="intro item">C</p></section><p class="item">D</p>'''
    keys=['section p','section > p','div>p','section.hot p', 'section.hot > p',
          '.hot > .item', '.hot .intro','section div .item','section div > p',
          'section > section p','#top p.intro','p.intro.item','div .item.intro',
          'section > div section p','section > div p','section > div > p.item',
          '#top > p, div p','.intro,section > div > p','p#absent, .hot.hot p',
          'section section p','section > * > p','section div section > p',
          'section#top div p','section > .hot > section p']
    total=0
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        ctx=browser.new_context(offline=True)
        page=ctx.new_page()
        for key in keys:
            for other in ['p{color:navy}', '.item{color:teal}', 'p{color:blue!important}']:
                doc='<style>p{color:black}'+key+'{color:red}'+other+'</style>'+fixture
                page.set_content(doc)
                expected=page.locator('p').evaluate_all("""els=>els.map(el=>
                    getComputedStyle(el).color.match(/[0-9]+/g).reduce((n,x)=>256*n+Number(x),0))""")
                result=[row[5] for row in n.layout(doc,610)]
                assert len(result)==4 and result==expected,(key,other,result,expected)
                total+=len(result)
        print('Chromium',browser.version)
        browser.close()
    assert total==288
    print('PASS 288 native paint colors across 72 stylesheets, 24 selectors and 3 competing rules')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
