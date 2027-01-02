"""External differential checks for the signed native engine. No networking."""
from scriptpolicy44ae6 import *
from js44ae6 import JS_N
from playwright.sync_api import sync_playwright
import shutil

def main():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(emit,['unit'])
    def run(code):
        body=b'<p id="out">empty</p><script>'+code.encode()+b'</script>'
        assert len(body)<300000
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/checks\0')
        t.put(HEADLEN,bytes(4))
        t.put(JS_N,bytes(4))
        t.put(END,struct.pack('<I',len(body)))
        t.put(HTML,struct.pack('<Q',t.base+HTTP))
        k=0x200000+HTTP
        t.arena[k:k+len(body)+64]=body+bytes(64)
        status=t.run('unit')
        assert status in [0,-1]
        if status:return None
        assert not struct.unpack_from('<Q',t.mem,SCOPE6)[0]
        end=struct.unpack_from('<I',t.mem,END)[0]
        return t.arena[0x100000:0x100000+end].split(b'id="out">')[1].split(b'</p>')[0].decode()
    write='document.getElementById("out").textContent='
    cases=[
        ('let x=2;{let x=10;x++;}','x'),
        ('let x=2;let y=0;{let x=4;{const x=7;y=x;}y+=x;}','y+x'),
        ('let v=3;{var a=7;let v=9;}','v+a'),
        ('let y=0;let i=0;while(i<10){let x=i;y+=x;i++;}','y'),
        ('let a=1;function f(x){{let x=5;a+=x;}return x;}let n=f(7);','n+a'),
        ('let a=7;try{let a=4;throw 3;}catch(e){a+=e;}','a'),
        ('let x=3;let y=eval("x*4+1");','y'),
        ('let x=9;eval("let x=4;x++;");','x'),
        ('let x=2;{let x=5;eval("x++;");}','x'),
        ('let x=0;'+'x++;'*25000,'x'),
    ]+[('',k) for k in ('document.charset','document.characterSet','document.visibilityState','navigator.appName')]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        ctx=browser.new_context(offline=True,service_workers='block')
        for pre,expr in cases:
            page=ctx.new_page()
            errors=[]
            page.on('pageerror',lambda e:errors.append(e))
            code=pre+write+expr+';'
            actual=run(code)
            page.set_content('<p id="out">empty</p><script>'+code+'</script>')
            expected=page.locator('#out').text_content()
            assert not errors and actual==expected,(pre[:55],expr,actual,expected,errors)
            page.close()
        print('PASS',len(cases),'isolated native comparisons with Chromium',browser.version)
        browser.close()
    for n in (2049,16384,65535,65536):
        code='let x=0;'+'x++;'*n
        value=run(code)
        assert (value is None)==(n>=STEPS6),(n,value)
        print('PASS',len(code),'source bytes',n+1,'statements','refused' if value is None else 'accepted')
    for src in ['{const n=4;n++;}','{let n=1;let n=2;}','{let z=1;}z++;',
                'let a=eval("3+");','let a=eval("3;4");','let a=eval("1/0");',
                '{'+''.join('let x%d=1;'%i for i in range(7))+'}']:
        assert run(src) is None,src
    assert run(write+'42;')=='42'
    print('PASS seven scope and evaluation refusals and clean replacement')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    main()
