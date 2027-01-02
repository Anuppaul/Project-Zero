"""Offline differential test of the signed dispatcher with actual DOM listeners."""
import shutil
import struct
from playwright.sync_api import sync_playwright
from script44af1 import (Test,emit,SP,HANDLING,END,HTML,HTTP,FOCUS,DEST,VARS,d,
                       release,NAME,interpreter)
from js44af1 import JS_N
from extent44af1 import unpack

def entry(a):
    # Host ABI bridge. The QMP test exercises the actual action producer.
    a.l('send')
    a.h('4889a5'+d(SP)+'c785'+d(HANDLING)+d(1)+'c785'+d(JS_N)+d(0))
    a.h('488d9d'+d(0x88000)+'8bbd'+d(END)+'488dbc3d'+d(DEST)+'31f6')
    a.r('e8','js_entry')
    a.h('31c0 c3')
    emit(a)

def cases():
    for kind in ['click','input']:
        for at in range(-1,8):
            for stop in ['stopPropagation','stopImmediatePropagation'] if at>=0 else ['']:
                tag='<button id="b">Button</button>' if kind=='click' else '<input id="b" type="text">'
                body='<body><div id="a">'+tag+'</div><script>let n=0;'
                body+='const a=document.getElementById("a");const b=document.getElementById("b");'
                for i,(owner,capture) in enumerate([('document',1),('a',1),('b',1),('b',1),
                                                      ('b',0),('b',0),('a',0),('document',0)]):
                    action=f'event.{stop}();' if i==at else ''
                    body+=f'{owner}.addEventListener("{kind}",(event)=>{{n=n*10+{i+1};{action}}},{str(bool(capture)).lower()});'
                yield kind,at,stop,body+'</script></body>'
    for change in ['b.remove();','a.remove();','b.id="moved";','a.appendChild(b);']:
        yield 'click',-1,change,'''<body><div id="a"><button id="b">Button</button></div>
        <script>let n=0;const a=document.getElementById("a");const b=document.getElementById("b");
        document.addEventListener("click",(event)=>{n=event.eventPhase;'''+change+'''},true);
        b.addEventListener("click",(event)=>{n=n*10+event.eventPhase;});
        a.addEventListener("click",(event)=>{n=n*10+event.eventPhase;});
        document.addEventListener("click",(event)=>{n=n*10+event.eventPhase;});</script></body>'''

def run():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(entry,['unit','send'])
    def uint(k):return struct.unpack_from('<I',t.mem,k)[0]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        ctx=browser.new_context(offline=True,service_workers='block')
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda event:errors.append(str(event)))
        total=0
        for kind,at,stop,source in cases():
            page.goto('about:blank')
            page.set_content(source)
            expected=page.evaluate("""kind=>{
                document.getElementById('b').dispatchEvent(new Event(kind,{bubbles:true}));
                return n;
            }""",kind)
            assert expected>0 and not errors,errors
            raw=source.encode()
            t.put(FOCUS,bytes(0x5000))
            t.put(END,struct.pack('<I',len(raw)))
            t.put(HTML,struct.pack('<Q',t.base+HTTP))
            t.arena[0x200000+HTTP:0x200000+HTTP+len(raw)+64]=raw+bytes(64)
            assert t.run('unit')==0,(kind,at,stop)
            markup=t.arena[0x100000:0x100000+uint(END)]
            pos=markup.index(b'<button' if kind=='click' else b'<input')+1
            t.put(0x88000,struct.pack('<I36xQ',1 if kind=='click' else 2,pos))
            assert t.run('send')==0,(kind,at,stop)
            assert uint(VARS+16)==expected,(kind,at,stop,uint(VARS+16),expected)
            total+=1
        print('Chromium',browser.version)
        browser.close()
    assert total==38
    print('PASS 38 event comparisons including click, input, propagation stops, detachment and ID edits')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
