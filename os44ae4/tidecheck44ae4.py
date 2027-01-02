"""Offline independent DOM reference using the unchanged private HTTPS trial assets."""
from playwright.sync_api import sync_playwright
from tideway44ae4 import site
from pathlib import Path
import re,shutil,sys

def compare(log):
    data=Path(log).read_text()
    live=re.search(r"^PASS departures .*b'(\d+) seats remaining'",data,re.M)
    assert live and 'PASS timetable guest, media and TPM' in data
    seats=int(live.group(1))-9
    assert 12<=seats<=50
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        print('External Chromium',browser.version,'generated site, intercepted resources only')
        context=browser.new_context(offline=True,service_workers='block')
        page=context.new_page()
        for count in [seats,12,28,50]:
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
            expected=f'{count+9} seats remaining'
            for state,action,n,stop,status in [('departures',None,4,'Belur','Includes sold out'),
                ('available','open',2,'Howrah','Seats on every sailing'),
                ('restored','all',4,'Belur','Includes sold out')]:
                if action:page.locator('#'+action).click()
                items=[page.locator('#'+name).text_content() for name in ('summary','route','status','seats')]
                assert items==[f'{n} departures',f'First stop: {stop}',status,expected],items
                if count==seats:
                    assert 'PASS '+state+' '+' '.join(repr(x.encode()) for x in items) in data
            assert sorted(seen)==sorted(assets)
            page.unroute('**/*',serve)
        browser.close()
    print('PASS three guest states and twelve text values agree with independent browser for recorded seat count',seats)
    print('PASS three additional reference datasets including both endpoints')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    compare(sys.argv[1])
