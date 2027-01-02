"""Offline independent DOM reference using the unchanged private HTTPS trial assets."""
from playwright.sync_api import sync_playwright
from atlas44ae3 import site
from pathlib import Path
import re,shutil,sys

def compare(log):
    data=Path(log).read_text()
    live=re.search(r"^PASS price (\d+) three clicks",data,re.M)
    assert live and 'PASS ticket guest, media and TPM' in data
    rate=int(live.group(1))
    assert 12<=rate<=50
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        print('External Chromium',browser.version,'generated site, intercepted resources only')
        context=browser.new_context(offline=True,service_workers='block')
        page=context.new_page()
        for count in [rate,12,28,50]:
            assets=site(count)
            seen=[]
            def serve(route):
                url=route.request.url
                assert url.startswith('https://atlas.test/')
                path=url[len('https://atlas.test'):].encode()
                mime,body=assets[path]
                seen.append(path)
                route.fulfill(status=200,content_type=mime.decode(),body=body)
            page.route('**/*',serve)
            page.goto('https://atlas.test/')
            for state,action,n,stop,status in [
                ('start',None,1,'Howrah Jetty','atlas.test'),
                ('updated','open',2,'Howrah Jetty - checked','atlas.test'),
                ('error','open',2,'Howrah Jetty - checked','Limit reached'),
                ('reset','all',1,'Howrah Jetty','atlas.test')]:
                if action:page.locator('#'+action).click()
                items=[page.locator('#'+name).text_content() for name in ('summary','route','status','seats')]
                assert items==[f'Tickets: {n}',stop,status,f'Total: Rs {count*n+3}'],items
                if count==rate:
                    assert 'PASS '+state+' '+' '.join(repr(x.encode()) for x in items) in data
            assert sorted(seen)==sorted(assets)
            page.unroute('**/*',serve)
        browser.close()
    print('PASS four guest states and sixteen text values agree with independent browser for recorded ticket price',rate)
    print('PASS three additional reference datasets including both endpoints')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    compare(sys.argv[1])
