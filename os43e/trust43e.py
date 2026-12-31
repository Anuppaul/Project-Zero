"""The spare and release TPM must independently name the recoverable record."""
from lab43e import fixture,platform,lab,Path,tempfile,events,sha
from secure43 import denied
import spare43

def refuse(m,name,before,anchor):
    with m.attach(),lab.vm(m.path,m.n,m.raw,secure=True) as g:
        denied(g,m.path)
        log=lab.serial(m.path)
        assert b'PZ43:SECURE' in log and b'PZ43E:SOURCE\r\nPZ43E:ADMITTED' in log
        assert b'PZ43:REPAIR' not in log and b'PZ43E:FILE' not in log
        assert b'PZ43E:VERIFIED' not in log and not lab.counters(g,'spare')[0]
    assert m.disk.read_bytes()==before and m.archive.read_bytes()==m.copy
    assert lab.enroll(m.state)==anchor and lab.m.nv(m.state)==m.catalog
    print('PASS',name,'unchanged primary, archive and TPM',sha(before),sha(m.copy),anchor.hex(),m.catalog.hex(),flush=True)

def test(m):
    before=m.damage('blank',True)
    original=m.path/'spare.img'
    saved=m.path/'saved.img'
    other=m.path/'alternate.img'
    alt=sha(other.read_bytes())
    original.rename(saved)
    other.rename(original)
    refuse(m,'pin',before,m.anchor)
    assert sha(original.read_bytes())==alt
    original.rename(other)
    saved.rename(original)
    # Provision an independent TPM with the same catalog and a different
    # release anchor. Do not change the first TPM or either release disk.
    state=Path(m.state)
    state.rename(m.path/'original-tpm')
    mod,ps=lab.packages()
    fresh,raw=lab.install(m.path,m.n,mod,ps)
    assert fresh==m.state and raw==m.raw
    altered=bytearray(m.first)
    altered[-1]^=1
    anchor=lab.enroll(fresh,altered)
    assert anchor==lab.anchor42(altered) and anchor!=m.anchor
    refuse(m,'anchor',before,anchor)
    state.rename(m.path/'other-tpm')
    (m.path/'original-tpm').rename(state)
    m.audit(before)
    m.boot(True,m.total+lab.abi.BANK,events(*(s[0] for s in m.spans)))
    print('PASS same damaged primary recovered with both original bindings',flush=True)

if __name__=='__main__':
    with platform('tcg'),lab.profile():
        with tempfile.TemporaryDirectory() as td,fixture(Path(td),alternate=True) as m:test(m)
        with tempfile.TemporaryDirectory() as td:spare43.test(Path(td))
