"""Compare real native DOM output with offline Chromium using identical inputs."""
from scriptpolicy44ae4 import *
from playwright.sync_api import sync_playwright
import secrets,shutil

def compare():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(emit,['unit'])
    url='https://atlas.test/checks'
    def guest(page,policy):
        head=b'HTTP/1.1 200 OK\r\ncontent-type: text/html\r\ncontent-security-policy: '+policy.encode()+b'\r\n\r\n'
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/checks\0')
        t.put(mem.NAME,b'atlas.test\0')
        t.put(LAST,url.encode()+bytes(1))
        t.put(HEADLEN,struct.pack('<I',len(head)))
        t.put(END,struct.pack('<I',len(page)))
        t.put(HTML,struct.pack('<Q',t.base+HTTP+len(head)))
        off=0x200000+HTTP
        t.arena[off:off+len(head+page)+64]=head+page+bytes(64)
        assert t.run('unit')==0
        end=struct.unpack_from('<I',t.mem,END)[0]
        doc=t.arena[0x100000:0x100000+end]
        return doc.split(b'<p id="out">')[1].split(b'</p>')[0].decode()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        print('External Chromium',browser.version,'offline, intercepted HTML only')
        context=browser.new_context(offline=True,service_workers='block',locale='en-US')
        tab=context.new_page()
        def check(policy,nonce,expr,module):
            attr=f' nonce="{nonce}"' if nonce else ''
            if module:attr+=' type="module"'
            page=(f'<p id="out">old</p><script{attr}>document.getElementById("out").textContent={expr};</script>').encode()
            expected=guest(page,policy)
            def serve(route):
                assert route.request.url==url
                route.fulfill(status=200,content_type='text/html',headers={'Content-Security-Policy':policy},body=page)
            tab.route('**/*',serve)
            tab.goto(url)
            actual=tab.locator('#out').text_content()
            tab.unroute('**/*',serve)
            assert expected==actual,(expr,module,expected,actual)
            return actual
        for module in [False,True]:
            for i in range(4):
                nonce='A'+secrets.token_urlsafe(18)
                wrong='a'+nonce[1:]
                policy=f"script-src 'nonce-{nonce}' 'unsafe-inline'"
                for v in [nonce,wrong,'',nonce[:-1]]:
                    assert check(policy,v,'"new"',module)==('new' if v==nonce else 'old')
                assert check(policy+"; script-src-elem 'none'",nonce,'"new"',module)=='old'
                assert check("default-src 'none'; "+policy,nonce,'"new"',module)=='new'
            for expr in ['document.URL','document.documentURI','document.domain','document.contentType',
                         'location.origin','window.origin','navigator.language']:
                assert check(policy,nonce,expr,module)!='old'
        browser.close()
    print('PASS 48 policy comparisons and 14 API values across classic scripts and inline modules')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    compare()
