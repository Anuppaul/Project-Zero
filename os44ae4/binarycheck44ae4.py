"""Direct signed interpreter comparisons on an offline Chromium reference."""
from jobcheck44ae4 import Queue,FIRST,struct
from playwright.sync_api import sync_playwright
import shutil

def run():
    q=Queue()
    out='document.getElementById("out").textContent='
    def evaluate(src,expected):
        assert q.load(src+out+'answer;')==0,src
        assert q.value()==str(expected),(src,expected,q.value())
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        pg=b.new_context(offline=True).new_page()
        print('External Chromium',b.version,'offline')
        count=0
        for size in (1,2,7,253,8193,65537):
            prefix=f'const a=new ArrayBuffer({size});const v=new Uint8Array(a);const alias=new Uint8Array(v.buffer);'
            for expr in ('v[0]','v.byteLength','v.length','alias.buffer.byteLength','a.slice(-3).byteLength','a.slice(1,0).byteLength','a.slice(0,4).byteLength'):
                src=prefix+'let answer='+expr+';'
                evaluate(src,pg.evaluate('()=>{'+src+'return answer;}'))
                count+=1
            for val in (-257,-1,0,1,13,60,255,256,1025):
                src=prefix+f'v[{size-1}]={val};let answer=alias[{size-1}];'
                evaluate(src,pg.evaluate('()=>{'+src+'return answer;}'))
                count+=1
        print('PASS Chromium length, index, slice, shared buffer and byte conversion comparisons',count)
        b.close()
    data='const a=new Uint8Array([0,60,38,255]);'
    evaluate(data+'const copy=a.slice(1,3);a[1]=0;let answer=copy[0];',60)
    evaluate('const a=new Uint8Array(12);let answer=a[11];',0)
    for send in ('fetch("/store",{method:"POST",body:a});','const r=new XMLHttpRequest();r.open("POST","/store");r.send(a);'):
        assert q.load(data+send+'a[1]=0;')==0
        size,ptr,n=struct.unpack_from('<III',q.t.mem,FIRST+388)
        assert n==size==4 and bytes(q.t.mem[ptr:ptr+n])==bytes([0,60,38,255])
    print('PASS zero initialization, independent slice and frozen XHR and Fetch binary sends')
    f=data+'const f=new Blob([a]);a[3]=0;'
    assert q.load(f+'f.arrayBuffer().then(buf=>{const v=new Uint8Array(buf);'+out+'v[3];});')==0 and q.value()=='255'
    assert q.load(f+'async function work(){const buf=await f.arrayBuffer();const v=new Uint8Array(buf);'+out+'v[3];}work();')==0 and q.value()=='255'
    assert q.load(f+'const r=new FileReader();r.onload=(e)=>{const v=new Uint8Array(e.target.result);'+out+'v[3];};r.readAsArrayBuffer(f);')==0
    assert q.value()=='?' and q.step(10000)==1 and q.value()=='255'
    print('PASS Blob arrayBuffer promise, await and asynchronous FileReader binary result')
    for src in ['const b=new ArrayBuffer(-1);','const b=new ArrayBuffer(400000);',data+'a[4]=0;',data+'let x=a[-1];','const r=new XMLHttpRequest();r.responseType="unknown";']:
        assert q.load(src)==-1,src
    print('PASS five invalid lengths, indices and response type refusals')
    for accessor in ['document.getElementById("ticket")','document.querySelector("#ticket")']:
        page='<input id="ticket" type="file"><script>const list='+accessor+'.files;'+out+'list.length;</script>'
        # Use a complete page so the queried input precedes the script.
        from jobcheck44ae4 import END,HTML,HTTP,FOCUS,PATH
        raw=('<body><p id="out">?</p>'+page+'</body>').encode()
        t=q.t
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/desk\0')
        t.put(END,struct.pack('<I',len(raw)))
        t.put(HTML,struct.pack('<Q',t.base+HTTP))
        t.arena[0x200000+HTTP:0x200000+HTTP+len(raw)+64]=raw+bytes(64)
        assert t.run('unit')==0 and q.value()=='0',accessor
    print('PASS empty FileList via ID and selector before consent')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
