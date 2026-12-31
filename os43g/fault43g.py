"""Inject storage errors and torn records on one disposable replacement."""
from lab43g import (lab,platform,fixture,Path,tempfile,hardware,receipts,time,patch,TOTAL,NAMES)
from power43g import image
from denial43g import refuse
from volatile43 import Cache,cached,cut

MARK=51200000

class Fault(bytearray):
    hit=False
    def __getitem__(self,k):
        data=super().__getitem__(k)
        if isinstance(k,slice) and self.cache.barriers==1 and not self.hit and k.start<=MARK<k.stop:
            data[MARK-k.start]^=1
            self.hit=True
        return data

def error(m,flush):
    make=Cache.__init__
    def corrupt(cache,file):
        make(cache,file)
        if file==m.disk and not flush:
            cache.ram=Fault(cache.ram)
            cache.ram.cache=cache
    with (patch.object(Cache,'__init__',corrupt),hardware(m.eui),m.attach(),
          cached(m.path,m.raw,True,fail_flush=flush) as (g,p,b)):
        deadline=time.monotonic()+110
        while b'PZREL:FAIL' not in lab.serial(m.path):
            assert time.monotonic()<deadline and not g.log.read_bytes(),(p.stats(),receipts(m),lab.serial(m.path)[-300:])
            time.sleep(.04)
        assert not b.writes and not g.log.read_bytes()
        assert receipts(m)==['TRUSTED','BLANK','STAGE'],receipts(m)
        if flush:assert p.failed and p.stats()==(512,0,512)
        else:assert p.ram.hit and p.stats()==(512,1,0)
        print('ERROR','flush' if flush else 'readback',p.stats(),receipts(m),flush=True)
        cut(g)
    m.audit_state('ready',image(m,0 if flush else 1))

def test(m):
    error(m,True)
    error(m,False)
    data=image(m,1)
    data[MARK+8:MARK+512]=bytes(504)
    m.disk.write_bytes(data)
    refuse(m,'incomplete-id')
    data[MARK:MARK+64]=m.info['pending'][:64]
    m.disk.write_bytes(data)
    with hardware(m.eui),m.attach(),cached(m.path,m.raw,True,stop_at=513) as (g,p,b):
        assert p.hit.wait(110) and not b.writes and not g.log.read_bytes(),receipts(m)
        assert receipts(m)==['TRUSTED','BLANK','STAGE','BOUND','BANK'] and p.barriers==1
        cut(g)
        print('RESTAGE',p.stats(),receipts(m),flush=True)
    m.audit_state('bound',image(m,1))
    m.blank()
    refuse(m,'bound-blank','bound')
    data=image(m,1)
    fat=2834*512
    data[fat:fat+512]=m.original[fat:fat+512]
    m.disk.write_bytes(data)
    refuse(m,'out-of-order','bound')
    data=image(m,1)
    start=100016*512
    data[start:start+4096]=m.original[start:start+4096]
    data[start]^=0xff
    m.disk.write_bytes(data)
    refuse(m,'foreign-bank','bound')
    data[start]=m.original[start]
    m.disk.write_bytes(data)
    frame=m.run(TOTAL-512,['TRUSTED','RESUME',*NAMES,'COMPARED','SPENT','PUBLISH','VERIFIED'])
    data=bytearray(m.original)
    data[MARK+4:MARK+512]=m.info['pending'][4:]
    m.disk.write_bytes(data)
    assert m.run(512,['TRUSTED','SEALED','PUBLISH','VERIFIED'])==frame
    assert m.run(0,[],False,True)==frame
    print('PASS failed barrier and bad readback stopped, torn stage, payload and claim recovered')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:test(m)
