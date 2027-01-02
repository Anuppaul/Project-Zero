"""External differential tests on generated pages. Only the test browser
receives these local documents. The guest uses the signed interpreter bytes.
"""
import random
import shutil
import statistics
import struct
import time
from playwright.sync_api import sync_playwright
from script44o import Test,emit,FOCUS,PATH,END,HTML,HTTP,release,NAME,interpreter
from extent44o import unpack

def cases():
    doc='<section id="s"><div id="root">'+''.join(
        f'<span class="blue item">{i}</span>' for i in range(125)
    )+'</div><span class="item">last</span></section>'
    begin="""const root=document.querySelector('div#root');
    const all=root.querySelectorAll('SPAN.item.blue');
    const e=all.item(60);"""
    for i in [0,1,58,59,60,61,118,119,120,124]:
        for key in [f'all[{i}].textContent',f'all.item({i}).textContent']:
            yield doc,begin,key
    for expr in ['e.matches("span.blue.item")','e.matches("span.missing")',
                 'e.closest("section").id','e.closest(".absent")','e.closest("span").textContent',
                 'root.querySelectorAll(".item").length','root.querySelector(".item").textContent',
                 'root.querySelectorAll("*").length','all.item(125)','all.length']:
        yield doc,begin,expr
    for expr in ['all.length','e.isConnected','all[60].textContent','root.querySelectorAll(".item").length']:
        yield doc,begin+'e.remove();',expr
    for text in ['','বাংলা','Test','😀','Kolkata বাংলা 😀']:
        yield '',f'let s="{text}";','s.length'
    rng=random.Random(4451)
    for _ in range(80):
        values=[rng.randrange(1,500) for _ in range(rng.randrange(1,50))]
        a,b,index=[rng.randrange(-55,55),rng.randrange(-55,55),rng.randrange(-len(values),len(values))]
        yield '',f"""const a={values};let b=a.slice({a},{b});
        const orig=a.at({index});a.reverse();a.unshift(34);let h=a.shift();""",'orig+b.length+h+a.at(-1)'
    yield '',"let o={name:'East'};let a=[o];let b=a.slice();o.name='West';",'b[0].name'

def run():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(emit,['unit'])
    elapsed=[]
    samples=[]
    def native(raw):
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/checks\0')
        t.put(END,struct.pack('<I',len(raw)))
        t.put(HTML,struct.pack('<Q',t.base+HTTP))
        t.arena[0x200000+HTTP:0x200000+HTTP+len(raw)+64]=raw+bytes(64)
        start=time.perf_counter_ns()
        status=t.run('unit')
        elapsed.append(time.perf_counter_ns()-start)
        assert status==0
        end=struct.unpack_from('<I',t.mem,END)[0]
        output=t.arena[0x100000:0x100000+end]
        assert output.count(b'<p id="out">')==1
        return output.split(b'<p id="out">')[1].split(b'</p>')[0].decode()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        print('External reference Chromium',b.version,'offline, fresh document per sample')
        ctx=b.new_context(offline=True,service_workers='block')
        page=ctx.new_page()
        page.route('**/*',lambda route:route.abort())
        errors=[]
        page.on('pageerror',lambda event:errors.append(str(event)))
        for i,(doc,setup,expr) in enumerate(cases()):
            raw=(doc+'<p id="out">pending</p><script>'+setup+
                 'document.getElementById("out").textContent='+expr+';</script>')
            page.goto('about:blank')
            page.set_content(raw)
            assert not errors,errors
            expected=page.locator('#out').text_content()
            actual=native(raw.encode())
            assert actual==expected and expected!='pending',(i,expr,repr(expected),repr(actual))
            samples.append(raw.encode())
        b.close()
    assert len(samples)==120
    print('PASS 120 matching script results including 34 DOM, 5 UTF-16 lengths and 81 array cases')
    elapsed.clear()
    for _ in range(5):
        for raw in samples:native(raw)
    print('Host native compose plus interpretation, 600 calls, microseconds, median',
          round(statistics.median(elapsed)/1000,2),'p95',round(sorted(elapsed)[569]/1000,2))
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
