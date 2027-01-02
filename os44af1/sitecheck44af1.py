"""External comparison against offline Chromium and native boundary checks."""
from jobcheck44af1 import Queue
from layout44af1 import *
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
    for n in (0,1,75,4091,4092,4097,8193,65539):
        yield 'let saved="before";saved="'+'q'*n+'";let x=saved.length;'
        yield 'let saved="'+'q'*n+'";saved="new";let x=saved;'
    yield 'let flag=false;flag="ready";let x=flag;'
    yield 'let name=null;name="কলকাতা";let x=name;'
    yield 'let place="Howrah";place=null;let x=String(place);'
    yield 'let fixedlength1234="a";fixedlength1234="z";let x=fixedlength1234;'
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
    for src in ('const x="saved";x="bad";','const y=true;y="bad";','const z=null;z=true;'):
        assert q.load(src)==-1,src
    print('PASS const reassignment refusals for string, boolean and null')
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
        assert q.load(''.join(f'{store}.setItem("k{n}",{n});' for n in range(96)))==0
        check('let x='+store+'.length;','96')
        check('let x='+store+'.key(95);','k95')
        check(store+'.removeItem("k42");let x='+store+'.key(42);','k43')
        check(store+'.setItem("k95","'+'y'*8192+'");let v='+store+'.getItem("k95");let x=v.length;','8192')
        assert q.load(store+'.setItem("k95","'+'z'*86000+'");')==-1
        check('let v='+store+'.getItem("k95");let x=v.length;','8192')
        check(store+'.clear();let x='+store+'.length;','0')
        check(store+'.setItem("'+'K'*512+'","abc");let x='+store+'.getItem("'+'K'*512+'");','abc')
        assert q.load(store+'.clear();')==0
        limit=90076-72-1
        def fill(n):return store+'.setItem("x","'+'a'*n+'");'
        assert q.load(fill(limit))==0
        assert q.load(fill(limit+1))==-1
        check('let v='+store+'.getItem("x");let x=v.length;',str(limit))
        check(store+'.removeItem("x");let x='+store+'.length;','0')
    print('PASS exact 90076 byte quota and one-byte overflow in both areas')
    print('PASS origin separation, 96 records, compaction, keys, quota rollback and both storage areas')
    cookies('document.cookie="k=; Path=/; Max-Age=0";','')
    q.t.put(NOW_T,struct.pack('<Q',12345))
    cookies('document.cookie="p=One; Path=/; Secure; Max-Age=20";','p=One')
    cookies('document.cookie="tmp=Session; Path=/";','p=One; tmp=Session')
    cookies('document.cookie="z=Date; Expires=Thu, 01 Jan 2037 00:00:00 GMT; Path=/";','p=One; tmp=Session; z=Date')
    q.t.put(CACHE_FLAGS,b'\0');q.t.put(COOKIES,bytes(8192))
    cookies('','p=One; z=Date')
    q.t.put(NOW_T,struct.pack('<Q',12365))
    cookies('','z=Date')
    cookies('document.cookie="z=New; Max-Age=-1; Path=/";','')
    cookies('document.cookie="t=Old; Expires=Wed, 01 Jan 1997 00:00:00 GMT; Path=/";','')
    cookies('document.cookie="w=Kept; Max-Age=3; Expires=Wed, 01 Jan 1997 00:00:00 GMT; Path=/";','w=Kept')
    cookies('document.cookie="w=Temp; Path=/";','w=Temp')
    q.t.put(CACHE_FLAGS,b'\0');q.t.put(COOKIES,bytes(8192))
    cookies('','')
    import datetime
    def clock(date):
        now=int((date-datetime.datetime(2000,1,1)).total_seconds())
        q.t.put(NOW_T,struct.pack('<Q',now))
    instant=datetime.datetime(2028,2,29,23,59,59)
    clock(instant-datetime.timedelta(seconds=1))
    cookies('document.cookie="d=no; Expires=Tue, 30 Feb 2028 23:59:59 GMT; Path=/";','')
    cookies('document.cookie="d=ok; Expires=Tue, 29 Feb 2028 23:59:59 GMT; Path=/";','d=ok')
    clock(instant)
    cookies('','')
    cookies('document.cookie="m=ok; Max-Age=99999999999999; Path=/";','m=ok')
    clock(instant+datetime.timedelta(days=400,seconds=-1))
    cookies('','m=ok')
    clock(instant+datetime.timedelta(days=400))
    cookies('','')
    print('PASS leap day, invalid calendar date and 400-day cap')
    print('PASS persistent cookie expiry boundary, deletion, attribute precedence and session replacement')
    for n in (0,1,9,10,99,100,124,125,4093,8192,65536):
        src='fetch("/submit",{method:"POST",body:"'+'a'*n+'"}).then(r=>r.text());'
        assert q.load(src)==0,n
        flag,size,offset,span=struct.unpack_from('<IIII',q.t.mem,FIRST+384)
        assert flag==65537 and n==span==size
        assert bytes(q.t.mem[offset:offset+n])==b'a'*n
    assert q.load('fetch("/submit",{method:"POST",body:new Blob(['+','.join(['"item"']*16)+'])}).then(r=>r.text());')==-1
    assert q.load('fetch("/submit",{method:"PUT"}).then(r=>r.text());')==-1
    print('PASS eleven POST snapshot sizes, vector and method refusals')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
