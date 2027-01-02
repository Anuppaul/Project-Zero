"""External QMP input and independent checks of the running signed browser."""
import sys,hashlib
import layout44ae3
from native44g import *
from session44ae3 import *
from web44h import ERROR,WIRE_BYTES,BODY_BYTES,PARTIAL_VIEW,STAGE,USED,RECEIVED,HTTP,BUDGET,RESULTS,END,PAGE,MODE,LINKS

def run(out):
    out.mkdir()
    with machine({}) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            b=Session(x,launch(x,pkg),out)
            area=previous.PHYSICAL+SCAN
            def read(k):return x.u(area+k)
            def memory(off,n):return x.g.memory(x.p+area+off,n)
            def commands():return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
            def enter(term):
                b.key('l')
                for ch in term:b.key({' ':'spc','/':'slash','.':'dot',':':'semicolon'}.get(ch,ch))
                assert b.fields(0x230,'40s')[0].split(b'\0')[0]==term.encode()
            def check(name,url,visible,evidence,mode,click=None):
                before=b.fields(0x218,'I')[0]
                start=time.monotonic()
                if click is None:b.key('ret',False)
                else:
                    cmd=commands()
                    off=next(i for i in range(0,len(cmd),128) if cmd[i+40:i+40+len(click)]==click and struct.unpack_from('<I',cmd,i+116)[0]>=16)
                    left,top=struct.unpack_from('<II',cmd,off+4)
                    print('Click result',left,top)
                    b.click(left+9,top+72,False)
                for i in range(220):
                    time.sleep(1)
                    if b.fields(0x218,'I')[0]>before:break
                    if i%20==0:print('Progress',name,'phase',read(ERROR),'TLS state',read(STAGE),'HTTP bytes',read(USED),'TCP',x.u(net39.NET+4))
                else:raise TimeoutError(name)
                elapsed=time.monotonic()-start
                print('Completed',name,read(ERROR),read(MODE),read(RECEIVED),read(END),read(RESULTS))
                print('Authenticated bytes',read(WIRE_BYTES),'decoded payload',read(BODY_BYTES),'clipped',read(PARTIAL_VIEW))
                assert read(WIRE_BYTES)>=read(RECEIVED)>read(BODY_BYTES) and not read(PARTIAL_VIEW)
                b.capture(name)
                assert b.web()[3]==10 and b.web()[15]>0,b.web()
                assert read(ERROR)==0 and read(MODE)==mode and 0<read(RECEIVED)<=BUDGET
                addr=b.fields(0x540,'64s')[0].split(b'\0')[0]
                assert addr.startswith(url) if mode==2 else addr==url
                assert visible in commands(),visible
                n=read(RECEIVED)
                raw=b''.join(memory(HTTP+k,min(32768,n-k)) for k in range(0,n,32768))
                assert raw.startswith(b'HTTP/1.1 200 ') and evidence in raw and evidence in memory(-0x1c0000,read(END))
                assert memory(0x3200,512)==bytes(512)
                print('PASS',name,'address, decrypted content, layout, display list and cleared session keys',n,'bytes',round(elapsed,2),'s, post-framing SHA256',hashlib.sha256(raw).hexdigest())
            enter('info.cern.ch')
            assert b.key('ret')[3]==7
            print('PASS no grant')
            x.key('f1');x.key('f2');print('GRANT',rig.ui(x));x.key('esc')
            enter('info.cern.ch')
            check('cern',b'https://info.cern.ch/',b'first website',b'<h1>http://info.cern.ch',0)
            assert b'Learn about CERN' in commands()
            doc=memory(-0x1c0000,read(END))
            assert doc.endswith(memory(HTTP,read(RECEIVED)).split(b'\r\n\r\n',1)[1])
            print('PASS CERN entire original entity including all four anchors in layout',doc.count(b'<a '))
            check('project',b'https://info.cern.ch/hypertext/WWW/TheProject.html',b'World Wide Web',b'<H1>World Wide Web</H1>',0,b'Browse the first website')
            assert b.web()[10:12]==(1,0),b.web()
            raw=commands()
            def geometry(label):
                i=next(i for i in range(0,len(raw),128) if raw[i+40:].startswith(label))
                return struct.unpack_from('<III',raw,i+4)
            left,y,w=geometry(b'The WorldWideWeb')
            link,z,_=geometry(b'hypermedia')
            assert y==z and left+w<=link and b.web()[7]<48 and len(raw)==58*128
            print('PASS inline CERN link, 58 commands, rows',b.web()[7], 'text and link x',left,link,'y',y)
            assert b.key('end')[6]>0 and b'Getting code' in commands()
            b.capture('project_end')
            bottom=b.web()[6]
            assert b.key('left')[10:12]==(0,1) and b'Learn about CERN' in commands()
            assert b.key('right')[6]==bottom and b'Getting code' in commands()
            print('PASS live same-host upgrade, original legacy HTML, back and forward with restored scroll',bottom)
            enter('httpbin.org/html')
            check('novel',b'https://httpbin.org/html',b'Herman Melville',b'Availing himself',0)
            assert b.key('end')[6]>0 and b'competency.' in commands()
            print('PASS public article with UTF-8 punctuation, first and final text')
            enter('saturn')
            check('search',b'https://search.brave.com/search?q=saturn',b'science.nasa.gov',b'Saturn',1)
            assert 2<=read(RESULTS)<=8 and memory(LINKS,32).startswith(b'https://search.brave.com/go/v1/')
            check('confirm',b'https://search.brave.com/go/v1/',b'Check this link',b'https://en.wikipedia.org/wiki/Saturn',2,b'Saturn - Wikipedia')
            assert b.key('f')[3]==10
            x.key('f1');x.key('f2');x.key('esc')
            assert b.key('r')[3]==7
            print('PASS local reflow and denied reload after revocation')
            close(x);catalog(x,oracle)
            m.raw=x.g.disk.read_bytes()
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS network session left PZFS, catalog, media and TPM intact')
if __name__=='__main__':run(Path(sys.argv[1]))
