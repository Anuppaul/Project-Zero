"""Host ABI probes for the exact signed interpreter, with a manual tick source."""
from script44ae4 import *
from js44ae4 import JS_N
from extent44ae4 import unpack

def entry(a):
    a.l('step')
    a.h('4889a5'+d(SP)+'c785'+d(HANDLING)+d(1)+'c785'+d(JS_N)+d(0))
    a.h('48c7c6ffffffff');a.r('e8','js_entry');a.h('85c0');a.r('0f84','empty_step')
    a.h('488d5c0500 833b04');a.r('0f84','failed')
    a.h('8bbd'+d(END)+'488dbc3d'+d(DEST)+'48c7c6feffffff')
    a.r('e8','js_entry')
    a.h('4829ef 81ef'+d(DEST)+'89bd'+d(END)+'6a0158')
    a.l('empty_step');a.h('c3')
    emit(a)

class Queue:
    def __init__(self):
        assert unpack(release()[1][NAME]).count(interpreter())==1
        self.t=Test(entry,['unit','step'])
    def word(self,k):return struct.unpack_from('<I',self.t.mem,k)[0]
    def load(self,src):
        page=('<body><p id="out">?</p><script>'+src+'</script></body>').encode()
        t=self.t
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/checks\0')
        t.put(END,struct.pack('<I',len(page)))
        t.put(HTML,struct.pack('<Q',t.base+HTTP))
        t.arena[0x200000+HTTP:0x200000+HTTP+len(page)+64]=page+bytes(64)
        return t.run('unit')
    def value(self):
        src=self.t.arena[0x100000:0x100000+self.word(END)]
        return src.split(b'<p id="out">')[1].split(b'</p>')[0].decode()
    def step(self,tick):
        self.t.put(FAKE_NOW,struct.pack('<Q',tick))
        return self.t.run('step')

def cases():
    put='document.getElementById("out").textContent='
    for i in range(20):
        yield f'Promise.resolve({i}).then(x=>x*3+1).then(v=>{{{put}v;}});'
        yield f'Promise.reject({i}).then(x=>x*2).catch(err=>err+4).then(v=>{{{put}v;}});'
        yield f'Promise.resolve({i}).then(function(v){{return v+6;}}).finally(()=>{{let z=1;}}).then(x=>{{{put}x;}});'
    for val in ['"River"','"কলকাতা"','"Ferry"','true','false','null']:
        yield f'Promise.resolve({val}).then(value=>{{{put}value;}});'
    yield 'let n=1;queueMicrotask(()=>{n=n*10+2;});n=3;queueMicrotask(()=>{'+put+'n;});'
    yield 'let n=0;Promise.resolve(2).then(x=>{n=x;}).then(()=>{'+put+'n;});queueMicrotask(()=>{n=n*10+3;});'
    yield 'let n=0;queueMicrotask(()=>{n=4;queueMicrotask(()=>{'+put+'n;});});queueMicrotask(()=>{n++;});'
    yield 'Promise.reject("closed").catch(err=>{'+put+'err;});'

def run():
    from playwright.sync_api import sync_playwright
    import shutil
    q=Queue()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        page=b.new_context(offline=True).new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        print('Reference Chromium',b.version,'offline')
        for i,src in enumerate(cases(),1):
            page.goto('about:blank')
            page.set_content('<p id="out">?</p><script>'+src+'</script>')
            expected=page.locator('#out').text_content()
            assert expected!='?' and not errors,(src,errors)
            assert q.load(src)==0 and q.word(PENDING)==0,src
            assert q.value()==expected,(i,src,q.value(),expected)
        b.close()
    assert i==70
    print('PASS 70 Chromium comparisons for reactions, recovery, finally, primitive values and microtask order')
    for ms in [0,1,9,10,11,25,95,100,1000,5000,2147483647]:
        assert q.load(f'let n=0;setTimeout(()=>{{n++;}},{ms});')==0
        deadline=(ms+9)//10+1
        assert q.step(deadline-1)==0 and q.word(VARS+16)==0
        assert q.step(deadline)==1 and q.word(VARS+16)==1
        assert q.step(deadline+1)==0 and q.word(PENDING)==0
    print('PASS 11 timeout boundaries, no early execution or duplicate delivery')
    assert q.load('let n=0;let i=setInterval(()=>{n++;if(n==3){clearInterval(i);}},10);')==0
    for tick in (2,4,6):assert q.step(tick)==1 and q.word(VARS+16)==tick//2
    assert q.step(99)==0 and q.word(PENDING)==0
    assert q.load('let n=0;setTimeout(()=>{n=9;},50);setTimeout(()=>{n=1;queueMicrotask(()=>{n++;});},10);')==0
    assert q.step(7)==1 and q.word(VARS+16)==2
    assert q.step(7)==1 and q.word(VARS+16)==9
    assert q.load('let n=0;let i=setTimeout(()=>{n=1;},0);clearTimeout(i);')==0 and q.step(2)==0
    assert q.load('let n=0;setTimeout(()=>{n=1;},0);')==0
    assert q.load('let n=7;')==0 and q.step(20)==0 and q.word(VARS+16)==7
    print('PASS interval self-cancel, earliest due, microtask checkpoint, cancellation and document replacement')
    timer='setTimeout(()=>{},0);'
    assert q.load(timer*17)==0 and q.word(PENDING)==17
    for i in range(17):assert q.step(1)==1
    assert q.word(PENDING)==0
    for source in [timer*18,'queueMicrotask(()=>{'+' '*352+'});','Promise.resolve(1)'+'.then(x=>x)'*5+';',
                   'setInterval(()=>{n++;},);','Promise.resolve({a:1}).then(v=>{});','fetch("//'+('x'*320)+'");']:
        assert q.load(source)==-1,source
    print('PASS 17 simultaneous slots, full drain and six limit or grammar refusals')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
