"""Disposable PK, KEK and db. Check recovery of the exact firmware-authorized OS."""
from lab43 import *
sys.path.append(str(native.ROOT/'os31o'))
import secure_vm_check as sec

def test(path):
    mod,ps=packages()
    with Service() as s:
        # The signing environment is removed before QEMU is started.
        with tempfile.TemporaryDirectory() as td:
            tmp=Path(td)
            _,k,c=sec.keypair(tmp)
            vars=sec.enrolled(tmp,c)
            def sign(img):
                (tmp/'out.efi').unlink(missing_ok=True)
                return sec.sign_pe(img,tmp,k,c)
            raw,img,l=init(path,1,mod,ps,s,sign)
        assert not tmp.exists()
        original=(path/'release.img').read_bytes()
        bad=bytearray(original);bad[bank_offset(0)+2048]^=1
        (path/'release.img').write_bytes(bad)
        with vm(path,1,raw) as g:
            denied(g,path)
            assert b'PZREL:TARGET' in serial(path) and b'PZ43:SECURE' not in serial(path)
            assert (path/'release.img').read_bytes()==bad
            print('PASS signed selector refused SetupMode, no repair')
        (path/'vars.fd').write_bytes(vars)
        try:
            with vm(path,1,raw,secure=True) as g:
                x=Build(g,*boot(g,path,0),ps,s)
                assert all(code in serial(path) for code in (b'PZ43:SECURE',b'PZ43:REPAIR',b'PZ43:RESTORED'))
                assert original==(path/'release.img').read_bytes()
                assert counters(g,'release')[0]==abi.BANK and not counters(g,'rescue')[0]
                private(x)
                x.frame()
                x.refused('f5');x.refused('f6')
                assert not x.u(abi.B+16) and counters(g,'release')[0]==abi.BANK
                x.launch(2,1);private(x,True);x.frame()
                x.grant(2);x.submit(2);x.result(check39.GOAL);x.frame();x.stop()
                assert s.peer.inbox==[check39.GOAL]
                assert g.disk.read_bytes()==raw
                print('PASS OVMF Secure Boot, signed selector and signed desktop, exact pinned repair, unsigned DBES install disabled, Goals live')
        finally:print('RECEIPTS',serial(path).split(b'PZREL:BEGIN:')[-1][-240:])
        assert enroll(str(path/'tpm'))==anchor42(initial(img))
def denied(g,path):
    end=time.monotonic()+90
    while b'PZREL:FAIL' not in serial(path):
        assert time.monotonic()<end and not g.log.read_bytes(),serial(path)[-200:]
        time.sleep(.06)
    assert not counters(g,'release')[0] and not counters(g,'rescue')[0] and not g.log.read_bytes()
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td,profile():test(Path(td))
