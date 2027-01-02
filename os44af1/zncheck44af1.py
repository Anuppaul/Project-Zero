"""External differential tests of the installed component bytes and its embedding."""
import random,shutil,hashlib
from scriptpolicy44af1 import *
from js44af1 import engine,JS_N
from znbee44af1 import MAGIC,ENTRIES
from edges44af1 import compact,ORIGIN
from playwright.sync_api import sync_playwright
from statistics import median
from time import perf_counter_ns

def directory():
    raw=unpack(release()[1][NAME])
    a=Bytes()
    with compact():
        engine(a)
        a.l('failed')
        code=a.finish()
    assert raw.count(code)==1 and code.count(MAGIC)==1
    base=code.index(MAGIC)
    entries=[]
    for i,key in enumerate(ENTRIES):
        field=base+8+4*i
        end=field+4+struct.unpack_from('<i',code,field)[0]
        assert end==a.labels[key]-ORIGIN and field<end<len(code)
        entries.append(end-base)
    assert entries==sorted(set(entries))
    print('PASS component directory',entries,'bytes',entries[-1],'SHA256',hashlib.sha256(code[base:base+entries[-1]]).hexdigest())

def main():
    directory()
    t=Test(emit,['unit'])
    def metrics():return struct.unpack_from('<4I',t.mem,ZN)
    def run(code,policy=b''):
        body=b'<p id="out">empty</p><script nonce="ABcd">'+code.encode()+b'</script>'
        if not policy:body=body.replace(b' nonce="ABcd"',b'')
        head=b'HTTP/1.1 200 OK\r\ncontent-type: text/html\r\n'+policy+b'\r\n'
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/checks\0')
        t.put(HEADLEN,struct.pack('<I',len(head)))
        t.put(JS_N,bytes(4))
        t.put(END,struct.pack('<I',len(body)))
        t.put(HTML,struct.pack('<Q',t.base+HTTP+len(head)))
        k=0x200000+HTTP
        t.arena[k:k+len(head+body)+64]=head+body+bytes(64)
        status=t.run('unit')
        assert status in [0,-1]
        if status:return None
        end=struct.unpack_from('<I',t.mem,END)[0]
        assert b'id="out">' in t.arena[0x100000:0x100000+end],(code[:90],metrics(),end,t.arena[0x100000:0x100000+min(end,150)])
        return t.arena[0x100000:0x100000+end].split(b'id="out">')[1].split(b'</p>')[0].decode()
    write='document.getElementById("out").textContent=y;'
    rng=random.Random(4401)
    cases=[]
    for op in ('+','-','*','%','<<','>>','|','&','^'):
        for i in range(24):
            a,b=rng.randint(1,40),rng.randint(-120,120)
            cases.append((f'const f=(n)=>x=>x{op}n;const a=f({a});let y=a({b});',(1,1,0,1) if op in '+-*' else (1,1,1,0)))
    for expr in ('x+3*7','((x<<1)^3)-5','~x','-(x%7)','+x','x+2<<3','x*4/2','(x|1)&15','x /* n */ * 9','x^1&3|4','x*0+5'):
        for val in [-11,0,21]:
            cases.append((f'const a=x=>{expr};let y=a({val});',(1,0,1,0)))
    for src,counters in [
        ('const f=x=>y=>y+x;const a=f(6);const b=f(8);let y=a(7)+b(2);',(1,2,0,2)),
        ('const f=x=>x=>x*3;let y=f(9)(7);',(1,1,1,0)),
        ('const f=x=>x*2+1;let y=f(f(5));',(1,0,2,0)),
        ('const f=x=>y=>y-x;const a=f(8);let k=[a];let y=k[0](12);',(1,1,0,1)),
        ('const f=a=>b=>b+a;const k={m:f(8)};let q=Object.create(k);let y=q.m(3);',(1,1,0,1)),
        ('const f=a=>b=>b+a;const k={m:f(8)};'+'{let k={n:1};}'*120+'let y=k.m(3);',(1,1,0,1)),
        ('const f=x=>x'+'+1'*28+';let y=f(0);',(1,0,1,0)),
        ('const f=x=>~x'+'+1'*28+';let y=f(0);',(1,0,1,0))]:
        cases.append((src,counters))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        page=browser.new_context(offline=True,service_workers='block').new_page()
        for src,expected in cases:
            ref=page.evaluate('()=>{'+src+'return String(y)}')
            got=run(src+write)
            assert got==ref and metrics()==expected,(src[:90],ref,got,metrics(),expected)
            if len(src)>1000:
                assert struct.unpack_from('<I',t.mem,RUNS)[0]>=2
                print('PASS retained object closure across collections',struct.unpack_from('<I',t.mem,RUNS)[0])
        print('PASS',len(cases),'Chromium differential results and exact dispatch counts',browser.version)
        browser.close()
    bad=['x=>','x=>x+','x=>unknown','x=>x/0','x=>x/3','x=>x*2147483647',
         'a=>a+2147483647','x=>x||1','x=>x++','x=>x--','x=>x>>>1','x=>x**2',
         'x=>01','x=>1.5','x=>x'+'+1'*29,'x=>'+('('*14)+'x'+(')'*14),
         'x=>x+/*','x=>x%0','null=>null','(class)=>class','x\n=>x','x=>y=>z=>x']
    for expr in bad:
        assert run('const a='+expr+';let y=a(4);'+write) is None,expr
    for extra in ['a()','a(1,2)','a("hello")','a(1','a(1+2,)']:
        assert run('const a=x=>x;let y='+extra+';'+write) is None,extra
    print('PASS',len(bad)+5,'unsupported expressions, arithmetic limits and malformed calls refused')
    code='const f=a=>b=>b*a;const q=f(6);let y=q(7);'+write
    for nonce,expect in [(b'ABcd','42'),(b'ABce','empty')]:
        assert run(code,b"content-security-policy: script-src 'nonce-"+nonce+b"'\r\n")==expect
        assert metrics()==((1,1,0,1) if expect=='42' else (0,0,0,0))
    assert run('let y=5;'+write)=='5' and metrics()==(0,0,0,0)
    print('PASS nonce allowed and denied, fresh document clears metrics')
    for expr in ('b*a','a*b'):
        src='const f=a=>b=>'+expr+';const q=f(6);let y=0;'+'y+=q(7);'*500+write
        samples=[]
        for i in range(110):
            start=perf_counter_ns()
            assert run(src)=='21000'
            if i>=10:samples.append(perf_counter_ns()-start)
        assert metrics()==((1,1,0,500) if expr=='b*a' else (1,1,500,0))
        print('PASS host composition plus 500 calls',expr,'100 samples median us',median(samples)/1000,'p95 us',sorted(samples)[94]/1000)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    main()
