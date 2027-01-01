"""Independent six-disk oracle, PCIe events, replacement checks and a hard VM cut."""
from growth43u import *
from power43 import arm,reached,cut
from volatile43 import Observed,v
from components43u import build
P=16
class Tiers(Audit):
    def __init__(self,o):
        super().__init__(o)
        self.extra=[]
    def grow(self,x):
        o=self.model
        start=len(self.extra)
        for idx in (start,start+1):
            add(o.m,x,idx,P)
            self.extra.append(bytearray(header(o.b[8:40],idx,P)+bytes(4096*P)))
        press(x,'e',mode=12,note=b'Paired disks added')
        self.version=b'PZFSP001' if not start else b'PZFSU001'
        self.maximum+=P
        self.cap=self.maximum
        self.commit();self.record();self.check(x,'grow')
    def record(self,raw=None,start=None):
        if raw is not None:
            for at in range(0,len(raw),4096):
                page=start+at//4096
                block=raw[at:at+4096]
                if page<self.model.max:self.model.store(DATA+page*8,block)
                else:
                    tier,offset=divmod(page-self.model.max,P)
                    assert 2*tier+1<len(self.extra)
                    for disk in self.extra[tier*2:tier*2+2]:
                        disk[(1+offset)*4096:(2+offset)*4096]=block
        super().record()
    def check(self,x,tag):
        self.disks(x)
        assert x.u(k.PAGES)==self.maximum and x.u(k.DISKS)==len(self.extra)//2
        assert [p.read_bytes() for p in drives(self.model.m)[:len(self.extra)]]==self.extra
        print('TIERS',tag,self.gen,self.maximum,*map(sha,self.extra),self.nv.hex(),flush=True)

def remove(x,index,ident):
    x.start()
    x.g.qmp('device_del',id=ident)
    x.wait(lambda:not any(a[3]==ident for a in topology(x)) and x.u(k.LOST)==index+3,'native expansion eject',25)
    assert x.u(k.MOUNT)==1 and not x.u(k.REPAIR)
    print('DETACHED',index+3,len(topology(x)),x.u(k.PAGES),flush=True)

def plug(m,x,index,ident,occupied=False,foreign=False,pages=P):
    path=drives(m)[index]
    path.rename(path.with_suffix('.'+ident))
    with path.open('xb') as f:
        f.truncate((pages+1)*4096)
        if occupied:f.seek(-1,2);f.write(b'X')
    x.g.qmp('blockdev-add',driver='raw',file=dict(driver='file',filename=str(path)),**{'node-name':ident+'blk'})
    x.g.qmp('device_add',driver='nvme',id=ident,bus=f'x{index}',addr='00',drive=ident+'blk',
            serial='foreign' if foreign else serial(m,index),max_ioqpairs=64)

def wait_job(x,attempt,success):
    x.start()
    x.wait(lambda:x.u(k.ATTEMPTS)==attempt and not x.u(k.AUTOJOB),'native rebuild',60)
    v=[x.u(key) for key in (k.ATTEMPTS,k.AUTOOK,k.REJECTED,k.LOST,k.REPAIRED,k.XCOPY,k.RESULT)]
    print('REJOIN',*v,flush=True)
    assert (v[3]==v[6]==0)==success
    if success:assert v[5]==P and v[4]==v[1]
    else:assert v[5]==0 and v[3] and v[6]
    assert not x.u(k.REPAIR) and x.u(k.MOUNT)==1
    settle(x)

def test(m):
    o=Model(m);o.execute('format')
    a=Tiers(o)
    _,labels,_=build(m.sectors,m.eui,m.pair)
    with expansion(m) as x:
        mount(x);a.grow(x);a.grow(x)
        assert [r[:3] for r in topology(x)]==[(i+16,i+2,0) for i in range(4)]
        press(x,'n','a','ret',mode=12)
        a.put(0,b'a',0,bytes(4096))
        size=(o.max+P-1)*4096
        press(x,'s',*str(size),'ret',mode=12,note=b'File resized')
        a.put(0,b'a',size,bytes(size));a.check(x,'first')
        for row,name,word in [(1,'b','bravo'),(2,'c','cello')]:
            press(x,'n',name,'ret',mode=12)
            a.put(row,name.encode(),0,bytes(4096))
            press(x,'ret',*word,'ret',mode=12,note=b'File saved')
            page=a.put(row,name.encode(),5,word.encode().ljust(4096,b'\0'))
            assert page==o.max+P+row-1
        a.check(x,'second')
        press(x,'k',mode=12,note=b'Verified / copies')
        remove(x,2,'added2')
        assert press(x,'ret')[3]==b'cello'
        press(x,'esc','n','z','ret')
        assert x.u(k.RESULT)!=0 and x.u(k.LOST)==5
        a.check(x,'fenced')
        for attempt,(ident,opts) in enumerate([('wrong',dict(foreign=True)),('small',dict(pages=P-1)),('dirty',dict(occupied=True))],1):
            plug(m,x,2,ident,**opts)
            original=drives(m)[2].read_bytes()
            wait_job(x,attempt,False)
            assert original==drives(m)[2].read_bytes() and x.u(k.LOST)==5
            remove(x,2,ident)
        plug(m,x,2,'clean')
        wait_job(x,4,True)
        a.check(x,'replaced')
    o.check()
    # Remove the other member. Observe a real flush of the first nonzero
    # payload page, then kill QEMU, leaving the second page uncopied.
    with patch.object(v,'Guest',Observed),expansion(m,range(4)) as x:
        mount(x);a.check(x,'cold')
        remove(x,3,'added3')
        x.stop()
        where=labels['j_x_copied']
        pc=x.p-labels['report']+where
        arm(x.g,pc)
        plug(m,x,3,'interrupted')
        x.start()
        regs=reached(x.g,pc)
        assert regs['CR3']==x.p+0x123000 and x.u(k.LOST)==6
        assert x.u(k.XCOPY)==x.u(k.REPAIR)==x.u(k.AUTOJOB)==1
        cut(x.g)
    partial=bytearray(a.extra[3])
    partial[:8]=b'PZXWORK1'
    partial[48:80]=a.nv
    partial[8192:]=bytes(len(partial)-8192)
    assert drives(m)[3].read_bytes()==partial and user_nv(m)==a.nv
    print('TIER_CUT',where,sha(partial),a.nv.hex(),flush=True)
    with expansion(m,range(4)) as x:
        press(x,'f9','v',mode=12)
        wait_job(x,1,True)
        a.check(x,'resumed')
        assert press(x,'down','down','ret')[3]==b'cello'
        press(x,'esc','n','d','ret',mode=12,note=b'File created')
        a.put(3,b'd',0,bytes(4096));a.check(x,'writable')
    o.check()
    with expansion(m,range(4)) as x:
        mount(x);a.check(x,'final')
        assert press(x,'down','ret')[3]==b'bravo'
        press(x,'esc','k',mode=12,note=b'Verified / copies')
        assert x.u(k.ATTEMPTS)==x.u(k.LOST)==0
    o.check()
    print('PASS six media, two boundaries, degraded read, write fence, replacement, native restart and cold verification')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
