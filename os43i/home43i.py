"""User key events on the ordinary desktop, backup and loss of both v1 slots."""
from lab43i import *

def desktop(m,keys=()):
    with hardware(m.eui),lab.vm(m.path,1,m.raw,secure=True,mirror=False) as machine:
        x=lab.Build(machine,*lab.boot(machine,m.path,0),m.ps,m.srv)
        lab.private(x)
        assert x.frame()==m.frame
        for key in keys:x.key(key)
        x.stop()
        m.raw=machine.disk.read_bytes()
        print('DESKTOP',len(keys),sha(m.raw),flush=True)
        assert not lab.counters(machine,'release')[0]

def test(m):
    from audit43i import Model
    oracle=Model(m)
    oracle.execute('format')
    desktop(m,['f9','n','l','o','g','ret','down','down','ret','z','e','r','o','ret'])
    original=m.raw
    assert b'log' in original[8192:38*512] and b'zero' in original[8192:38*512]
    assert struct.unpack_from('<Q',original,8192+8)==(11,)
    assert original[17*512+2080:17*512+2116]==b'log'.ljust(32,b'\0')+b'zero'
    run(m,'save-home',1)
    oracle.change('save-home',b'@home',original[8192:8192+3072])
    oracle.check()
    assert m.raw==original
    broken=bytearray(original)
    for pos in (16,32):broken[pos*512:(pos+6)*512]=bytes(3072)
    m.raw=bytes(broken)
    run(m,'restore-home',2)
    assert m.raw[8192:8192+3072]==original[8192:8192+3072]
    assert m.raw[:8192]==original[:8192] and m.raw[8192+3072:]==broken[8192+3072:]
    repaired=m.raw
    run(m,'restore-home',2)
    assert m.raw==repaired
    desktop(m)
    assert m.raw==repaired
    oracle.check()
    print('PASS home backup and recovery')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:test(m)
