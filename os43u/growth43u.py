"""Grow by hot-adding paired NVMe drives. Check every byte of all four disks."""
from expand43u import *
from repair43i import flip

def header(token,idx,pages):
    return (b'PZXPAIR1'+token+struct.pack('<II',8*(pages+1),idx+3)).ljust(4096,b'\0')

class Expanded(Audit):
    def __init__(self,o,pages):
        super().__init__(o)
        self.physical=o.max
        self.maximum=self.cap=o.max+pages
        self.version=b'PZFSP001'
        self.extra=[bytearray(header(o.b[8:40],idx,pages)+bytes(4096*pages)) for idx in range(2)]
    def record(self,raw=None,start=None):
        if raw is not None:
            at=start*4096
            border=self.physical*4096
            if at<border:self.model.store(DATA+8*start,raw[:border-at])
            if at+len(raw)>border:
                base=max(at-border,0)+4096
                remaining=raw[max(0,border-at):]
                for image in self.extra:image[base:base+len(remaining)]=remaining
        super().record()
    def check(self,x,tag):
        self.disks(x)
        assert x.u(k.PAGES)==self.maximum and x.u(k.DISKS)==1
        paths=disks(self.model.m)
        assert [p.read_bytes() for p in paths]==self.extra
        print('PHYSICAL',tag,self.gen,self.maximum,*map(sha,self.extra),self.nv.hex(),flush=True)

def test(m):
    o=Model(m);o.execute('format')
    a=Expanded(o,64)
    with expansion(m) as x:
        mount(x)
        assert not topology(x) and x.u(k.PAGES)==2233
        add(m,x,0,64)
        press(x,'e')
        assert x.u(k.RESULT)==0xffffffea and x.u(k.DISKS)==0 and x.u(k.PAGES)==o.max
        assert o.a==m.disk.read_bytes() and o.b==(m.path/'replica.img').read_bytes()
        assert not any(disks(m)[0].read_bytes())
        print('UNPAIRED',x.u(k.RESULT),x.u(k.PAGES),o.nv.hex())
        add(m,x,1,64)
        print('PORTS',topology(x))
        press(x,'e',mode=12,note=b'Paired disks added')
        print('PORTS',topology(x))
        a.commit();a.record();a.check(x,'grown')
        press(x,'n','a','ret',mode=12)
        a.put(0,b'a',0,bytes(4096));a.check(x,'opened')
        # Force a real split at the end of the initial volume.
        size=2250*4096
        press(x,'s',*str(size),'ret',mode=12,note=b'File resized')
        a.put(0,b'a',size,bytes(size));a.check(x,'crossed')
        press(x,'n','b','ret',mode=12)
        a.put(1,b'b',0,bytes(4096));a.check(x,'gap')
        press(x,'ret',*'vault','ret',mode=12,note=b'File saved')
        page=a.put(1,b'b',5,b'vault'.ljust(4096,b'\0'))
        assert page==2251
        a.check(x,'written')
        print('EXTRA_LBA',page,(page-o.max+1)*8,x.g.proc.pid)
        screen(x,'expanded')
        press(x,'k',mode=12,note=b'Verified / copies')
    o.check()
    # A committed expanded volume cannot silently mount as a smaller one.
    with expansion(m,(0,)) as x:
        press(x,'f9','v',note=b'Mounted / expansion read-only')
        assert x.u(k.LOST)==4 and press(x,'down','ret')[3]==b'vault'
        press(x,'esc','n','z','ret',note=b'Expansion offline / read-only')
        assert x.u(k.RESULT)==0xffffffe2
        assert x.u(k.MOUNT)==1 and [p.read_bytes() for p in disks(m)]==a.extra
        print('MISSING',x.u(k.MOUNT),x.u(k.LOST),x.u(k.RESULT),o.nv.hex())
    o.check()
    offset=(page-o.max+1)*4096
    flip(disks(m)[0],offset)
    with expansion(m,(0,1)) as x:
        print('PORTS',topology(x))
        assert mount(x)[3]==a.maximum
        assert press(x,'down','ret',note=b'Replica read')[3]==b'vault'
        press(x,'esc','k',note=b'Verified')
        a.check(x,'healed')
        assert press(x,'ret',note=b'Verified / Enter')[3]==b'vault'
        assert press(x,'esc','up','ret','f7')[3]==b'00'*64
        assert sizes(x)==(size,size-64)
    o.check()
    print('PASS paired physical growth, boundary crossing, cold missing-member read-only access, fallback and repair')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
