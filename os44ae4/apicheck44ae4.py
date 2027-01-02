"""Offline comparisons of the signed interpreter with Chromium. No guest dependency."""
from jobcheck44ae4 import Queue,FIRST
from playwright.sync_api import sync_playwright
import shutil,struct

def samples():
    for parts in ['""','"a","bc"','"কলকাতা"','new Uint8Array([0,13,10,255])','"AB",new Uint8Array([0,1,2])']:
        src='const a=new Blob(['+parts+'],{type:"Text/PLAIN"});const f=new File([a,"Z"],"file.bin",{type:"TEXT/HtML",lastModified:371});'
        for attr in ('a.size','a.type','f.size','f.type','f.name','f.lastModified'):
            yield src,attr
        for args in ('0,1','0,99','-3,-1','4,2','1,4,"TEXT/PLAIN"'):
            for attr in ('s.size','s.type'):
                yield src+'const s=f.slice('+args+');',attr
    for ctor in ('new XMLHttpRequest()','new FileReader()'):
        yield 'const a='+ctor+';','a.readyState'
    yield 'const a=new XMLHttpRequest();a.open("GET","/check");','a.readyState'

def run():
    q=Queue()
    out='document.getElementById("out").textContent='
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        page=browser.new_context(offline=True).new_page()
        page.set_content('<base href="https://atlas.test/">')
        print('External Chromium',browser.version,'offline')
        for i,(src,expr) in enumerate(samples(),1):
            expected=page.evaluate('()=>{'+src+'return String('+expr+');}')
            assert q.load(src+'let value='+expr+';'+out+'value;')==0,(src,expr)
            assert q.value()==expected,(src,expr,q.value(),expected)
        print('PASS Chromium metadata, slice and readyState comparisons',i)
        for text in ('Archive','কলকাতা','two parts'):
            src='const a=new Blob(["'+text+'"]);'
            expected=page.evaluate('async()=>{'+src+'return await a.text();}')
            assert q.load(src+'a.text().then(t=>{'+out+'t;});')==0 and q.value()==expected
            assert q.load(src+'const r=new FileReader();r.onload=(e)=>{'+out+'e.target.result;};r.readAsText(a);')==0
            assert q.value()=='?' and q.step(10000)==1 and q.value()==expected
        print('PASS three Blob text promises and three deferred FileReader callbacks')
        for ctor,extra in [('Blob',''),('File',',"test.bin"')]:
            for name in ('',',"chosen.bin"'):
                src='const a=new '+ctor+'(["ABC",new Uint8Array([0,13,10,255])]'+extra+',{type:"Text/PLAIN"});const f=new FormData();f.append("key",a'+name+');'
                sep,raw=page.evaluate('async()=>{'+src+'const r=new Response(f);return [r.headers.get("Content-Type").split("boundary=")[1],Array.from(new Uint8Array(await r.arrayBuffer()))]}')
                for send in ['fetch("/put",{method:"POST",body:f});','const x=new XMLHttpRequest();x.open("POST","/put");x.send(f);']:
                    assert q.load(src+send)==0
                    method,size,at,length=struct.unpack_from('<IIII',q.t.mem,FIRST+384)
                    assert method==0x10401 and size==length
                    data=bytes(q.t.mem[at:at+size])
                    assert data==bytes(raw).replace(sep.encode(),data[2:18]).rstrip(b'\r\n')+b'\r\n',(data,bytes(raw))
        print('PASS eight binary multipart comparisons with automatic and custom names, Fetch and XHR')
        browser.close()
    for action in ('send()','open("GET","/test",false)','open("GET","//other.test/")','open("PUT","/here")','open("GET","http://other.test/")'):
        assert q.load('const a=new XMLHttpRequest();a.'+action+';')==-1,action
    print('PASS five request refusals')
    src='const f=new Blob(["abc"]);async function read(){const a=await f.text();'+out+'a;}read();'
    assert q.load(src)==0 and q.value()=='abc'
    prefix='const b=new Blob(["A"]);const a=new FileReader();'
    assert q.load(prefix+'a.onloadend=(e)=>{'+out+'e.target.readyState;};a.readAsText(b);')==0
    assert q.step(10000)==1 and q.value()=='2'
    assert q.load(prefix+'a.onabort=()=>{'+out+'"cancelled";};a.readAsText(b);a.abort();')==0
    assert q.step(10000)==1 and q.value()=='cancelled' and q.step(11000)==0
    print('PASS awaited Blob text, FileReader loadend and cancelled read')
    for count in (60,61):
        src='const b=new Blob(['+','.join(['"a"']*count)+']);let a=b.size;'+out+'a;'
        assert q.load(src)==(0 if count==60 else -1)
        if count==60:assert q.value()=='60'
    for count in (16,17):
        assert q.load(''.join(f'const x{j}=new XMLHttpRequest();' for j in range(count)))==(0 if count==16 else -1)
    for size in (127,128):
        assert q.load('const b=new Blob(["x"],{type:"'+('a'*size)+'"});')==(0 if size==127 else -1)
    print('PASS 60 parts, 16 objects, 127 MIME bytes and one beyond each limit')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
