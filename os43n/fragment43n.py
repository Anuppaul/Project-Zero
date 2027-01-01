"""Interleave live and deleted pages. Exercise physical mapping through the UI."""
from lab43n import *
from repair43i import flip

class Scatter(Audit):
    def __init__(self,o):
        super().__init__(o)
        self.maps={}
        self.continuations=[None]*36
    def publish(self,row,name=None,value=None,runs=(),prefix=0,size=None):
        # Independent test oracle, never connected to the guest controller.
        occupied={p for extents in self.maps.values() for start,n in extents for p in range(start,start+n)}
        pages=[p for start,n in runs for p in range(start,start+n)]
        assert not occupied.intersection(pages) and len(pages)==len(set(pages))
        assert all(0<=p<self.cap for p in pages)
        for index,item in enumerate(self.continuations):
            if item and item[0]==row+1:self.continuations[index]=None
        if not runs:
            del self.maps[row];del self.records[row]
        else:
            for start,n in runs[1:]:
                self.version=b'PZFSM001'
                self.continuations[self.continuations.index(None)]=(row+1,start,n)
            self.maps[row]=runs
            buf=value.ljust(4096*len(pages),b'\0')
            assert len(buf)==4096*len(pages)
            for i,p in enumerate(pages):self.model.store(528+8*p,buf[4096*i:4096*(i+1)])
            self.records[row]=(name,runs[0][0],len(pages),len(value) if size is None else size,prefix,hashlib.sha256(buf).digest())
        old=self.nv
        self.commit()
        for i,entry in enumerate(self.continuations):
            if entry:struct.pack_into('<III',self.meta,80+i*12,*entry)
        for index,parts in self.maps.items():
            if len(parts)>1:struct.pack_into('<I',self.meta,512+index*128+124,parts[0][1])
        self.nv=hashlib.sha256(old+hashlib.sha256(self.meta).digest()).digest()
        self.receipt=self.receipt.rsplit(' ',1)[0]+' '+sha(self.meta)
        self.record()

def scatter(m):
    o=Model(m);o.execute('format')
    a=Scatter(o)
    def runs(*indices):return [(p,1) for p in indices]
    def check(x):
        a.disks(x)
        print('EXTENT',a.gen,[(i,v) for i,v in a.maps.items() if len(v)>1],flush=True)
    data=bytes(16383)+b'\xa5'
    with live(m) as x:
        mount(x)
        for row,name in enumerate('abcdefghijklmno'):
            press(x,'n',name,'ret',mode=12)
            a.publish(row,name.encode(),b'',runs(row));a.disks(x)
        press(x,*(['up']*14))
        for row in range(1,15,2):
            press(x,*(['down']*((row+1)//2)),'delete','ret',mode=12)
            a.publish(row);a.disks(x)
        press(x,'s',*'16384','ret',mode=12)
        a.publish(0,b'a',bytes(16384),runs(1,3,5,7));check(x)
        assert press(x,'ret','f7')[3]==b'00'*64
        press(x,'backspace','backspace','a','5','ret',mode=12)
        a.publish(0,b'a',data,runs(0,9,11,13));check(x)
        press(x,'b','z','ret',mode=12)
        x.wait(lambda:not x.u(k.BG) and ui(x)[1][0]==26,'background scatter copy')
        settle(x)
        a.publish(1,b'z',data,runs(1,3,5,7));check(x)
        press(x,'s',*'8192','ret',mode=15,note=b'No free')
        press(x,'esc')
        check(x)
    o.check()
    with live(m) as x:
        mount(x);a.disks(x)
        for keys in [('ret','f7'),('esc','down','ret','f7')]:
            assert press(x,*keys)[3]==b'00'*63+b'A5'
            assert sizes(x)==(16384,16320)
        print('SCATTERCOLD',*sizes(x),'A5',a.nv.hex())
    o.check()
    pos=(FIRST+DATA)*512+13*4096+4095
    flip(m.disk,pos)
    with live(m) as x:
        mount(x)
        assert press(x,'ret','f7',note=b'Replica read')[3].endswith(b'A5')
        press(x,'esc','k',mode=12,note=b'Verified')
        writes=[lab.counters(x.g,dev)[0] for dev in ('release','replica')]
        assert writes==[16384,0]
        print('HEALED',pos,*writes)
        check(x)
        press(x,'delete','ret',mode=12)
        a.publish(0);check(x)
        press(x,'s','3','ret',mode=12)
        a.publish(1,b'z',bytes(3),runs(0));check(x)
        assert not any(a.meta[80:512])
        assert press(x,'ret')[3]==b'000000'
        print('RECLAIM',a.gen,struct.unpack_from('<I',a.meta,52)[0],a.nv.hex())
    o.check()
    print('PASS fragmented COW, high fragment edit, background copy, full refusal, reboot, repair and release')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:scatter(m)
