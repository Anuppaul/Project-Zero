"""External reference only. Compare native markup with isolated local Chromium pages."""
from interop44af1 import *

def samples():
    rng=random.Random(440031)
    for length in (0,1,2,4,9,22,59,60):
        for repeat in range(3):
            data=[rng.randrange(-10,15) for _ in range(length)]
            p='const a='+str(data)+';'
            for code in ['a.map((x,i)=>x*3+i).length','a.filter(x=>x<0).length',
                'a.filter(n=>n>=0).map(x=>x*2).reduce((s,x)=>s+x,0)',
                'a.reduce((s,x)=>s-x,35)','a.every(x=>x<=5)','a.some(x=>x!==0)',
                'a.findIndex(x=>x>3)','a.filter(x=>x%2===0).map(n=>n*n).length',
                '`Count: ${a.length}, sum: ${a.reduce((s,n)=>s+n,0)}`']:
                yield p,code
            yield p+'let sum=0;for(const x of a){sum+=x;}','sum'
            if data:
                yield p,'a.map((x,i)=>x-i)[0]'
                yield p,'a.map(n=>`Item ${n}`)[0]'
                yield p+'function f(items,k){const r=items.map(t=>t*k);return r[0];}','f(a,3)'
    for expression in ('a.some(x=>x===7)','a.every(x=>x>4)','!a.some(x=>x===0)',
        'true','false','!false','null','""','"river"','"river"==="river"','"x"!=="y"',
        'true===false','true!==1','1===1','1!==null','null===null','true===true','"0"===0'):
        yield ('const a=[0,7];let result=0;if('+expression+'){result=1;}else{result=2;}'),'result'
    for setup,expr in [
        ('const a=[{v:"a"},{v:"b"},{v:"a"}];','a.filter(t=>t.v==="a").length'),
        ('const a=[true,false,true];','a.filter(x=>!x).length'),
        ('const a=[true,false,true];','a.some(x=>x===false)'),
        ('const a=[1,2];let k=0;let run=true;while(run){k++;run=false;}','k'),
        ('const a=[2,4,8];','a.map(x=>a.filter(y=>y>x).length)[1]'),
        ('const a=[{v:3},{v:1}];','a.filter(row=>row.v>=2)[0].v'),
        ('const a=["",true,0,null,"river"];','a.filter(x=>x).length'),
        ('const a=["tea","milk","water"];','a.filter(t=>t.includes("a")).length'),
        ('let x=19;for(const n of [1,2]){for(let v of [4,8]){x+=v*n;}}','x'),
        ('const n=9;let sum=0;for(let n of [1,2]){sum+=n;}sum+=n;','sum'),
        ('function pick(a){for(const k of a){return k;}return 0;}','pick([8,9])'),
        ('function score(a){let sum=0;for(const n of a){let x=n*3;sum+=x;}return sum;}','score([1,2,3])'),
        ('/* probe */"use strict";const format=4;','`নদী ${format+1}`'),
        ('const a=[1,2];','`Total ${a.reduce((s,n)=>s+n,0)} / ${true} / ${null}`'),
        ('const s=`'+'a'*1024+'`;','s.length')]:
        yield setup,expr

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
    print('PASS',i,'Chromium comparisons for callbacks, for-of, templates and lexical scope')
    print('Host native compose and script microseconds, median',round(statistics.median(times)/1000,2),'p95',round(sorted(times)[int(.95*i)]/1000,2))
    bad=['a.map(x=>)','a.filter((x,x)=>x)','a.reduce((s,x)=>s+x)','a.reduce(x=>x,0)',
         'a.some(x=>unknown)','a.map(n=>n/0)','a.filter(x=>x>0','a.map(x=>{return ;})',
         'a.map(x=>x*2147483647)','`unterminated','`a${`','`<unsafe>`','`'+'x'*1025+'`',
         'a.map(x=>x).map(y=>missing)','a.map(x=>x+1)[2]']
    for case in bad:assert native(pagebody('const a=[2];',case).encode()) is None,case
    for code in ['for(const n of [1]){n++;}','for(const n of 4){}','for(let n of [1]){}let a=n;',
                 '/* incomplete','const a=['+','.join(['1']*46)+'];for(let i of a){for(let j of a){for(let k of a){}}}']:
        assert native(pagebody(code,'1').encode()) is None,code
    print('PASS',len(bad)+5,'input, scope, overflow, template length and execution budget refusals')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
