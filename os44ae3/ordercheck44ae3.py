"""Independent lifecycle reference, isolated generated pages and no external network."""
from playwright.sync_api import sync_playwright
from schedulecheck44ae3 import fixture,Test,release,NAME,interpreter,unpack
from layout44ae3 import FOCUS,PATH,HTML,END,HTTP,LIFE
import struct,shutil

def samples():
    target='document.getElementById("out").textContent='
    for seed in [1,3,12,25]:
        for count in [1,2,4,8]:
            for flag in ['defer','defer="defer"','type="text/javascript" defer']:
                markup='<p id="out">pending</p><script>let v='+str(seed)+''';
document.addEventListener("readystatechange",()=>{
 if(document.readyState==="interactive"){v+=7;}
 if(document.readyState==="complete"){v*=2;}
});
window.addEventListener("load",()=>{'''+target+'''v;});
document.addEventListener("DOMContentLoaded",()=>{v+=9;});</script>'''
                markup+=''.join(f'<script {flag} src="/unit{i}.js"></script>' for i in range(count))
                markup+='<script>v*=3;</script>'
                body='if(document.readyState==="interactive"){v+=2;}queueMicrotask(()=>{v*=2;});'
                yield markup.encode(),body.encode(),count

def run():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(fixture,['unit'])
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        print('Reference',browser.version,'intercepted resources only')
        page=browser.new_context(offline=True,service_workers='block').new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        for n,(raw,body,count) in enumerate(samples(),1):
            urls=['https://atlas.test/']+[f'https://atlas.test/unit{i}.js' for i in range(count)]
            seen=[]
            def serve(route):
                url=route.request.url
                assert url in urls,url
                seen.append(url)
                if url==urls[0]:route.fulfill(content_type='text/html',body=raw)
                else:route.fulfill(content_type='text/javascript',body=body)
            page.route('**/*',serve)
            page.goto(urls[0])
            expected=page.locator('#out').text_content()
            page.unroute('**/*',serve)
            assert expected.isdigit() and not errors and sorted(seen)==sorted(urls)
            t.put(FOCUS,bytes(0x5000))
            t.put(PATH,b'/\0')
            t.put(END,struct.pack('<I',len(raw)))
            t.put(HTML,struct.pack('<Q',t.base+HTTP+4096))
            off=0x200000+HTTP
            t.arena[off:off+len(body)]=body
            off+=4096
            t.arena[off:off+len(raw)+64]=raw+bytes(64)
            t.put(0x1300,struct.pack('<I',len(body)))
            assert t.run('unit')==0,n
            end=struct.unpack_from('<I',t.mem,END)[0]
            doc=t.arena[0x100000:0x100000+end]
            assert b'<p id="out">'+expected.encode()+b'</p>' in doc,(n,doc,expected)
            assert struct.unpack_from('<7I',t.mem,LIFE)==(2,0,count,2,0,count,0)
        browser.close()
    print('PASS',n,'Chromium lifecycle comparisons with deferred scripts and microtasks')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
