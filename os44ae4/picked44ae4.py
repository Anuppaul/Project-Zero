"""Exercise both multipart paths with guest mouse/keyboard input and a private TLS peer."""
from pair44ae4 import *
from core44c import files
from extent44ae4 import NET_COUNT,EXTRA
import re,hashlib,random
BINARY=random.Random(448).randbytes(98307)
ROUTE=b"/submit/"+b"project-zero/"*6+b"ticket"
PAGE_W=PAGE[:PAGE.index(b'<section>')]+b'''<section><h1>Send documents</h1><p>Attach your ticket to a travel request</p></section>
<form method="POST" action="/put" enctype="multipart/form-data">
<article><input name="trip" placeholder="Trip code"><input name="ticket" type="file" id="ticket"></article>
<input type="hidden" name="region" value="East">
<button>Submit ticket</button></form>
<article><button id="note" type="button">Send note</button><p id="reply">Not sent</p></article>
<p id="size">Pending</p><script>
const input=document.getElementById("ticket");
 const files=input.files;
 const initial=files.length;
 document.getElementById("ticket").addEventListener("change",()=>{
 const f=files.item(0);
 document.getElementById("reply").textContent=files[0].name;
 const reader=new FileReader();
 reader.onload=(e)=>{const bytes=new Uint8Array(e.target.result);document.getElementById("size").textContent=bytes.byteLength;};
 reader.readAsArrayBuffer(f);
});
</script></body>'''.replace(b'/put',ROUTE)
def check(raw,path,pairs):
    head,body=raw.split(b'\r\n\r\n',1)
    assert head.startswith(b'POST '+path+b' HTTP/1.1\r\n')
    token=re.search(rb'Content-Type: multipart/form-data; boundary=([0-9A-F]{16})\r\n',head)[1]
    expected=b''
    for name,value in pairs:
        expected+=b'--'+token+b'\r\nContent-Disposition: form-data; name="'+name+b'"'
        if name==b'ticket':expected+=b'; filename="pass.bin"\r\nContent-Type: application/octet-stream'
        expected+=b'\r\n\r\n'+value+b'\r\n'
    expected+=b'--'+token+b'--\r\n'
    assert body==expected and b'Content-Length: %d'%len(body) in head.split(b'\r\n'),(len(body),len(expected),body[:210],body[-120:])
    print('PASS exact multipart',path,len(body),[n for n,_ in pairs])
    return token
