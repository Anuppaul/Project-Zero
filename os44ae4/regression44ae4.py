"""Read-only guest checks, keyboard and USB input through QMP."""
from session44ae4 import Session,rig,machine,install,launch,catalog,lab,close,files,v,river
from layout44d import *
from verify44c import verify_disk
import argparse,base64,io
from PIL import Image


def samples():
    # External codec test vectors. Every pixel differs from its neighbour.
    parts=[]
    for kind,channels in [('PNG','RGBA'),('BMP','RGB')]:
        im=Image.new(channels,(73,49))
        im.putdata([((x*3)%256,(y*7)%256,(x+y)%256,(x*17+y*2)%256)[:len(channels)]
                    for y in range(49) for x in range(73)])
        out=io.BytesIO()
        im.save(out,format=kind)
        parts.append('<img src="data:image/'+kind.lower()+';base64,'+base64.b64encode(out.getvalue()).decode()+'">')
    return ('<style>body{background:#142536;padding:10px}div{display:grid;grid-template-columns:1fr 2fr;gap:12px}'
            'img{height:160px}h1{color:white;margin-bottom:10px}</style><body><h1>Pixels</h1><div>'+
            ''.join(parts)+'</div></body>').encode()


def mapping(b):
    x=b.x
    x.stop()
    try:
        def check(pa,n,offset,perm):
            for i,e in enumerate(struct.unpack('<%dQ'%n,x.g.memory(pa,n*8))):
                assert e&~0x60==((1<<63)|(x.p+offset+i*4096)|perm)
        check(b.pa[3]+0x180,464,PHYSICAL,7)
        check(x.p+TABLE,432,PHYSICAL+0x1d0000,7)
        assert x.g.memory(x.p+TABLE+432*8,8)==bytes(8)
        assert x.g.memory(b.pa[3]+0x178,8)==bytes(8)
        worker=x.p+0x375000+0x3000+(SNAP-VA)//512
        check(worker,(SIZE-LIST)//4096,FROZEN,5)
        assert x.g.memory(worker-8,8)==bytes(8)
        print('PASS private browser 896 RW/NX leaves and guarded 176 RO/NX display leaves')
    finally:x.start()


def suite(mode,out):
    inputs={'disk':{'river.html':river()[0]},'book':{},'images':{'pixels.html':samples()},
            'bad':{'broken.html':b'<style>p{color:red}</style><p>Do not present</p><img src="data:image/png;base64,AAAA">'}}
    out.mkdir()
    with machine(inputs[mode]) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            b=Session(x,launch(x,pkg),out)
            first=b.capture('start')
            mapping(b)
            if mode=='book':
                assert b.web()[15]==21
                assert b.click(94,321)[2]==2
                b.capture('bengali')
                assert b.key('left')[2]==1
                assert b.key('right')[2]==2
                assert b.key('left')[2]==1
                assert b.key('n')[5]>0 and b.key('ret')[2] in (2,3)
                b.key('h')
                b.key('t')
                assert b.web()[:3]==(1,2,3)
                assert b.key('1')[2]==1
                b.key('m')
                b.capture('menu')
                b.key('esc')
                b.key('end')
                assert b.web()[6]>0
                b.capture('end')
                b.key('home')
                print('PASS mouse link, keyboard focus, Back and Forward, tabs, menu and scroll')
            elif mode=='disk':
                verify_disk(b,*river())
            else:
                b.key('o')
                x.wait(lambda:rig.ui(x)[0]==2,'picker')
                x.key('v')
                x.key('o')
                x.wait(lambda:b.disk()[5] or b.web()[3],'file result',120)
                if mode=='images':
                    assert b.web()[8]==1 and b.web()[15]==4
                    b.capture('pixels')
                    assert b.key('f')[8]==1
                    b.capture('narrow')
                    x.key('f9');x.key('x')
                    x.wait(lambda:not x.u(files.SLOT) and b.web()[3]==4,'revoke')
                    x.key('tab');x.key('ret')
                    b.capture('revoked')
                    print('PASS PNG and BMP, compact reflow, revoke')
                else:
                    assert not x.u(files.SLOT) and b.web()[3]==2 and not b.web()[8]
                    b.capture('refused')
                    print('PASS malformed image rejected and grant dropped')
                assert not any(x.g.memory(x.p+PHYSICAL+PIX,CAP))
                assert not any(x.g.memory(x.p+FROZEN+65536,CAP))
                assert not any(b.fields(0x700,'2304s')[0])
                print('PASS retired image, snapshot and input cleared')
            close(x)
            catalog(x,oracle)
            assert not any(x.g.memory(x.p+PHYSICAL,4096))
            m.raw=x.g.disk.read_bytes()
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        if mode=='book':
            (m.path/'nv.img').write_bytes(v.dist.media([]))
            with v.reboot(m) as x:
                catalog(x,oracle)
                b=Session(x,launch(x,pkg,True))
                assert b.capture('cold',False)==first and not x.u(files.SLOT)
                close(x);catalog(x,oracle)
            o.check()
            assert lab.m.nv(m.state)==oracle.digest()
            print('PASS cold boot without distribution, identical initial screen')
        print('PASS',mode,'PZFS, catalog and TPM checks')


if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['book','images','bad','disk'])
    p.add_argument('--capture',type=Path,required=True)
    args=p.parse_args()
    suite(args.mode,args.capture)
