"""Offline differential check. Chromium only renders synthetic reference HTML."""
from dynamiccheck44ae6 import harness,samples,DOM
from playwright.sync_api import sync_playwright
import shutil

def compare():
    check=harness()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        print('Chromium',browser.version,'offline in-memory pages')
        ctx=browser.new_context(offline=True,service_workers='block')
        for pre,expr,result in samples():
            page=ctx.new_page()
            errors=[]
            page.on('pageerror',lambda e:errors.append(e))
            code=pre+DOM+expr+';'
            actual=check(code,runs=int('createElement' in pre))
            page.set_content('<body><p id="out">old</p><script>'+code+'</script></body>')
            ref=page.locator('#out').text_content()
            assert not errors and ref==actual==str(result),(code,ref,actual,errors)
            page.close()
        browser.close()
    print('PASS',len(samples()),'selected native output values against Chromium')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    compare()
