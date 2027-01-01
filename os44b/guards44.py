"""Failure, revocation and cancellation on disposable Q35 media only."""
import argparse
from pathlib import Path
from verify44b import mount,opened,state,river
from lab44b import (v,rig,machine,install,launch,lab,catalog,close,frame,page_state,keypress)
from access44 import k, SLOT,TICKET,DELIVERED,CHOICE,BUSY,VALID,CACHE
from repair43i import flip


def clean(x,pa,reason):
    x.wait(lambda:not x.u(SLOT) and not x.u(BUSY) and not x.u(k.STATUS)
           and page_state(x,pa)[5]==reason and not state(x,pa)[6], 'release or denial')
    x.wait(lambda: x.g.memory(pa[4]+0x420,0xbe0)==bytes(0xbe0),'client cleanup')
    assert not x.u(VALID)
    v.verify_rows(x,pa,1)


def guards(out):
    raw,_=river()
    files={'river.html':raw,'private.txt':b'Unselected text document','bad.html':b'<h1>broken'}
    with machine(files) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            mount(x)
            x.key('o')
            assert rig.ui(x)[2]==b'Launch Zero Browser first' and x.u(SLOT)==0
            x.key('u')
            pa=launch(x,pkg,True)
            mount(x)
            x.key('down')
            x.key('o')
            assert rig.ui(x)[2]==b'Select a dense HTML file'
            assert x.u(SLOT)==x.u(DELIVERED)==0
            print('PASS no recipient and wrong extension refused, no data delivered')
            x.key('down')
            x.key('o')
            clean(x,pa,2)
            assert x.u(CHOICE)==2 and x.u(DELIVERED)==len(files['bad.html'])
            print('PASS exact chosen record, malformed document released its grant')
            mount(x)
            opened(x,pa)
            assert x.u(CHOICE)==0 and x.u(TICKET)==2
            received=x.u(DELIVERED)
            x.key('f9')
            x.key('x')
            assert rig.ui(x)[2]==b'Browser permission revoked'
            clean(x,pa,4)
            x.key('tab')
            x.key('ret')
            assert not rig.ui(x)[0]
            frame(x,'revoked',out/'revoked.png' if out else None)
            keypress(x,pa,'o')
            assert page_state(x,pa)[5]==3 and x.u(DELIVERED)==received
            print('PASS Files revoked active permission and wiped browser input, no further delivery')
            mount(x)
            opened(x,pa)
            start=x.u(DELIVERED)
            x.key('end',True)
            x.key('x',True)
            clean(x,pa,0)
            consumed=x.u(DELIVERED)-start
            assert 0<consumed<len(raw)-2048,consumed
            print('PASS interrupted End scan before EOF, additional bytes',consumed)
            mount(x)
            opened(x,pa)
            close(x)
            assert not x.u(SLOT) and not x.u(VALID)
            pa=launch(x,pkg,True)
            assert x.u(SLOT)==0 and x.g.memory(pa[4]+2048,2048)==bytes(2048)
            keypress(x,pa,'o')
            assert page_state(x,pa)[5]==3
            close(x)
            print('PASS close and slot reuse did not retain access')
            catalog(x,oracle)
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium


def media_faults():
    # A byte outside the first 2 KiB remains covered by the file digest.
    src=b'<h1>First</h1>'+b'<p>Water</p>'*3100+b'<p>Last</p>'
    with machine({'test.html':src}) as (m,pkg,medium,o):
        a,b=m.disk,m.path/'replica.img'
        da,db=(k.FIRST+k.DATA)*512,(8+k.DATA)*512
        flip(a,da+34000)
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            pa=launch(x,pkg)
            mount(x)
            opened(x,pa)
            assert x.u(k.OUT+24)==1 and x.g.memory(pa[4]+2048,2048)==src[:2048]
            assert x.g.memory(x.p+CACHE,32768)==src[:32768]
            close(x)
            catalog(x,oracle)
            m.raw=x.g.disk.read_bytes()
            print('PASS primary damage outside the staged window, full-file digest selected valid mirror')
        flip(b,db+33000)
        with v.reboot(m) as x:
            pa=launch(x,pkg,True)
            mount(x)
            x.key('o')
            clean(x,pa,5)
            assert not x.u(DELIVERED)
            frame(x,'corrupt_rejected')
            close(x)
            catalog(x,oracle)
            print('PASS both copies damaged outside the first window, no bytes released')
        flip(a,da+34000)
        flip(b,db+33000)
        o.check()
        assert lab.m.nv(m.state)==oracle.digest()


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    ap=argparse.ArgumentParser()
    ap.add_argument('--faults',action='store_true')
    ap.add_argument('--capture',type=Path)
    args=ap.parse_args()
    if args.faults:
        media_faults()
    else:
        if args.capture:
            args.capture.mkdir()
        guards(args.capture)
