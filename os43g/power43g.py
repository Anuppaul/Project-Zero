"""Interrupt every replacement publication step on one disk and one software TPM."""
from lab43g import (code,platform,lab,fixture,Path,tempfile,hardware,receipts,time,FULL)
from volatile43 import cached,cut

STEPS=(('stage',100000,1),*code.PLAN,('publish',100000,1))

def image(m,n):
    data=bytearray(67108864)
    for name,at,count in STEPS[:n]:
        lo=at*512
        hi=lo+count*512
        data[lo:hi]=m.info['pending'] if name=='stage' else m.original[lo:hi]
    return data

def test(m):
    for i,(name,_,n) in enumerate(STEPS):
        # The previous in-flight operation was lost. Allow that operation
        # through this time, then cut at the following unacknowledged write.
        prev=0 if not i else STEPS[i-1][2]*512
        with hardware(m.eui),m.attach(),cached(m.path,m.raw,True,stop_at=prev+1) as (g,p,b):
            deadline=time.monotonic()+115
            while not p.hit.wait(.04):
                assert not g.log.read_bytes() and b'PZREL:FAIL' not in lab.serial(m.path) and time.monotonic()<deadline,(receipts(m),p.stats())
            events=receipts(m)
            assert not g.log.read_bytes() and not b.writes and events[-1]==name.upper(),events
            assert p.barriers==int(i>0) and p.writes==prev+p.dirty and 0<p.dirty<=n*512,p.stats()
            cut(g)
            print('CUT',name,p.stats(),events,flush=True)
        phase='ready' if i==0 else ('spent' if i==len(STEPS)-1 else 'bound')
        m.audit_state(phase,image(m,i))
    frame=m.run(512,['TRUSTED','SEALED','PUBLISH','VERIFIED'])
    assert frame==m.run(0,[],False,True)
    print('PASS eleven consecutive cuts on one disk, publication-only retry and independent boot')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:test(m)
