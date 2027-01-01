"""Inject independent metadata, payload and replay damage between real boots."""
from audit43i import *
from home43i import desktop

def flip(path,offset):
    with path.open('r+b') as out:
        out.seek(offset)
        before=out.read(1)
        out.seek(offset)
        out.write(bytes([before[0]^128]))
    print('DAMAGE',path.name,offset,flush=True)

def test(m):
    model=Model(m)
    step=model.execute
    step('format')
    step('put',b'one',b'hello'*1500)
    step('put',b'two',b'mirror')
    a,r=m.disk,m.path/'replica.img'
    ra,rr=FIRST*512,8*512
    da,dr=ra+DATA*512,rr+DATA*512
    flip(a,ra+1356);flip(a,da+7100);flip(r,dr+8192+4000)
    assert run(m,'get',3,b'one')==[0,0,8704,0]
    assert (m.path/'mail.img').read_bytes()[4096*512:4096*512+7500]==b'hello'*1500
    assert 'FALLBACK' in events(m)
    step('scrub',expect=[SLOT+8192,4096,0,0])
    assert events(m)[-5:]==['HEALED_DATA','HEALED_COPY','HEALED_PRIMARY','SCRUB','DONE']
    flip(r,rr+130000)
    step('scrub',expect=[0,SLOT,0,0])
    step('scrub',expect=[0]*4)
    flip(a,da);flip(r,dr)
    run(m,'get',3,b'one',deny=True)
    run(m,'scrub',3,deny=True)
    flip(a,da)
    step('scrub',expect=[0,8192,0,0])
    old=[path.read_bytes() for path in [a,r]]
    step('delete',b'two')
    for path,data in zip((a,r),old):path.write_bytes(data)
    run(m,'list',4,deny=True)
    run(m,'get',3,b'two',deny=True)
    assert [a.read_bytes(),r.read_bytes()]==old
    desktop(m)
    print('PASS degraded reads, repair in both directions, double damage and disk replay refusal')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),163847) as m:test(m)
