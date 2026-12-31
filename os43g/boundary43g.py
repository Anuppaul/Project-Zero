"""Cut after durable storage, then test ordinary boot before publication."""
from lab43g import lab,platform,Path,tempfile,fixture,hardware,patch,receipts,time,NAMES,TOTAL
from power43g import image
from boot43g import maintenance
from volatile43 import Cache,cached,cut

def interrupt(m,phase,n,goal,events):
    class Hold(bytearray):
        def __getitem__(self,k):
            if goal and isinstance(k,slice) and self.cache.barriers==goal:
                # First device read after a durable write. Hold the reply
                # so the guest cannot complete readback or advance NV.
                self.cache.hit.set()
                assert self.cache.resume.wait(15)
                raise ConnectionResetError
            return super().__getitem__(k)
    init=Cache.__init__
    def observe(cache,file):
        init(cache,file)
        if file==m.disk:
            cache.ram=Hold(cache.ram)
            cache.ram.cache=cache
    with (patch.object(Cache,'__init__',observe),hardware(m.eui),m.attach(),
          cached(m.path,m.raw,True,stop_at=0 if goal else 1) as (g,p,b)):
        deadline=time.monotonic()+100
        while not p.hit.wait(.04):
            assert time.monotonic()<deadline and b'PZREL:FAIL' not in lab.serial(m.path),receipts(m)
        assert not g.log.read_bytes() and not b.writes and receipts(m)==events,receipts(m)
        assert p.stats()=={'ready':(512,1,0),'bound':(TOTAL-1024,9,0),'spent':(512,0,512)}[phase],p.stats()
        cut(g)
        print('WINDOW',phase,p.stats(),receipts(m),flush=True)
    m.audit_state(phase,image(m,n))

def ordinary(m,phase):
    with hardware(m.eui),lab.vm(m.path,1,m.raw,secure=True,mirror=False) as g:
        deadline=time.monotonic()+95
        while b'PZREL:FAIL' not in lab.serial(m.path):
            assert time.monotonic()<deadline and not g.log.read_bytes(),lab.serial(m.path)[-200:]
            time.sleep(.04)
        assert not g.log.read_bytes() and not receipts(m) and not lab.counters(g,'release')[0]
        assert not {'spare','rescue'}.intersection(x.get('device') for x in g.qmp('query-blockstats'))
        print('DENY unpublished',phase,'[] 0',flush=True)
    m.audit_state(phase,image(m,10))

def test(m):
    interrupt(m,'ready',1,1,['TRUSTED','BLANK','STAGE'])
    interrupt(m,'bound',10,9,['TRUSTED','BLANK','BOUND',*NAMES])
    ordinary(m,'bound')
    interrupt(m,'spent',10,0,['TRUSTED','RESUME','COMPARED','SPENT','PUBLISH'])
    ordinary(m,'spent')
    frame=m.run(512,['TRUSTED','SEALED','PUBLISH','VERIFIED'])
    assert m.run(0,[],False,True)==frame
    print('PASS ordinary boot rejected both unpublished states and entered only after the final claim')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),maintenance(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:test(m)
