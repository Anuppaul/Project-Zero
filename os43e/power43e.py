"""Real QEMU cuts at each unacknowledged ESP write, EIO and bad readback."""
from lab43e import fixture,platform,lab,Path,tempfile,events,time,patch
from volatile43 import Cache,cached,cut

class ReadFault(bytearray):
    # Distort one read from the first flushed extent. The durable copy is intact.
    def __getitem__(self,k):
        result=super().__getitem__(k)
        if (self.cache.barriers==1 and isinstance(k,slice) and k.start<=self.file<k.stop
                and not self.injected):
            result[self.file-k.start]^=1
            self.injected=True
        return result

def test(m):
    intended=m.damage('blank')
    prefix=['SOURCE','ADMITTED']
    count=0
    for i,(name,lba,n) in enumerate(m.spans):
        # First i spans survive, the in-flight span is lost.
        m.damage('blank')
        count+=n*512
        prefix.append(name.upper())
        with m.attach(),cached(m.path,m.raw,True,stop_at=count) as (g,p,b):
            assert p.hit.wait(80),lab.serial(m.path)[-240:]
            seq=[s[6:].decode() for s in lab.serial(m.path).splitlines() if s.startswith(b'PZ43E:')]
            assert seq==prefix and not g.log.read_bytes(),seq
            assert p.stats()==(count,i,n*512) and not b.writes,p.stats()
            cut(g)
            print('CUT',name,p.stats(),flush=True)
        m.audit(intended)
        expected=bytearray(intended)
        expected[lba*512:(lba+n)*512]=m.original[lba*512:(lba+n)*512]
        intended=bytes(expected)
        if i==0 or i==len(m.spans)-1:
            m.boot(True,m.total-count+n*512,events(*(s[0] for s in m.spans[i:])))
            print('PASS retry from',name,flush=True)
    assert intended==m.original
    m.boot(False,0,[])
    print('PASS cold boot following VBR retry',flush=True)
    for case in ('flush','readback'):
        initial=m.damage('blank')
        make=Cache.__init__
        def inject(self,file):
            make(self,file)
            if file==m.disk and case=='readback':
                self.ram=ReadFault(self.ram)
                self.ram.cache=self
                self.ram.file=m.file
                self.ram.injected=False
        with (patch.object(Cache,'__init__',inject),m.attach(),
              cached(m.path,m.raw,True,fail_flush=case=='flush') as (g,p,b)):
            deadline=time.monotonic()+75
            while b'PZREL:FAIL' not in lab.serial(m.path):
                assert time.monotonic()<deadline and not g.log.read_bytes(),lab.serial(m.path)[-240:]
                time.sleep(.02)
            log=lab.serial(m.path)
            assert b'PZ43E:FILE' in log and b'PZ43E:DIRECTORIES' not in log
            assert b'PZ43E:VERIFIED' not in log and not g.log.read_bytes() and not b.writes
            if case=='flush':
                assert p.failed and p.stats()==(m.length,0,m.length)
            else:
                assert p.ram.injected and p.stats()==(m.length,1,0)
                initial=initial[:m.file]+m.original[m.file:m.file+m.length]+initial[m.file+m.length:]
            cut(g)
            print('FAULT',case,p.stats(),flush=True)
        m.audit(initial)
        idx=int(case=='readback')
        m.boot(True,m.total-idx*m.length,events(*(s[0] for s in m.spans[idx:])))
        print('PASS stopped and retried',case,flush=True)

if __name__=='__main__':
    with platform('tcg'),tempfile.TemporaryDirectory() as td,lab.profile(),fixture(Path(td)) as m:test(m)
