"""Observe automatic secondary admission. No input between insertion and rebuild."""
from replacement43u import *

def test(m):
    o=Model(m);o.execute('format');o.execute('put',b'one',b'alpha')
    with bay(m) as x:
        mount(x);eject(x,'copyctl')
        for i,name in enumerate(('foreign','occupied','newctl')):
            before=x.u(U+192)
            disk=insert(m,x,name,name!='foreign',name=='occupied')
            status=joined(x,i)
            assert x.u(U+192)==before
            assert m.disk.read_bytes()==o.a and x.g.memory(x.p+k.ROOT,32)==o.nv
            if i<2:
                assert status==[i+1,0,i+1,1,1,16,0,0]
                expected=bytearray(len(o.b))
                if i:expected[-1]=88
                assert disk.read_bytes()==expected
                print('UNTOUCHED',name,sha(expected),o.nv.hex())
                eject(x,name)
        assert status==[3,1,2,3,3,12,1,1]
        expected=bytearray(len(o.b))
        expected[:512]=o.b[:512]
        start=(8+STRIDE)*512
        expected[start:start+SLOT]=o.b[start:start+SLOT]
        start=(8+DATA)*512
        expected[start:start+4096]=o.b[start:start+4096]
        assert disk.read_bytes()==expected
        print('AUTOSPARE',sha(expected),o.nv.hex())
        trace(x,'online')
        press(x,'k',mode=12,note=b'Verified / copies')
    o.check()
    with bay(m,disk) as x:
        assert mount(x)[5]==3
        assert press(x,'ret')[3]==b'alpha'
        assert disk.read_bytes()==expected and not x.u(k.ATTEMPTS)
        print('SPARE_COLD',sha(expected),o.nv.hex())
    o.check()
    print('PASS unattended spare rejection, rebuild and paired cold read')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
