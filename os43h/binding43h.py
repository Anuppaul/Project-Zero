"""Exercise the ordinary signed selector independently of maintenance."""
from lab43h import platform,lab,Path,tempfile,fixture,FULL,TOTAL,hardware,time,Expected

def ordinary(m,name,expected):
    with hardware(m.eui),lab.vm(m.path,1,m.raw,secure=True,mirror=False) as g:
        deadline=time.monotonic()+75
        while b'PZREL:FAIL' not in lab.serial(m.path):
            assert time.monotonic()<deadline and not g.log.read_bytes(),lab.serial(m.path)[-160:]
            time.sleep(.04)
        assert not g.log.read_bytes() and b'PZREL:TARGET' not in lab.serial(m.path)
        assert not {'spare','rescue'}.intersection(x.get('device') for x in g.qmp('query-blockstats'))
        counts=lab.counters(g,'release')
        print('ORDINARY',name,expected.sectors,counts,flush=True)
        assert not counts[0]
    m.audit_state('spent',expected)

def test(m):
    frame=m.run(TOTAL,FULL)
    with m.disk.open('r+b') as f:f.truncate((m.sectors+1)*512)
    ordinary(m,'grown',Expected(m.sectors+1,m.original.extents))
    damaged=dict(m.original.extents)
    damaged[100000]=damaged[100000][:8]+(131071).to_bytes(8,'little')+damaged[100000][16:]
    with m.disk.open('r+b') as f:
        f.truncate(m.sectors*512)
        f.seek(51200000);f.write(damaged[100000])
    ordinary(m,'stale-size-claim',Expected(m.sectors,damaged))
    with m.disk.open('r+b') as f:
        f.seek(51200000);f.write(m.original.extents[100000])
    assert m.run(0,[],False,True)==frame
    print('PASS ordinary selector refused a larger device and an obsolete size claim')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),393216) as m:test(m)
