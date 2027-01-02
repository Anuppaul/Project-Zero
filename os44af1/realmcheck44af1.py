"""External reference only. Compare native markup with isolated local Chromium pages."""
from interop44af1 import *

def samples():
    for n in (0,1,3,7,12,19,32,47):
        k=str(n)
        yield f'window.score={k};self.score+=2;', 'globalThis.score'
        yield f'const a={{n:{k}}};const b=Object.create(a);a.n+=1;', 'b.n'
        yield f'const a={{n:{k}}};const b=Object.create(a);b.n=4;', 'b.n+a.n'
        yield f'const a={{n:{k}}};const b=Object.create(a);const c=Object.getPrototypeOf(b);', 'c.n'
        yield f'const z=Object.create(null);z.n={k};', 'z.n'
        yield 'function Item(n){this.x=n;}Item.prototype.fee=4;Item.prototype.total=function(q){return this.x*q+this.fee;};const i=new Item('+k+');Item.prototype.fee=7;', 'i.total(2)'
        yield 'const fn=function(x){return x*2;};','fn('+k+')'
        yield 'const t=(function(){return '+k+';})();','t'
        yield 'let out=0;try{throw '+k+';}catch(e){out=e;}finally{out++;}', 'out'
        yield 'let out=0;function f(n){throw n*2;}try{f('+k+');}catch(n){out=n;}', 'out'
        yield 'let out=0;try{try{throw '+k+';}catch(n){throw n+2;}finally{out=3;}}catch(e){out+=e;}', 'out'
        yield 'let out=0;function f(){try{throw 1;}finally{return '+k+';}}out=f();','out'
        yield 'let out=0;try{throw new Error("ferry'+k+'");}catch(e){out=e.message;}', 'out'
        yield 'let out=0;for(let i=0;i<'+k+';i++){out+=i;}', 'out'
        yield 'let out=0;for(let i='+k+';i>0;i--){out+=i;}', 'out'
        yield 'const a=['+k+'];const b=a.map(x=>{return x*3;});','b[0]'
        yield 'const a=null;', 'a?.n??'+k
        yield '', 'Number("'+k+'")'
    for expr in ['p.get("a")','p.get("b")','p.has("z")','p.has("other")','p.get("z")','p.get("other")??"none"','p.get("a")??"none"']:
        yield 'const p=new URLSearchParams("?a=North+Bank&b=%42engal&a=east&z");',expr
    yield 'const n=5;let out=0;try{for(const n of [1,2]){throw n;}}catch(e){out=n+e;}', 'out'
    yield 'let out=0;try{for(let i=0;i<4;i++){throw 6;}}catch(n){out=n;}', 'out'

def run():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(emit,['unit'])
    times=[]
    def native(raw):
        t.put(FOCUS,bytes(0x5000));t.put(PATH,b'/checks\0')
        t.put(END,struct.pack('<I',len(raw)));t.put(HTML,struct.pack('<Q',t.base+HTTP))
        start=0x200000+HTTP
        t.arena[start:start+len(raw)+64]=raw+bytes(64)
        before=time.perf_counter_ns()
        status=t.run('unit')
        times.append(time.perf_counter_ns()-before)
        if status==-1:return None
        assert status==0
        end=struct.unpack_from('<I',t.mem,END)[0]
        return t.arena[0x100000:0x100000+end].split(b'<p id="out">')[1].split(b'</p>')[0].decode()
    def pagebody(setup,expr):
        return '<p id="out">pending</p><script>'+setup+'document.getElementById("out").textContent='+expr+';</script>'
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        print('Reference',b.version,'offline, generated documents only')
        ctx=b.new_context(offline=True,service_workers='block')
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda event:errors.append(str(event)))
        for i,(setup,expr) in enumerate(samples(),1):
            html=pagebody(setup,expr)
            page.goto('about:blank')
            page.set_content(html)
            assert not errors,errors
            expected=page.locator('#out').text_content()
            value=native(html.encode())
            assert expected==value and value!='pending',(i,setup,expr,expected,value)
        b.close()
    print('PASS',i,'Chromium comparisons for window, inheritance, functions, exceptions, loops, expressions and URLSearchParams')
    print('Host native compose and script microseconds, median',round(statistics.median(times)/1000,2),'p95',round(sorted(times)[int(.95*i)]/1000,2))
    for setup in ['throw 1;','try{throw 1;}finally{window.n=1;}',
                  'try{missing();}catch(e){window.n=1;}','const a=new Missing();',
                  'for(let i=0;i<70000;i++){window.n=i;}']:
        assert native(pagebody(setup,'1').encode()) is None,setup
    assert native(pagebody('window.privateValue=3;', 'window.privateValue').encode())=='3'
    assert native(pagebody('', 'window.privateValue').encode())!='3'
    print('PASS five refusal paths and fresh document globals')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
