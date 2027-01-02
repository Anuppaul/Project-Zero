"""External comparison against offline Chromium and native boundary checks."""
from jobcheck44s import Queue
from layout44s import *
from playwright.sync_api import sync_playwright
import shutil
OUT='document.getElementById("out").textContent=x;'
def samples():
    for value in ['River 21','কলকাতা','abcabc','Ferry','a','222','Site test']:
        for method in ['toLowerCase','toUpperCase']:
            yield f'let s="{value}";let x=s.{method}();'
        for method in ['startsWith','endsWith','includes']:
            for key in ['',value,value[:2],value[-1:],'z','Aa','22']:
                yield f'let s="{value}";let x=s.{method}("{key}");'
    for scalar in ('true','false','null','0','-17','"ABC"','15+7'):
        yield f'let x=String({scalar});'
        yield f'localStorage.setItem("x",{scalar});let x=localStorage.getItem("x");'
    for store in ('localStorage','sessionStorage'):
        for op in ['.removeItem("two")','.clear()','.setItem("one","hello")','.removeItem("absent")']:
            yield f'{store}.clear();{store}.setItem("one","1");{store}.setItem("two","2");{store}{op};let x={store}.length;'
def run():
    q=Queue()
    def host(name):q.t.put(NAME,name+b'\0')
    host(b'atlas.test')
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        page=b.new_context(offline=True).new_page()
        page.route('https://atlas.test/**',lambda r:r.fulfill(content_type='text/html',body='<p id="out">?</p>'))
        page.goto('https://atlas.test/')
        print('External Chromium',b.version,'offline')
        for i,src in enumerate(samples(),1):
            expected=page.evaluate('()=>{'+src+'return String(x)}')
            assert q.load(src+OUT)==0,(i,src)
            assert q.value()==expected,(i,src,q.value(),expected)
        b.close()
    print('PASS',i,'Chromium string, scalar and storage comparisons')
    def check(src,result):
        assert q.load(src+OUT)==0,src
        assert q.value()==result,(src,q.value(),result)
    def cookies(src,result):check(src+'let x=document.cookie;',result)
    q.load('localStorage.clear();sessionStorage.clear();')
    cookies('document.cookie="k=Alpha; Path=/";document.cookie="next=Beta; Secure";','k=Alpha; next=Beta')
    cookies('document.cookie="k=New; Path=/";document.cookie="next=; Max-Age=0; Path=/";','k=New')
    for attr in ['Domain=atlas.test','HttpOnly','Path=/other','Expires=tomorrow','Unknown']:
        cookies('document.cookie="k=ignored; '+attr+'";','k=New')
    cookies('document.cookie="__Secure-id=insecure; Path=/";','k=New')
    for store in ('localStorage','sessionStorage'):
        check(store+'.setItem("name","Line");let x='+store+'.getItem("name");','Line')
    host(b'other.test');cookies('','')
    for store in ('localStorage','sessionStorage'):
        check('let x=String('+store+'.getItem("name"));','null')
        check(store+'.setItem("name","Other");let x='+store+'.length;','1')
        assert q.load(store+'.clear();')==0
    host(b'atlas.test');cookies('','k=New')
    for store in ('localStorage','sessionStorage'):
        check('let x='+store+'.getItem("name");','Line')
        check(store+'.setItem("","empty");let x='+store+'.getItem("");','empty')
        assert q.load(store+'.clear();')==0
        assert q.load(store+'.setItem("'+'k'*60+'","'+'x'*300+'");')==0
        for bad in ['"'+('a'*61)+'","b"','"x","'+('b'*301)+'"']:
            assert q.load(store+'.setItem('+bad+');')==-1
        assert q.load(''.join(f'{store}.setItem("{n}",{n});' for n in range(14)))==0
        assert q.load(store+'.setItem("extra",1);')==-1
        check('let x='+store+'.length;','15')
    print('PASS origin separation, deletion, cookie attribute refusals and both row quotas')
    for n in (0,1,9,10,99,100,124,125):
        src='fetch("/submit",{method:"POST",body:"'+'a'*n+'"}).then(r=>r.text());'
        assert q.load(src)==(-1 if n>124 else 0)
        if n<=124:
            assert q.t.mem[FIRST+384]==n+1
            assert bytes(q.t.mem[FIRST+388:FIRST+388+n])==b'a'*n
    assert q.load('fetch("/submit",{method:"PUT"}).then(r=>r.text());')==-1
    print('PASS eight POST snapshot sizes and unsupported method refusal')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
