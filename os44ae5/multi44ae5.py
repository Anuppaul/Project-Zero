"""Two picker grants and a held TLS response, driven through real guest controls."""
from pair44ae5 import *
from core44c import files
from extent44ae5 import NET_COUNT
import random,re,hashlib
ITEMS={b'a.bin':random.Random(441).randbytes(65539),b'b.bin':random.Random(442).randbytes(12345)}
BODY=PAGE[:PAGE.index(b'<section>')]+b'''<section><h1>Transfer desk</h1><p>Two files selected in Zero OS</p></section>
<article><p>a.bin</p><p id="clock">b.bin</p></article>
<article><button id="check">Check service</button><p id="state">Ready</p></article>
<script>
let title="Ready";
document.getElementById("check").addEventListener("click",()=>{
 title="Page active";
 document.getElementById("state").textContent=title;
 fetch("/health").then(r=>r.text()).then(t=>{document.getElementById("state").textContent=t;});
});
</script></body>'''
def run(out,group=False):
    page=BODY
    if group:
        page=page.replace(b'<article><p>a.bin</p><p id="clock">b.bin</p></article>',
            b'<form method="post" action="/up" enctype="multipart/form-data"><article><input name=docs type=file multiple><button>Send files</button></article></form>')
    out.mkdir()
    hold=threading.Event()
    def route(peer):
        if requests[-1][2].startswith(b'POST '):
            if not hold.wait(120):raise TimeoutError('reply held')
            mime,data=b'text/plain',b'Accepted'
        else:mime,data=b'text/html',page
        peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: %s\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%(mime,len(data))+data)
    print('Disposable signed build for a private direct TLS origin')
    with twin({b'/in':route,b'/up':route,b'/health':(b'text/plain',b'Service online')}) as (_,requests):
        signed=sign44ae5.verify(sign44ae5.issue())
        with patch.object(sign44ae5,'release',lambda:signed),machine({k.decode():v for k,v in ITEMS.items()}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                print('Home',type_in(b,'atlas.test/in'))
                def text():return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                def url():return b.fields(0x540,'56s')[0].split(b'\0')[0]
                for i in range(2):
                    if not i and group:
                        records=text()
                        k=next(k for k in range(0,len(records),128) if records[k+40:].startswith(b'Send files'))
                        left,top=struct.unpack_from('<II',records,k+4)
                        b.click(left+9,top+74,False)
                    else:b.key('o')
                    print('Grant after O', [x.u(files.RECORD+n) for n in (0,8,16,104,208,216)])
                    x.wait(lambda:rig.ui(x)[0]==2,'Files')
                    x.key('v')
                    print('Grant after V', [x.u(files.RECORD+n) for n in (0,8,16,104,208,216)])
                    if i:x.key('down')
                    print('Select',rig.ui(x)[:3])
                    x.key('a')
                    x.wait(lambda: not rig.ui(x)[0] and url().startswith(b'Y send '),'picker',15)
                    print('Prompt',url(),x.u(files.RECORD+208))
                    assert x.u(files.RECORD+208)==i+1
                    assert url()==b'Y send '+b', '.join(list(ITEMS)[:i+1])+(b' to atlas.test/up' if group else b' to atlas.test/in')
                assert not x.u(files.DELIVERED)
                b.capture('both' if group else 'selected')
                b.key('y')
                def until(fn):
                    for i in range(350):
                        if fn():return
                        if i%36==0:print('State',url(),x.u(files.DELIVERED),x.u(NET_COUNT),[r.split()[1] for _,_,r in requests])
                        assert not url().startswith(b'Upload stopped')
                        time.sleep(.25)
                    raise TimeoutError(url())
                try:
                    until(lambda:x.u(files.DELIVERED)>=2048)
                    data=text()
                    i=next(k for k in range(0,len(data),128) if data[k+40:].startswith(b'Check service'))
                    left,top=struct.unpack_from('<II',data,i+4)
                    b.click(left+9,top+74,False)
                    until(lambda:b'Page active' in text())
                    delivered=x.u(files.DELIVERED)
                    assert 0<delivered<sum(map(len,ITEMS.values()))
                    print('PASS page handled click and string reassignment during file delivery',delivered)
                    until(lambda:b'Service online' in text() and len(requests)==3)
                    assert url().startswith(b'Uploading files') and x.u(NET_COUNT)>0
                    print('PASS independent Fetch completed before the upload reply')
                    b.capture('waiting' if group else 'working')
                    head,payload=next(r for _,_,r in requests if r.startswith(b'POST /up HTTP/1.1' if group else b'POST /in HTTP/1.1')).split(b'\r\n\r\n',1)
                    token=re.search(rb'multipart/form-data; boundary=([0-9A-F]{16})\r\n',head)[1]
                    expected=b''.join(b'--'+token+b'\r\nContent-Disposition: form-data; name="'+(b'docs' if group else b'file')+b'"; filename="'+name+b'"\r\nContent-Type: application/octet-stream\r\n\r\n'+content+b'\r\n' for name,content in ITEMS.items())+b'--'+token+b'--\r\n'
                    assert expected==payload and b'Content-Length: %d'%len(expected) in head.split(b'\r\n')
                    print('PASS two multipart files in picker order',len(payload),hashlib.sha256(b''.join(ITEMS.values())).hexdigest())
                finally:hold.set()
                until(lambda:url()==b'Upload complete')
                assert not x.u(files.SLOT) and not x.u(NET_COUNT) and x.u(files.READS)==4 and x.u(files.DELIVERED)==77884
                assert b'Service online' in text()
                b.capture('received' if group else 'sent')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS multi-file guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]),'--form' in sys.argv)
