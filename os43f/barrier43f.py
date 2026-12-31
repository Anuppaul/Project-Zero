"""Observe firmware-only repairs on volatile storage before the resident can run."""
from lab43f import lab,platform,fixture,prior,tempfile,Path,erase,receipts,time,patch
from volatile43 import Cache,cached,cut
import sys

class Watch(bytearray):
    def __setitem__(self,key,value):
        if isinstance(key,slice):
            assert b'PZREL:BEGIN' not in lab.serial(self.path)
            self.writes.append((key.start//512,len(value)))
        super().__setitem__(key,value)

def test(m,old):
    name='prior' if old else 'current'
    for sector,fail in [(1,False),(131071,False)]+([] if old else [(1,True)]):
        part='front_header' if sector==1 else 'rear_header'
        initial=erase(bytearray(m.original),[part])
        m.disk.write_bytes(initial)
        make=Cache.__init__
        def watch(self,file):
            make(self,file)
            if file==m.disk:
                self.ram=Watch(self.ram)
                self.ram.path=m.path
                self.ram.writes=[]
        with (patch.object(Cache,'__init__',watch),m.attach(),
              cached(m.path,m.raw,True,fail_flush=fail) as (g,p,b)):
            deadline=time.monotonic()+75
            while not g.log.read_bytes().startswith(b'PZLIVE02') and b'PZREL:FAIL' not in lab.serial(m.path):
                assert time.monotonic()<deadline,lab.serial(m.path)[-240:]
                time.sleep(.02)
            live=g.log.read_bytes().startswith(b'PZLIVE02')
            print('BARRIER',name,sector,fail,p.stats(),p.ram.writes,'live',live,'events',receipts(m),flush=True)
            assert not b.writes and p.ram==m.original and len(p.ram.writes)==2
            assert live!=fail
            if old:assert p.stats()==(16896,0,16896) and not receipts(m)
            elif fail:assert p.failed and p.stats()==(16896,0,16896) and receipts(m)==['CHECKED']
            else:assert p.stats()==(16896,1,0) and receipts(m)==['CHECKED','VERIFIED']
            cut(g)
        m.audit(initial if old or fail else m.original)
        print('PASS',name,sector,'lost' if old or fail else 'durable',flush=True)

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--prior'])
    old=len(sys.argv)>1
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td:
        with (prior.fixture if old else fixture)(Path(td)) as m:test(m,old)
