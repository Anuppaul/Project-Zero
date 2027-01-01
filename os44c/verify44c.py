"""Live QMP tests for Zero Browser v3. All guest actions use ordinary keyboard and HID events."""
from session44c import (Session,rig,machine,install,launch,catalog,lab,close,frame,
                        audit,v,river,files,LIVE,STATE,D,Path,struct)
from core44c import (records, base, SURFACE, PHYS, SURFACE_BYTES, TAG, BIG, SMALL)
from PIL import Image
import argparse


def mapped(b):
    x,pa=b.x,b.pa
    x.stop()
    try:
        start=x.p+records.PT+(SURFACE-base.VA-0x200000)//512
        n=SURFACE_BYTES//4096
        leaves=struct.unpack('<%dQ'%n,x.g.memory(start,n*8))
        for i,e in enumerate(leaves):
            assert e&~0x60 == ((1<<63) | (x.p+PHYS+i*4096) | 7)
        assert x.g.memory(start-8,8)==x.g.memory(start+n*8,8)==bytes(8)
        # Browser's first user PD has a single 2 MiB PT, no extra SDK/surface mapping.
        assert x.g.memory(pa[2]+8,24)==bytes(24)
        assert x.u(LIVE+512+240)==TAG and not x.u(STATE+40)
        print('PASS separate compositor surface',n,'RW/NX leaves, guards and browser isolation')
    finally:x.start()


def keyboard(b):
    x=b.x
    first=b.capture('start')
    assert b.web()[:8]==(0,1,1,0,0,0,0,17)
    mapped(b)
    assert b.key('t')[:3]==(1,2,3)
    assert b.key('n')[5]==3
    assert b.key('ret')[2]==1
    assert b.key('n')[5]==10
    assert b.key('ret')[2]==2
    assert b.key('1')[:3]==(0,2,1)
    assert b.web()[12:14]==(1,2)
    b.capture('browser')
    assert b.key('2')[10:12]==(2,0)
    b.capture('bengali')
    assert b.key('left')[2:6]==(1,0,0,10)
    assert b.key('right')[2:6]==(2,0,0,0)
    assert b.key('backspace')[2]==1
    assert b.key('end')[6]==6
    assert b.key('home')[6]==0
    assert b.key('pgdn')[6]==6
    assert b.key('pgup')[6]==0
    assert b.key('r')[6]==0
    assert b.key('t')[:3]==(2,3,3)
    assert b.key('t')[3]==8
    assert b.key('w')[:3]==(1,2,1)
    assert b.key('w')[:3]==(0,1,1)
    assert b.capture('restored',False)==first
    print('PASS independent tab state, close, bounded new tab, history, scrolling, reload')
    assert b.key('l')[4]==2
    for k in ['b','a','n','g','l','x','backspace','a']:b.key(k)
    assert b.fields(0x540,'7s')[0]==b'bangla|'
    b.capture('address')
    assert b.key('ret')[2]==2
    b.key('l');b.key('z')
    assert b.key('ret')[2:4]==(2,7)
    assert b.key('g')[2]==3
    b.key('end')
    assert b.key('n')[5]==15
    assert b.key('ret')[2:4]==(3,1)
    assert not x.u(files.SLOT) and not x.u(files.DELIVERED)
    assert b.key('m')[4]==1
    b.capture('menu')
    assert b.key('esc')[4]==0
    assert b.key('h')[2]==1
    print('PASS editable address, correction, unknown address, external link denial and menu')
    return first


def verify_disk(b,raw,rows):
    x=b.x
    assert not x.u(files.SLOT)
    b.key('o')
    x.wait(lambda:rig.ui(x)[0]==2,'Files')
    x.key('v')
    assert rig.ui(x)[2]==b'Mounted / TPM verified'
    x.key('o')
    x.wait(lambda:b.disk()[5] and not rig.ui(x)[0],'file')
    def check(top):
        start,want,eof,count,pos,epoch,active,packets,_=b.disk()
        assert top==want==pos and active and count-start<=48 and start<=top<=count-11
        assert b.web()[6:9]==(top,count,1)
        assert b.fields(0x540,'18s')[0]==b'file:///river.html'
        expected=bytearray(4096)
        for i,(txt,style) in enumerate(rows[start:count]):
            t=txt.encode()
            struct.pack_into('<4B76s',expected,i*80,len(t),style,0,0,t)
        assert x.g.memory(b.pa[7],4096)==expected
        assert x.g.memory(x.p+records.SIDE+2048+144,880)==expected[(top-start)*80:(top-start+11)*80]
        print('MATCH',top,count,start,packets,x.u(files.READS),x.u(files.DELIVERED))
    check(0)
    assert x.u(files.DELIVERED)==2048
    initial=b.capture('file')
    b.key('pgdn');check(11)
    b.key('end');check(len(rows)-11)
    assert b.disk()[7]==49 and x.u(files.READS)==4 and x.u(files.DELIVERED)==len(raw)
    b.capture('end')
    b.key('home');check(0)
    assert b.capture('rewind',False)==initial
    b.key('ret');assert b.web()[3]==6
    b.key('backspace')
    assert not x.u(files.SLOT) and not b.disk()[6]
    assert b.fields(0x700,'2304s')[0]==bytes(2304)
    print('PASS 3938 rows, all eleven visible records, 49 packets, rewind, file release')
    x.key('f9');x.key('v');x.key('o')
    x.wait(lambda:b.disk()[5] and not rig.ui(x)[0],'new grant')
    b.key('end',False)
    b.key('x',False)
    x.wait(lambda: not x.u(files.SLOT) and not b.disk()[6] and not x.u(files.BUSY),'cancel')
    x.key('f9');x.key('v');x.key('o')
    x.wait(lambda:b.disk()[5] and not rig.ui(x)[0],'regrant')
    received=x.u(files.DELIVERED)
    x.key('f9');x.key('x')
    x.wait(lambda:not x.u(files.SLOT) and not b.disk()[6] and b.web()[3]==4,'revoke')
    assert not x.u(files.VALID) and b.fields(0x700,'2304s')[0]==bytes(2304)
    x.key('tab');x.key('ret')
    assert not rig.ui(x)[0] and x.u(files.DELIVERED)==received
    b.capture('revoked',False)
    print('PASS Files revoke, input cleared and no authority carried into book')


def run(out,mode):
    raw,rows=river()
    with machine({'river.html':raw} if mode=='disk' else {}) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            pa=launch(x,pkg)
            b=Session(x,pa,out)
            if mode=='book':first=keyboard(b)
            if mode=='disk':verify_disk(b,raw,rows)
            if mode=='mouse':
                from pointer44c import mouse
                mouse(b)
            else:close(x)
            catalog(x,oracle)
            m.raw=x.g.disk.read_bytes()
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        if mode=='book':
            (m.path/'nv.img').write_bytes(v.dist.media([]))
            with v.reboot(m) as x:
                catalog(x,oracle)
                pa=launch(x,pkg,True)
                assert Session(x,pa).capture('cold',False)==first
                assert not x.u(files.SLOT)
                close(x);catalog(x,oracle)
            o.check()
            assert lab.m.nv(m.state)==oracle.digest()
            print('PASS cold boot, distribution cleared, identical start view')
        print('PASS',mode,'PZFS, catalog, TPM and package persistence')


if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['book','disk','mouse'])
    p.add_argument('--capture',type=Path)
    args=p.parse_args()
    if args.capture:args.capture.mkdir()
    run(args.capture,args.mode)