def run(out,local=False,reject=False):
    assert not (local and reject)
    out.mkdir()
    print('Disposable signed build for a private direct TLS origin')
    hold=threading.Event()
    def receive(peer):
        assert hold.wait(100)
        status=b'503 Busy' if reject else b'200 OK'
        peer.sendall(b'HTTP/1.1 '+status+b'\r\nContent-Type: text/plain\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK')
    with twin({b'/desk':(b'text/html',PAGE_W),ROUTE:receive,b'/note':(b'text/plain',b'Note saved')}) as (_,requests):
        signed=sign44ae4.verify(sign44ae4.issue())
        with patch.object(sign44ae4,'release',lambda:signed),machine({'pass.bin':BINARY}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                print('Desk',type_in(b,'atlas.test/desk'))
                def url():return b.fields(0x540,'56s')[0].split(b'\0')[0]
                def text():return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                def click(label):
                    rows=text()
                    print('Page',[rows[k+40:k+75].split(bytes(1))[0] for k in range(0,len(rows),128)])
                    i=next(k for k in range(0,len(rows),128) if rows[k+40:].startswith(label))
                    left,top=struct.unpack_from('<II',rows,i+4)
                    b.click(left+9,top+74,False)
                if not local and not reject:b.capture('before')
                click(b'Trip code')
                x.wait(lambda:b'|' in text(),'cursor',10)
                for key in ['a','1','esc']:b.key(key)
                click(b'Choose file')
                x.wait(lambda:rig.ui(x)[0]==2,'picker',15)
                x.key('v');x.key('a')
                x.wait(lambda:not rig.ui(x)[0],'picked',10)
                print('Confirm',url())
                msg=b'Y send/S send+JS/R JS only pass.bin to atlas.test'+ROUTE
                chunks=[msg[i:i+34] for i in range(0,len(msg),34)]
                for i,part in enumerate(chunks):
                    expected=(b'N next > ' if i<len(chunks)-1 else b'P back > ')+part
                    x.wait(lambda:url()==expected,'review '+str(i),10)
                    print('Review',i,url())
                    if not i:
                        x.key('s',True)
                        assert url()==expected and len(requests)==1
                        if not local and not reject:b.capture('consent')
                    if i==1:
                        x.key('p',True)
                        x.wait(lambda:url()==b'N next > '+chunks[0],'previous page',10)
                        x.key('n',True)
                        x.wait(lambda:url()==expected,'revisit',10)
                    assert not x.u(files.DELIVERED) and len(requests)==1
                    if i<len(chunks)-1:x.key('n',True)
                print('PASS reviewed full destination and rejected early approval',msg)
                x.key('r' if local else 's',True)
                if local:
                    x.wait(lambda:url()==b'Files shared with page','local completion',45)
                else:
                    observed=[]
                    try:
                        for _ in range(700):
                            s=url()
                            assert not s.startswith(b'Upload stopped')
                            match=re.search(rb'Uploading files (\d+)%',s)
                            if match:
                                pct=int(match[1])
                                if not observed or observed[-1]!=pct:
                                    assert not observed or observed[-1]<pct<=100
                                    observed.append(pct)
                                    print('Progress',pct,x.u(files.DELIVERED))
                                    if not reject and 5<=pct<95 and not (out/'sharing.png').exists():b.capture('sharing')
                            if len(requests)==2 and observed and observed[-1]==100:break
                            time.sleep(.12)
                        else:raise TimeoutError((url(),len(requests)))
                        assert len(observed)>=3 and (reject or (out/'sharing.png').exists())
                        print('PASS monotone progress to 100 before reply',observed)
                        boundary=check(requests[1][2],ROUTE,[(b'trip',b'a1'),(b'ticket',BINARY),(b'region',b'East')])
                        print('PASS file payload',len(BINARY),hashlib.sha256(BINARY).hexdigest())
                    finally:hold.set()
                    x.wait(lambda:url()==(b'Upload stopped' if reject else b'Upload complete'),'upload',30)
                assert not x.u(files.SLOT) and x.u(files.DELIVERED)==len(BINARY) and x.u(files.READS)==4

                from selection44ae4 import APPROVED
                from layout44ae4 import STRINGS,CONTEXT
                def word(n):return x.u(HEAP_PHYS+n-METADATA if n<CONTEXT else EXTRA+n-CONTEXT)
                ref=word(APPROVED)
                print('Selection',ref,word(ref) if ref else 0)
                if reject:
                    from selection44ae4 import PICK
                    assert not ref and not word(PICK) and not x.u(NET_COUNT)
                    assert b'pass.bin' not in text() and b'98307' not in text()
                    b.capture('rejected')
                    print('PASS HTTP 503 after complete multipart transfer, no FileList published, lane released')
                else:
                    assert ref and word(ref)==1
                    obj=word(ref+4)
                    at=STRINGS+word(obj)
                    assert word(at)==len(BINARY)
                    assert b"".join(x.g.memory(x.p+EXTRA+at-CONTEXT+4+i,min(16384,len(BINARY)-i)) for i in range(0,len(BINARY),16384))==BINARY
                    x.wait(lambda:b'pass.bin' in text() and b'98307' in text(),'script file metadata and size',15)
                    assert len(requests)==(1 if local else 2) and not x.u(NET_COUNT)
                    if local:
                        # DOM publication can precede display completion. Wait for
                        # the same idle condition the independent frame oracle checks.
                        from check41 import STATE as DISPLAY_STATE
                        x.wait(lambda:not x.u(DISPLAY_STATE+40) and x.quad(104)>0,
                               'local selection display ready',15)
                    b.capture('readlist' if local else 'selection')
                    print('PASS live FileList and change handler', 'read without POST' if local else 'after POST')
                    print('PASS approved FileList, item and index, exact file bytes and FileReader ArrayBuffer length')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS picker guest, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
