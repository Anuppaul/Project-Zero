"""Restore a lost signed ESP, then boot with the rescue medium physically absent from QEMU."""
from lab43e import fixture,platform,lab,Path,tempfile,events

def test(m):
    m.damage('blank',True)
    first=m.boot(True,m.total+lab.abi.BANK,events(*(x[0] for x in m.spans)))
    assert m.boot(False,0,[],True)==first
    print('PASS erased ESP and active bank, cold boot without spare',flush=True)
    assert m.boot(False,0,[],True,False)==first
    print('PASS no spare and no archive, degraded cold boot',flush=True)
    assert m.boot(True,0,events())==first
    print('PASS clean idempotent spare',flush=True)
    for damage in ('file','changed'):
        m.damage(damage)
        assert m.boot(True,m.length,events('file'))==first
        print('PASS selector',damage,'only the file extent written',flush=True)

    # Retain unrelated bytes in unused ESP space and in the inactive bank.
    baseline=bytearray(m.original)
    for off in (m.file+m.length+512,lab.bank_offset(1)+65536):
        baseline[off:off+512]=bytes(range(256))*2
    m.original=bytes(baseline)
    partial=bytearray(baseline)
    for _,at,n in m.spans[1:]:
        region=slice(at*512,(at+n)*512)
        buf=partial[region]
        i=next(i for i,b in enumerate(buf) if b)
        buf[i]=0
        partial[region]=buf
    m.disk.write_bytes(partial)
    assert m.boot(True,m.total-m.length,events(*(s[0] for s in m.spans[1:])))==first
    print('PASS partial metadata erasure, file and both unrelated sentinels unchanged',flush=True)
    assert m.boot(False,0,[],False,False)==first
    print('PASS final independent cold start',flush=True)

if __name__=='__main__':
    with platform('tcg'),tempfile.TemporaryDirectory() as td,lab.profile(),fixture(Path(td)) as m:test(m)
