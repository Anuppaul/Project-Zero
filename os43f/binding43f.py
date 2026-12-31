"""Separate TPM and independent ordinary-boot checks on fresh, disposable state."""
from lab43f import lab,platform,fixture,Path,tempfile,receipts,time,erase,ALL,boot
from secure43 import denied
from volatile43 import cached,cut

def test(m):
    # Normal boot reaches the primary through the firmware's own FAT reader.
    for sector,part in [(1,'front_header'),(131071,'rear_header')]:
        damaged=erase(bytearray(m.original),[part])
        m.disk.write_bytes(damaged)
        with cached(m.path,m.raw,True) as (g,p,b):
            deadline=time.monotonic()+75
            while not g.log.read_bytes().startswith(b'PZLIVE02'):
                assert time.monotonic()<deadline and b'PZREL:FAIL' not in lab.serial(m.path)
                time.sleep(.02)
            print('ORDINARY',sector,p.stats(),'spare absent',flush=True)
            assert p.ram==m.original and not b.writes and not receipts(m)
            cut(g)
        assert p.stats()==(16896,1,0)
        m.audit(m.original)
    # Provision a second software TPM with matching catalog but different release.
    before=erase(bytearray(m.damage('file',True)),ALL)
    m.disk.write_bytes(before)
    state=Path(m.state)
    state.rename(m.path/'first-tpm')
    mod,ps=lab.packages()
    fresh,raw=lab.install(m.path,m.n,mod,ps)
    assert fresh==m.state and raw==m.raw
    different=bytearray(m.first)
    different[-1]^=1
    anchor=lab.enroll(fresh,different)
    assert anchor==lab.anchor42(different) and anchor!=m.anchor
    with m.attach(),lab.vm(m.path,1,m.raw,secure=True) as g:
        denied(g,m.path)
        assert receipts(m)==['CHECKED'] and not lab.counters(g,'spare')[0]
        assert b'PZ43:REPAIR' not in lab.serial(m.path)
    assert lab.enroll(fresh)==anchor and lab.m.nv(fresh)==m.catalog
    print('PASS foreign TPM refused',anchor.hex(),flush=True)
    state.rename(m.path/'other-tpm')
    (m.path/'first-tpm').rename(state)
    m.audit(before)
    boot(m,ALL,('file',),True)
    print('PASS original TPM and same damaged disk',flush=True)

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:test(m)
