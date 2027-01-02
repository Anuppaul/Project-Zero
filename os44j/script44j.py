"""Exercise the signed interpreter on x86-64 with all network edges disabled."""
from application44j import *
from resources44h import DEFAULT
from js44j import javascript
from probe44g import Test
from sign44j import release,NAME
import random

def emit(a):
    a.l('unit');a.h('4889a5'+d(SP));a.r('e8','compose');a.h('31c0c3')
    a.l('transfer');a.l('target_end');a.l('failed');a.h('488ba5'+d(SP)+'6aff58c3')
    resources(a)

def suite():
    # The only nonlocal reference in JS is the shared failure exit.
    a=Bytes();a.l('failed');javascript(a);raw=bytearray(a.finish())
    pkg=release()[1][NAME]
    at=pkg.index(raw[:next(i for i,n in a.fix if n=='failed')])
    observed=bytearray(pkg[at:at+len(raw)])
    for off,target in a.fix:
        if target=='failed':
            observed[off:off+4]=raw[off:off+4]
    assert raw==observed
    t=Test(emit,['unit'])
    def test(body):
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/section/doc\0')
        t.put(END,struct.pack('<I',len(body)));t.put(HTML,struct.pack('<Q',t.base+HTTP))
        off=0x200000+HTTP
        t.arena[off:off+len(body)+64]=body+bytes(64)
        result=t.run('unit')
        if result==-1:return None
        assert result==0
        n=struct.unpack_from('<I',t.mem,END)[0]
        html=t.arena[0x100000:0x100000+n]
        assert html.startswith(DEFAULT)
        return html[len(DEFAULT):]
    prefix=b'<body><p id="num">'
    suffix=b'</p><p>Unchanged</p></body>'
    def script(js,old=b'waiting'):
        return test(prefix+old+suffix[:-7]+b'<script>'+js+b'</script></body>')
    setter=b'document.getElementById("num").textContent='
    rng=random.Random(4408)
    for i in range(256):
        x,y,z=(rng.randrange(1,500) for _ in range(3))
        js=b'const alpha = %d; let beta = %d; var delta = %d; beta = beta - delta;'%(x,y,z)
        js+=setter+b'"Count " + ((alpha + 2) * beta + 12 / 3) + " items";'
        want=b'Count %d items'%((x+2)*(y-z)+4)
        assert script(js,b'x'*(i%89))==prefix+want+suffix,i
    assert script(b'let n=5; n++; n+=2; n*=3; n--; n-=7;'+setter+b'n')==prefix+b'16'+suffix
    print('PASS ++, --, +=, -=, *= on a mutable binding')
    print('PASS 256 independent arithmetic and text checks, growth and shrink, operator precedence and negative results')
    assert script(b"// note\ndocument.querySelector('#num').textContent=4+3*8")==prefix+b'28'+suffix
    assert script(setter+b'1;'+setter+b'"New text";')==prefix+b'New text'+suffix
    assert script(setter+'"নদীর ধারে"'.encode())==prefix+'নদীর ধারে'.encode()+suffix
    assert script(b'const n=7;</script><script>'+setter+b'n*2;')==prefix+b'14'+suffix
    assert test(b'<!-- <img src="/ignore"> --><p>Here</p>')==b'<p>Here</p>'
    print('PASS querySelector ID, two updates, Bengali UTF-8, cross-script state and comments')
    for x in range(-30,31):
        for op,truth in [('>',x>2),('<',x<2),('>=',x>=2),('<=',x<=2),('===',x==2),('!==',x!=2),('==',x==2),('!=',x!=2)]:
            js=('let n=%d;function move(){if(n %s 2){n+=3;}else{n-=4;}}move();'%(x,op)).encode()
            assert script(js+setter+b'n;')==prefix+str(x+(3 if truth else -4)).encode()+suffix,(x,op)
    assert script(b'let n=-7; if(n%3===-1){if(1){'+setter+b'"{ok}";}}')==prefix+b'{ok}'+suffix
    for n in range(25):
        code=b'let i=0;let sum=0;while(i<%d){i++;if(i%%2===0){sum+=i;}}'%n
        assert script(code+setter+b'sum;')==prefix+str(sum(range(2,n+1,2))).encode()+suffix
    assert script(b'while(1){}') is None
    assert script(b'if(1){let n=2;}') is None
    print('PASS 25 loop sums, empty infinite loop stopped, unsupported block declaration refused')
    assert script(b'function spin(){spin();} spin();') is None
    assert script(b'if(1){') is None
    assert script(b'let a=4%0;') is None
    print('PASS 488 comparison and named function cases, nested blocks, signed remainder, recursion and malformed input refusal')
    loaded=b'<script>document.addEventListener("DOMContentLoaded",()=>{'+setter+b'19;});</script>'
    assert test(loaded+prefix+b'old'+suffix)==prefix+b'19'+suffix
    print('PASS deferred DOMContentLoaded resolves a target after the registering script')
    listen=b'document.getElementById("num").addEventListener('
    for callback in (b'()=>{n++;}',b'function (){n++;}',b'step'):
        assert script(b'let n=1;function step(){n++;}'+listen+b'"click",'+callback+b');') is not None
        assert struct.unpack_from('<I',t.mem,HANDLER_COUNT)[0]==2
        assert t.mem[LISTENERS+1024+80:LISTENERS+1024+84]==b'n++;'
    assert script((listen+b'"click",()=>{a++;});')*9) is None
    print('PASS copied named, anonymous and arrow callbacks plus registration limit')
    bad=[b'a=1;',b'let a=a;',b'const n=1;n=2;',b'let a=2;let a=3;',b'let n=2147483647+1;',
         b'let x=4/0;',b'var x=3/2;',b'var a=2*2147483647;',b'let n=2+;',b'const a=1;var missing=;',
         b'let x='+b'('*13+b'1'+b')'*13,b'let extremelylongname=1;',b'let a=1;'+b'a=a+1;'*128,
         b''.join(b'let v%d=1;'%i for i in range(33)),setter+b'unknown',setter+b'"<em>x</em>"',
         setter+b'"'+b'x'*1024+b'"',setter+b'"unfinished',setter.replace(b'num',b'none')+b'7']
    for item in bad:assert script(item) is None,item[:64]
    print('PASS',len(bad),'rejections including missing targets, invalid declarations, overflow, excessive nesting and string bounds')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    suite()
