"""Observe actual NBD writes and durable flushes before VM shutdown."""
from lab43g import lab,platform,fixture,Path,tempfile,hardware,receipts,time,FULL,TOTAL,code,patch
from volatile43 import Cache,cached,cut

class Watch(bytearray):
    def __setitem__(self,k,v):
        if isinstance(k,slice):self.ops.append((k.start//512,len(v)))
        super().__setitem__(k,v)

def test(m):
    make=Cache.__init__
    def watch(self,file):
        make(self,file)
        if file==m.disk:
            self.ram=Watch(self.ram)
            self.ram.ops=[]
    with (hardware(m.eui),m.attach(),patch.object(Cache,'__init__',watch),
          cached(m.path,m.raw,True) as (g,p,b)):
        deadline=time.monotonic()+115
        while not g.log.read_bytes().startswith(b'PZLIVE02'):
            assert time.monotonic()<deadline and b'PZREL:FAIL' not in lab.serial(m.path),(receipts(m),p.stats())
            time.sleep(.04)
        print('BACKEND',p.stats(),'writes',p.ram.ops,'ordered',receipts(m),flush=True)
        assert p.ram==m.original and receipts(m)==FULL and not b.writes
        cut(g)
    assert p.stats()==(TOTAL,len(code.PLAN)+2,0)
    m.audit_state('spent',m.original)
    m.run(0,[],False,True)
    print('PASS replacement bootable after abrupt exit at resident entry')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:test(m)
