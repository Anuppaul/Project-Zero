"""External QEMU verification. No guest memory writes or host-side file serving."""
import argparse
import struct
from pathlib import Path
from PIL import Image
from lab44b import (v,rig,machine,install,launch,lab,catalog,close,frame,page_state,keypress,sha)
from fixture44 import river
from access44 import SLOT, CACHE, DELIVERED, READS, REFUSED, QUANTUM, WINDOW, CHOICE, VALID


def state(x,pa):
    return struct.unpack('<9I',x.g.memory(pa[4]+0x490,36))


def mount(x):
    x.key('f9')
    x.key('v')
    rig.settle(x)
    assert rig.ui(x)[0]==12 and rig.ui(x)[2]==b'Mounted / TPM verified',rig.ui(x)[:3]


def opened(x,pa):
    x.key('o')
    x.wait(lambda: state(x,pa)[5] and not rig.ui(x)[0], 'first file paint')
    assert x.u(SLOT)==2 and x.u(VALID)==1
    assert state(x,pa)[6]==1


def move(x,pa,key):
    before=state(x,pa)[5]
    keypress(x,pa,key)
    x.wait(lambda:state(x,pa)[5]>before,'completed viewport '+key)


def reference(x,raw,rows,pa,top,name,output=None):
    from oracle36 import text_image
    first,want,eof,parsed,visible,epoch,active,packets,_=state(x,pa)
    assert active and want==visible==top and first<=top<parsed<=len(rows)
    assert parsed-first<=48 and parsed>=min(len(rows),top+5)
    assert eof==int(parsed==len(rows))
    data=x.g.memory(pa[7],4096)
    expected=bytearray(4096)
    for n,(s,style) in enumerate(rows[first:parsed]):
        txt=s.encode()
        struct.pack_into('<4B76s',expected,n*80,len(txt),style,0,0,txt)
    assert data==expected,(first,parsed,[(o,a,b) for o,(a,b) in enumerate(zip(data,expected)) if a!=b][:8])
    off,size=struct.unpack('<Q8xQ',x.g.memory(pa[4]+0x428,24))
    assert size==len(raw) and 0<off<=size
    start=((off-1)//QUANTUM)*QUANTUM
    assert x.g.memory(pa[4]+2048,off-start)==raw[start:off]
    start=((off-1)//WINDOW)*WINDOW
    window=raw[start:start+WINDOW]
    assert x.g.memory(x.p+CACHE,len(window))==window
    full,view=frame(x,name,(output/(name+'.png')) if output else None)
    with Image.open(x.g.base/'screen.ppm') as im:
        scale=im.width//640
        def pixels(y,want):
            region=(118*scale,y*scale,518*scale,(y+want.height)*scale)
            area=im.crop(region)
            assert area.tobytes()==want.resize(area.size,Image.Resampling.NEAREST).tobytes(),(name,y)
        def caption(y,text,heading=False):
            n=len(text.encode())
            picture=text_image(text,n,n,400,56,0x132539).copy()
            if heading:
                picture.paste((249,219,122),(0,53,400,56))
            pixels(y,picture)
        caption(66,'file:///river.html')
        for i,(text,style) in enumerate(rows[top:top+5]):
            caption(132+56*i,text,style)
        caption(412,f'Line {top+1}  Read only')
        meter=Image.new('RGB',(400,8),(32,48,70))
        meter.paste((165,229,107),(0,0,4*(100*off//size),8))
        pixels(123,meter)
    print('MATCH',name,'retained',first,parsed,'visible',top,'source',off,size,
          'packets',packets,'verified_windows',x.u(READS),'control_pixels',400*(56*7+8))
    return full


def positive(out):
    raw,rows=river()
    print('SOURCE river.html',len(raw),len(rows),sha(raw))
    with machine({'river.html':raw}) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        assert raw[:128] not in pkg and b'river.html' not in pkg
        with rig.live(m) as x:
            install(x,oracle,pkg)
            pa=launch(x,pkg)
            home=v.navigate(x,pa,None)
            keypress(x,pa,'backspace')
            assert page_state(x,pa)[:3]==(1,0,4)
            assert x.u(REFUSED)>0 and x.u(DELIVERED)==0
            keypress(x,pa,'o')
            assert page_state(x,pa)[5]==3 and not x.u(SLOT)
            print('PASS book regression and ungranted status denied, zero bytes delivered')
            mount(x)
            frame(x,'files',out/'files.png' if out else None)
            opened(x,pa)
            assert x.u(CHOICE)==0 and x.u(DELIVERED)==QUANTUM
            first=reference(x,raw,rows,pa,0,'browser',out)
            for key,top,name in [('pgdn',5,'page2'),('up',4,'previous'),('down',5,'following'),
                                 ('pgup',0,'page1'),('end',len(rows)-5,'end')]:
                move(x,pa,key)
                reference(x,raw,rows,pa,top,name,out if name in ('page2','end') else None)
            assert len(raw)==98432 and len(rows)==3938
            assert x.u(READS)==4 and x.u(DELIVERED)==len(raw)
            assert state(x,pa)[7]==49
            move(x,pa,'home')
            assert reference(x,raw,rows,pa,0,'rewind')==first
            keypress(x,pa,'backspace')
            assert page_state(x,pa)[:3]==(1,0,4)
            assert x.g.memory(pa[4]+0x420,0xbe0)==bytes(0xbe0)
            assert not x.u(SLOT) and not x.u(VALID)
            v.verify_rows(x,pa,1)
            close(x)
            catalog(x,oracle)
            m.raw=x.g.disk.read_bytes()
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        (m.path/'nv.img').write_bytes(v.dist.media([]))
        with v.reboot(m) as x:
            catalog(x,oracle)
            pa=launch(x,pkg,True)
            assert frame(x,'cold_book')==home
            assert x.u(SLOT)==0 and not x.u(DELIVERED)
            mount(x)
            opened(x,pa)
            assert reference(x,raw,rows,pa,0,'reopened')==first
            close(x)
            assert not x.u(SLOT)
            catalog(x,oracle)
        o.check()
        assert lab.m.nv(m.state)==oracle.digest()
        print('PASS signed cold start required a new Files grant, identical browser scanout, both disks and both TPM digests verified')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    ap=argparse.ArgumentParser()
    ap.add_argument('--capture',type=Path)
    args=ap.parse_args()
    if args.capture:
        args.capture.mkdir()
    positive(args.capture)
