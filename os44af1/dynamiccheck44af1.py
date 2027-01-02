"""Host tests of guest records. The transfer stub only exposes a fixed JS body."""
from scriptpolicy44af1 import *

def supply(a):
    a.l('unit');a.h('4889a5'+d(SP));a.r('e8','compose');a.h('31c0c3')
    a.l('target_end');a.h('31c0c3')
    a.l('transfer');a.h('c785'+d(HEADLEN)+d(8192)+'8b85'+d(0x1300)+'0500200000 8985'+d(USED)+'c3')
    a.l('failed');a.h('488ba5'+d(SP)+'6aff58c3')
    resources(a)

def samples():
    return [
        ('let $a=3,b=4;','b+$a',7),
        ('var a=/* a } */3, b=4;', 'a+b',7),
        ('let a=0;(function(x){/* } */a=x;}(7));','a',7),
        ('let a=0;(()=>{a=7;})();','a',7),
        ('let a=0;(function(){var flag=true;(function(){flag&&a++;}).call(this);})();','a',1),
        ('let a=0;(function(){var flag=false;(function(){flag&&missing("a","b");}).call(this);})();','a',0),
        ('window.store=window.store||{};window.store.c=window.store.c||{cap:7};','window.store.c.cap',7),
        ('let x=5||missing(1,2);','x',5),
        ('let x=0||7;','x',7),
        ('let x=0&&missing(2);','x',0),
        ('let x=true&&7;','x',7),
        ('let active=false;let x=0;active||x++;','x',1),
        ('let active=true;let x=0;active||missing();','x',0),
        ('let x=4;eval("x+=3;");','x',7),
        ('let x=10;eval(\'x-=3;\');','x',7),
        ('let x=0;const s=document.createElement("script");s.text="x=7;";document.body.append(s);','x',7),
        ('let x=0;const s=document.createElement("script");s.textContent="x++;";document.head.appendChild(s);document.head.appendChild(s);','x',1)]
DOM='document.getElementById("out").textContent='

def harness():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(supply,['unit'])
    def check(code,policy='',payload='',fail=False,requests=0,runs=0):
        attr=' nonce="Active5"' if policy else ''
        page=('<body><p id="out">old</p><script'+attr+'>'+code+'</script></body>').encode()
        head=b'HTTP/1.1 200 OK\r\ncontent-type: text/html\r\n'+(b'content-security-policy: '+policy.encode()+b'\r\n' if policy else b'')+b'\r\n'
        assert len(head+page)<8000 and len(payload)<8000
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/checks\0')
        t.put(HEADLEN,struct.pack('<I',len(head)))
        t.put(END,struct.pack('<I',len(page)))
        t.put(HTML,struct.pack('<Q',t.base+HTTP+len(head)))
        off=0x200000+HTTP
        t.arena[off:off+len(head+page)+64]=head+page+bytes(64)
        t.arena[off+8192:off+8192+len(payload)]=payload.encode()
        t.put(0x1300,struct.pack('<I',len(payload)))
        status=t.run('unit')
        def read(k):return struct.unpack_from('<I',t.mem,k)[0]
        assert status==(-1 if fail else 0) and read(COUNT_H)==requests,(status,code,read(COUNT_H))
        if fail:return
        assert read(DYN_RUNS)==runs and not read(PASSIVE),(code,read(DYN_RUNS))
        doc=t.arena[0x100000:0x100000+read(END)]
        return doc.split(b'<p id="out">')[1].split(b'</p>')[0].decode()
    return check

def run():
    check=harness()
    for pre,expr,result in samples():
        assert check(pre+DOM+expr+';',runs=int('createElement' in pre))==str(result),pre
    print('PASS',len(samples()),'statement, expression, closure and inline script cases')
    key="script-src 'nonce-Active5'"
    init='let x=0;const s=document.createElement("script");'
    insert='document.head.appendChild(s);'
    after='window.onload=()=>{'+DOM+'x;};'
    src='s.src="/amount.js";'
    for nonce in ['Active5','active5','Active','', 'Active55']:
        n=int(nonce=='Active5')
        prefix=init+'s.nonce="'+nonce+'";'
        assert check(prefix+src+'s.onload=()=>{x+=3;};'+insert+insert+after,key,'x+=4;',requests=n,runs=n)==str(7*n)
        assert check(prefix+'s.text="x=7;";'+insert+DOM+'x;',key,runs=n)==str(7*n)
    print('PASS ten dynamic nonce decisions including exact match, case, length and empty value')
    for event in ['', 'document.addEventListener("DOMContentLoaded",()=>{']:
        code=init+src+'s.onload=function(){x+=3;};'+event+insert+('});' if event else '')+after
        assert check(code,"script-src 'self' 'nonce-Active5'",'x=4;',requests=1,runs=1)=='7'
    for count in (1,2,4,8):
        code='let x=0;'+''.join(f'const s{i}=document.createElement("script");s{i}.src="/a{i}.js";document.head.append(s{i});' for i in range(count))
        assert check(code+after,payload='x++;',requests=count,runs=count)==str(count)
    print('PASS insertion during parsing and DOMContentLoaded, one to eight external loads and load callbacks')
    for code in ['let x=/* never closed','let x=1;eval("x=;");',
                 init+'s.src="//elsewhere.test/x.js";'+insert,
                 init+'s.src="https://elsewhere.test/x.js";'+insert,
                 init+'s.innerHTML="ignored";',
                 ''.join(f'let n{i}=document.createElement("script");' for i in range(9))]:
        check(code,fail=True)
    assert check('let a=7;'+DOM+'a;')=='7'
    print('PASS six parser, source and quota refusals followed by clean document replacement')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
