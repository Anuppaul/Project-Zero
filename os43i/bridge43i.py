"""Exercise both directions between desktop user records and the larger volume."""
from home43i import *
from audit43i import Model

def test(m):
    model=Model(m)
    model.execute('format')
    run(m,'export-home',1,b'today',size=6,desktop_gen=9)
    model.change('put',b'today',b'focus')
    model.check()
    model.execute('get',b'today')
    model.execute('put',b'today',b'back from the expanded volume')
    old=m.raw
    for record,gen in [(2,9),(6,8),(4,9)]:
        run(m,'import-home',3,b'today',size=record,desktop_gen=gen,deny=True)
        assert m.raw==old
    run(m,'import-home',3,b'today',size=6,desktop_gen=9)
    body=m.raw[33*512:38*512]
    assert body[:8]==b'PZFSB001' and struct.unpack_from('<Q',body,8)==(10,)
    assert body[1856:2048]==b'back from the expanded volume'.ljust(192,b'\0')
    assert m.raw[:32*512]==old[:32*512] and m.raw[38*512:]==old[38*512:]
    model.check()
    desktop(m)
    run(m,'save-home',3)
    assert m.raw[32*512:32*512+8]==b'PZFSC001'
    model.change('save-home',b'@home',m.raw[32*512:38*512])
    model.check()
    run(m,'save-home',4,deny=True)
    changed=m.raw
    m.raw=old
    run(m,'save-home',4,deny=True)
    run(m,'restore-home',4)
    assert m.raw==changed
    desktop(m)
    print('PASS file transfer, system record protection, snapshot freshness and second slot')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
