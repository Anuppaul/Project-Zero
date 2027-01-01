"""Lose the whole partition and both desktop slots with the GPT and replica intact."""
from audit43i import *
from home43i import desktop

def test(m):
    model=Model(m)
    model.execute('format')
    model.execute('grow',size=model.max)
    model.execute('put',b'old',b'old user content')
    model.execute('delete',b'old')
    model.execute('put',b'document',bytes(range(256))*101)
    original=m.raw
    run(m,'save-home',5)
    model.change('save-home',b'@home',original[8192:8192+3072])
    model.check()
    start=FIRST*512
    stop=(m.sectors-33)*512
    with m.disk.open('r+b') as f:
        f.seek(start);f.write(bytes(stop-start))
    work=bytearray(original)
    for off in (16,32):work[off*512:(off+6)*512]=bytes(3072)
    m.raw=bytes(work)
    assert not any(m.disk.read_bytes()[start:stop])
    print('LOST',stop-start,sha(m.raw),flush=True)
    # Repair the work volume before requesting a handoff to the desktop.
    # Restore-home runs to completion in firmware even with no live v1 slot.
    assert run(m,'restore-home',6)==[0,0,0,0]
    assert 'FALLBACK' in events(m) and m.raw==original
    with m.disk.open('rb') as file:
        file.seek(start)
        assert not any(file.read(stop-start))
    # The scrub only reconstitutes the current directory and live data.
    # The older slot is intentionally left empty. Neither deleted data nor
    # the superseded root should be recovered from the other drive.
    model.a[start:start+SLOT]=bytes(SLOT)
    model.execute('scrub',expect=[SLOT+8*4096,0,0,0])
    assert events(m).count('HEALED_DATA')==2 and 'HEALED_PRIMARY' in events(m)
    model.execute('get',b'document')
    model.execute('get',b'old',deny=True)
    desktop(m)
    model.check()
    print('PASS complete user partition and desktop slot loss, current files only')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),262144) as m:test(m)
