"""Negative control. A trusted test signer pins a different release."""
from secure43 import *

def test(path):
    mod,ps=packages()
    selector=recovery43.selector
    def different(pair,pin):
        assert len(pin)==32
        return selector(pair,bytes([pin[0]^1])+pin[1:])
    with tempfile.TemporaryDirectory() as td,Service() as s:
        tmp=Path(td)
        _,k,c=sec.keypair(tmp)
        variables=sec.enrolled(tmp,c)
        def sign(img):
            (tmp/'out.efi').unlink(missing_ok=True)
            return sec.sign_pe(img,tmp,k,c)
        with patch.object(recovery43,'selector',different):
            raw,img,l=init(path,1,mod,ps,s,sign)
    (path/'vars.fd').write_bytes(variables)
    before=[(path/name).read_bytes() for name in ('release.img','rescue.img')]
    assert bank(before[0],0)==bank(before[1],0)==initial(img)
    with vm(path,1,raw,secure=True) as g:
        denied(g,path)
        assert b'PZ43:SECURE' in serial(path) and b'PZ43:REPAIR' not in serial(path)
    assert before==[(path/name).read_bytes() for name in ('release.img','rescue.img')]
    assert enroll(str(path/'tpm'))==anchor42(initial(img))
    print('PASS Secure Boot and TPM agree on valid lab inputs, different signed pin denies both banks before repair or launch')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td,profile():test(Path(td))
