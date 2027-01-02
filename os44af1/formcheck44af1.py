"""External comparisons of the signed interpreter and interactive control records."""
from jobcheck44af1 import Queue,Test,unpack,release,NAME as PACKAGE,javascript,document
from input44af1 import *
import shutil
from playwright.sync_api import sync_playwright

def samples():
    for value in ('"first"','""','true','null','-17','"কলকাতা"'):
        for action in ('','f.set("x","done");','f.delete("x");'):
            for expr in ('String(f.get("x"))','f.has("x")','JSON.stringify(f.getAll("x"))'):
                yield 'const f=new FormData();f.append("x",'+value+');f.append("a","other");f.append("x","second");'+action+'let x='+expr+';'

def controls():
    raw=document()
    assert unpack(release()[1][PACKAGE]).count(raw)==1
    def emit(a):
        a.l('layout')
        a.h('488dbd'+d(-SCAN)+'488db5'+d(previous.SOURCE-SCAN)+'8b95'+d(FOCUS+60)+'b962020000')
        a.r('e9','document')
        a.l('prepare')
        a.h('4c8d85'+d(ACTIONS+2*64-SCAN)+'48c7c6faffffff')
        a.r('e9','js_entry')
        a.l('failed');a.h('6aff58 c3')
        javascript(a)
        a.l('document');a.raw.extend(raw)
    t=Test(emit,['layout','prepare'])
    def page(src):
        t.put(FOCUS,bytes(0x5000))
        t.put(FOCUS+8,struct.pack('<I',1))
        t.put(FOCUS+60,struct.pack('<I',len(src)))
        i=0x200000-SCAN+previous.SOURCE
        t.arena[i:i+len(src)+64]=src+bytes(64)
        t.put(LAST,b'https://atlas.test/desk\0')
        t.put(BOUND,b'ABCDEF0123456789')
        t.put(VALUES+64,struct.pack('<I',2)+b'a1')
        assert t.run('layout')>0,src
        return t.run('prepare')
    src=b'<body><form method="POST" action="/submit" enctype="multipart/form-data"><input name="note"><input type="file" name="docs"><input type="hidden" name="region" value="East"><button>Save</button></form></body>'
    for mode in (b'file',b'FILE',b'"file"',b"'File'"):
        for extra in (b'',b' multiple'):
            markup=src.replace(b'type="file" name="docs"',b'type='+mode+b' name=docs'+extra)
            assert page(markup)==0
            assert t.mem[MULTIPLE]==bool(extra)
            assert bytes(t.mem[TARGET:TARGET+64]).split(bytes(1))[0]==b'https://atlas.test/submit'
            assert bytes(t.mem[KEY:KEY+5])==b'docs\0'
            prefix,suffix=struct.unpack_from('<II',t.mem,PRE)
            assert bytes(t.mem[BEFORE:BEFORE+prefix])==b'--ABCDEF0123456789\r\nContent-Disposition: form-data; name="note"\r\n\r\na1\r\n'
            assert bytes(t.mem[AFTER:AFTER+suffix])==b'\r\n--ABCDEF0123456789\r\nContent-Disposition: form-data; name="region"\r\n\r\nEast\r\n--ABCDEF0123456789--\r\n'
    print('PASS 8 file control combinations, effective destination, surrounding text and hidden field order')
    origin=b'https://atlas.test'
    for length in (63,64,65,254,255,256,257):
        path=b'/'+b'x'*(length-len(origin)-1)
        assert page(src.replace(b'/submit',path))==(0 if length<=255 else -1),length
        if length<=255:
            assert bytes(t.mem[TARGET:TARGET+length+1])==origin+path+bytes(1)
    print('PASS complete action URLs at 63, 64, 65, 254 and 255 bytes, refusal at 256 and 257')
    for old,new in [(b'POST',b'GET'),(b'POST',b'PUT'),(b'/submit',b'//other.test/post'),(b'/submit',b'https://other.test/post'),(b'/submit',b'/dir#frag'),(b'multipart/form-data',b'text/plain'),(b'name="docs"',b''),(b'docs',b'x'*41),(b'type="hidden"',b'type="file"')]:
        assert page(src.replace(old,new))==-1,(old,new)
    print('PASS 9 invalid form refusals including wrong method, destination, encoding, field and duplicate file input')

def run():
    q=Queue()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        page=b.new_context(offline=True).new_page()
        print('External Chromium',b.version,'offline')
        for i,src in enumerate(samples(),1):
            expected=page.evaluate('()=>{'+src+'return String(x)}')
            assert q.load(src+'document.getElementById("out").textContent=x;')==0,src
            assert q.value()==expected,(src,q.value(),expected)
        # Compare actual encoded bodies. Replace only Chromium's generated
        # separator and normalize its optional terminal CRLF.
        send='fetch("/save",{method:"POST",body:f}).then(r=>r.text());'
        base='const f=new FormData();'
        cases=[
            'f.append("trip","A1");',
            'f.append("a","");f.append("a","কলকাতা");',
            'f.append("a",true);f.append("b",-17);f.append("c",null);',
            'f.append("x",1);f.append("y",2);f.append("x",3);f.set("x","done");',
            'f.append("x",1);f.append("y",2);f.append("x",3);f.delete("x");',
            'f.append("route","a/b");'*60,
            'f.append("note","'+'z'*65539+'");'
        ]
        def body(slot=0):
            method,size,at,length=struct.unpack_from('<IIII',q.t.mem,FIRST+2048*slot+384)
            assert method==0x10401 and size==length and LONG<=at<at+size<=LONG_END
            return bytes(q.t.mem[at:at+size])
        for text in cases:
            src=base+text
            sep,raw=page.evaluate('async()=>{'+src+'const r=new Response(f);return [r.headers.get("Content-Type").split("boundary=")[1],await r.text()]}')
            assert q.load(src+send)==0
            actual=body()
            assert actual==raw.encode().replace(sep.encode(),actual[2:18]).rstrip(b'\r\n')+b'\r\n'
        print('PASS 7 Chromium multipart bodies through a 65539-byte scalar')
        assert q.load(base+send+'f.append("k","one");'+send+'f.set("k","two");'+send)==0
        empty,left,right=[body(i) for i in range(3)]
        assert len(empty)==22 and empty.endswith(b'--\r\n')
        assert b'one' in left and b'two' in right and len({row[2:18] for row in (empty,left,right)})==3
        assert q.load(base+'f.append("k","'+'q'*210000+'");'+send)==-1
        print('PASS empty body and three independent queued boundaries, oversized snapshot refused')
        b.close()
    print('PASS',i,'Chromium FormData comparisons')
    prefix='let f=new FormData();'
    for n in (1,30,60):
        assert q.load(prefix+'f.append("a","b");'*n+'let x=f.getAll("a");document.getElementById("out").textContent=x.length;')==0
        assert q.value()==str(n)
    assert q.load(prefix+'f.append("a","b");'*61)==-1
    assert q.load(prefix+'f.append("name","ok");'+'let z=0;'+'z++;'*50+'document.getElementById("out").textContent=f.get("name");')==0 and q.value()=='ok'
    print('PASS duplicate lengths, 60 pairs, 61st rejected and direct text projection')
    controls()
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
