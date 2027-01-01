"""Observe full-disk reads and inject errors at the displaced backup GPT."""
from lab43h import (platform,Path,lab,fixture,tempfile,time,maintenance,hardware,patch,
                    expect,blocks,receipts,FULL,TOTAL)
from power43h import Cache,cached,cut,Trace,writes

def observe(m,fault):
    rear=(m.sectors-33)*512
    class Storage(Trace):
        def __setitem__(self,k,value):
            if not self.ops:self.first=self.seen.count(1)
            if k.start==rear and fault=='flush':self.cache.fail_flush=True
            super().__setitem__(k,value)
        def __getitem__(self,k):
            data=super().__getitem__(k)
            if isinstance(k,slice):
                assert k.start%512==k.stop%512==0
                self.seen[k.start//512:k.stop//512]=b'\1'*(len(data)//512)
                if (fault=='readback' and not self.hit and self.cache.barriers==1 and
                    k.start<=rear+16384<k.stop):
                    data[rear+16384-k.start]^=1
                    self.hit=True
            return data
    make=Cache.__init__
    def init(cache,file):
        make(cache,file)
        if file==m.disk:
            cache.ram=Storage(cache.ram)
            cache.ram.ops=[]
            cache.ram.cache=cache
            cache.ram.seen=bytearray(m.sectors)
            cache.ram.hit=False
    return patch.object(Cache,'__init__',init)

def run(m,fault):
    with (maintenance(),hardware(m.eui),m.attach(),observe(m,fault),
          cached(m.path,m.raw,True) as (g,p,b)):
        deadline=time.monotonic()+120
        while True:
            failed=b'PZREL:FAIL' in lab.serial(m.path)
            entered=g.log.read_bytes().startswith(b'PZLIVE02')
            if failed or entered:break
            assert time.monotonic()<deadline,(receipts(m),p.stats())
            time.sleep(.04)
        assert not b.writes and failed==bool(fault) and entered==bool(not fault)
        steps=blocks(m.sectors)
        if fault=='flush':
            assert p.failed and p.stats()==(TOTAL-17920,7,16896),p.stats()
            assert receipts(m)==FULL[:11] and not g.log.read_bytes(),receipts(m)
            expect_ops=steps[:8]
        elif fault=='readback':
            assert p.ram.hit and p.stats()==(16896,1,0),p.stats()
            assert receipts(m)==['TRUSTED','RESUME','REAR'] and not g.log.read_bytes()
            expect_ops=steps[7:8]
        else:
            assert p.stats()==(TOTAL,11,0) and receipts(m)==FULL
            expect_ops=steps
        ops=[item for _,at,k in expect_ops for item in writes(at,k*512)]
        assert p.ram.ops==ops and p.ram.first==m.sectors
        cut(g)
        print('BACKEND',fault or 'success',p.stats(),'covered',p.ram.first,'writes',ops,'events',receipts(m),flush=True)
    if fault:m.audit_state('bound',expect(m,7 if fault=='flush' else 8))
    else:m.audit_state('spent',m.original)

def test(m):
    run(m,'flush')
    run(m,'readback')
    frame=m.run(17920,['TRUSTED','RESUME','FRONT','PMBR','COMPARED','SPENT','PUBLISH','VERIFIED'])
    assert m.run(0,[],False,True)==frame
    print('PASS failed backup GPT flush, changed header readback, retry and cold boot')

if __name__=='__main__':
    with platform('tcg'),lab.profile():
        with tempfile.TemporaryDirectory() as td,fixture(Path(td),163847) as m:test(m)
        with tempfile.TemporaryDirectory() as td,fixture(Path(td),163847) as m:
            run(m,None)
            m.run(0,[],False,True)
            print('PASS full coverage, durable replacement before abrupt exit and cold boot')
