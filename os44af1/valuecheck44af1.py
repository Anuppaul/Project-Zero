"""External differential tests against Chromium plus native Response ABI replay."""
import json,shutil
from jobcheck44af1 import Queue,struct,FIRST,HIGH,LONG,STRINGS,PENDING
from playwright.sync_api import sync_playwright
WRITE='document.getElementById("out").textContent='

def pages():
    for n in range(1,31):
        rec={'stops':[None,{'fare':n-16,'name':'Belur','ok':True}],'a':[1,n]}
        for expr in ('v.stops[1].fare+v.a[1]','v.stops[1].name','v.stops[1].ok','v.a.length'):
            yield "const v=JSON.parse('"+json.dumps(rec)+"');"+WRITE+expr+';'
        yield "const v=JSON.parse('"+json.dumps(rec)+"');const s=JSON.stringify(v);"+WRITE+'s;'
        yield ('let x=1;async function f(){const base='+str(n)+';const y=await Promise.resolve(base+4);'
               'const z=await Promise.resolve(y*3);'+WRITE+'z+x;}f();x=2;')
    for literal,expr in [('{"x":1,"x":7}','v.x'),('["বাংলা😀"]','v[0]'),('["বাংলা😀"]','v[0].length'),
                         ('-2147483648','v'),('[true,false,null]','v[1]'),('[[[7]]]','v[0][0][0]')]:
        yield "const v=JSON.parse('"+literal+"');"+WRITE+expr+';'

def run():
    q=Queue()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        page=b.new_context(offline=True).new_page()
        print('External reference',b.version,'offline')
        for i,src in enumerate(pages(),1):
            page.goto('about:blank')
            page.set_content('<p id="out">?</p><script>'+src+'</script>')
            expected=page.locator('#out').text_content()
            assert expected!='?' and q.load(src)==0 and q.word(PENDING)==0,(i,src)
            assert q.value()==expected,(i,q.value(),expected)
        b.close()
    print('PASS',i,'Chromium results for JSON.parse, JSON.stringify and suspended local declarations')
    assert q.load('let v=[];v.push(v);const s=JSON.stringify(v);')==-1
    print('PASS cyclic serialization refused')
    # Supply bytes as a settled, tagged Response at the interpreter ABI.
    # Real TLS and NIC delivery are tested independently in pair44af1.
    def replay(data,expr='v.x',bad=False):
        script='fetch("/data").then(r=>r.json()).then(v=>{'+WRITE+expr+';}).catch(err=>{'+WRITE+'err;});'
        assert q.load(script)==0 and q.word(FIRST)==4
        def write(pos,num):q.t.put(pos,struct.pack('<I',num))
        q.t.put(LONG,struct.pack('<I',len(data))+data)
        write(HIGH,4+len(data));write(FIRST,1);write(FIRST+32,10);write(FIRST+36,LONG-STRINGS)
        assert q.step(1)==1 and q.word(PENDING)==0,data[:35]
        val=q.value()
        if bad:assert val=='SyntaxError',(data[:35],val)
        return val
    positives=[(b'{"x":"\\u09ac\\u09be\\u0982\\u09b2\\u09be"}','বাংলা'),
               (b'{"x":"\\ud83d\\ude80"}','🚀'),(b'{"x":"a\\tb\\/c"}','a\tb/c'),
               (b'{"x":-12.50e+01}','-12.50e+01'),(b'{"x":2147483648}','2147483648'),
               (b'{"x":-2147483649}','-2147483649'),(b'{"x":2147483647}','2147483647')]
    for data,val in positives:assert replay(data)==val,(data,val)
    for length in [447,448,4096,65536,131072,196500]:
        assert replay(b'{"x":"'+b'z'*length+b'"}','v.x.length')==str(length)
    print('PASS',len(positives),'Unicode, escape and numeric results plus six response string sizes through 196500 bytes')
    errors=[b'',b' ',b'true false',b'[',b'[]]',b'[0,]',b'{a:3}',b'{"a":}',b'{"a":1,}',b'{"a" 1}',b'013',b'-.1',b'1.',b'1.e2',b'1e',b'1e-',b'NaN',b'Infinity',b'"ab',b'"\\x41"',b'"\\uD800"',b'"\\udc00"',b'"\\uD800\\u0123"',b'"\\u09g1"',b'"a\nb"',b'"\xc0\xaf"',b'"\xe0\x80\xaf"',b'"\xed\xa0\x80"',b'"\xf4\x90\x80\x80"',b'"\xc2"',b'"\xff"',b'['*13+b']'*13,b'[0'+b',1'*60+b']']
    for data in errors:replay(data,bad=True)
    print('PASS',len(errors),'malformed or over-budget responses caught by rejection handler')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
