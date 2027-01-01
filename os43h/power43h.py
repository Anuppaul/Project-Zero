"""Lose each in-flight write on the same persistent replacement and vTPM."""
from lab43h import (platform,Path,lab,fixture,tempfile,time,maintenance,hardware,patch,
                    expect,blocks,receipts,FULL)
from volatile43 import Cache,cached,cut

class Trace(bytearray):
    def __setitem__(self,k,value):
        if isinstance(k,slice):self.ops.append((k.start//512,len(value)))
        super().__setitem__(k,value)

def observe(m):
    make=Cache.__init__
    def init(cache,file):
        make(cache,file)
        if file==m.disk:
            cache.ram=Trace(cache.ram)
            cache.ram.ops=[]
    return patch.object(Cache,'__init__',init)

def writes(lba,size):
    return [(lba+offset//512,min(size-offset,524288)) for offset in range(0,size,524288)]

def test(m):
    steps=blocks(m.sectors)
    for i,(name,lba,n) in enumerate(steps):
        prev=steps[i-1][2]*512 if i else 0
        ops=writes(steps[i-1][1],prev)+writes(lba,n*512)[:1]
        with (maintenance(),hardware(m.eui),m.attach(),observe(m),
              cached(m.path,m.raw,True,stop_at=prev+1) as (g,p,b)):
            end=time.monotonic()+120
            while not p.hit.wait(.04):
                assert time.monotonic()<end and b'PZREL:FAIL' not in lab.serial(m.path) and not g.log.read_bytes(),receipts(m)
            assert not b.writes and not g.log.read_bytes()
            assert receipts(m)[-1]==name.upper() and p.ram.ops==ops,(receipts(m),p.ram.ops)
            assert p.stats()==(prev+ops[-1][1],int(i>0),ops[-1][1])
            cut(g)
            print('CUT',name,p.stats(),ops,receipts(m),flush=True)
        phase='ready' if i==0 else 'spent' if name=='publish' else 'bound'
        m.audit_state(phase,expect(m,i))
    frame=m.run(512,['TRUSTED','SEALED','PUBLISH','VERIFIED'])
    assert frame==m.run(0,[],False,True)
    print('PASS all eleven in-flight cuts and publication-only retry')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),262151) as m:test(m)
