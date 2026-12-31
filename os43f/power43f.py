"""One damaged disk survives five abrupt guest exits without a fixture reset."""
from lab43f import code,lab,platform,fixture,tempfile,Path,erase,ALL,boot,receipts,patch,time
from volatile43 import Cache,cached,cut

def prefix(m,i):
    return erase(bytearray(m.original),ALL[i:])

def cuts(m):
    m.disk.write_bytes(prefix(m,0))
    for i,(name,_,n,_) in enumerate(code.PLAN):
        first=max(i-1,0)
        count=sum(z[2]*512 for z in code.PLAN[first:i+1])
        with m.attach(),cached(m.path,m.raw,True,stop_at=count) as (g,p,b):
            deadline=time.monotonic()+75
            while not p.hit.wait(.05):
                assert time.monotonic()<deadline and b'PZREL:FAIL' not in lab.serial(m.path),lab.serial(m.path)[-200:]
            assert not b.writes and not g.log.read_bytes()
            seq=receipts(m)
            assert seq==['CHECKED',*[s.upper() for s in ALL[first:i+1]]],seq
            assert p.stats()==(count,i-first,n*512),p.stats()
            cut(g)
            print('CUT',name,p.stats(),seq,flush=True)
        m.audit(prefix(m,i))
    boot(m,('pmbr',))
    m.boot(False,0,[],False,False)
    print('PASS five consecutive cuts, last sector retry, independent boot',flush=True)

class Fault(bytearray):
    def __getitem__(self,key):
        result=super().__getitem__(key)
        if (isinstance(key,slice) and self.cache.barriers==1 and not self.hit
                and key.start<=self.address<key.stop):
            result[self.address-key.start]^=0x20
            self.hit=True
        return result

def faults(m):
    for name,address in [('flush',None),('readback',131039*512+16),
                         ('drift',512+44),('claim',100000*512+16)]:
        m.disk.write_bytes(prefix(m,0))
        make=Cache.__init__
        def inject(self,file):
            make(self,file)
            if file==m.disk and address is not None:
                self.ram=Fault(self.ram)
                self.ram.cache=self
                self.ram.address=address
                self.ram.hit=False
        with (patch.object(Cache,'__init__',inject),m.attach(),
              cached(m.path,m.raw,True,fail_flush=address is None) as (g,p,b)):
            deadline=time.monotonic()+75
            while b'PZREL:FAIL' not in lab.serial(m.path):
                assert not g.log.read_bytes() and time.monotonic()<deadline,lab.serial(m.path)[-250:]
                time.sleep(.04)
            assert receipts(m)==['CHECKED','REAR_TABLE'] and not b.writes and not g.log.read_bytes()
            if address is None:assert p.failed and p.stats()==(16384,0,16384)
            else:assert p.ram.hit and p.stats()==(16384,1,0)
            cut(g)
            print('FAULT',name,p.stats(),flush=True)
        m.audit(prefix(m,int(address is not None)))
    boot(m,ALL[1:])
    print('PASS flush, readback, other header drift and claim drift stopped before publication',flush=True)

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:
        cuts(m)
        faults(m)
