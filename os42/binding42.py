"""Check the selector with an independent TPM, both absent and mismatched OS state."""
from crash42 import reject
from lab42 import *
def test(path):
    mod,ps=packages()
    with Service() as srv:
        raw,img,l=prepare(path,1,mod,ps,srv)
        data=(path/'release.img').read_bytes()
        (path/'tpm').rename(path/'original')
        (path/'tpm').mkdir()
        state=str(path/'tpm')
        assert m.nv(state,mod)==m.genesis(mod)
        reject(path,raw,data,'missing OS index')
        # Definition can succeed only if the selector did not enroll it.
        other=initial(img)+b'different lab'
        expected=digest(bytes(32)+digest(other))
        assert enroll(state,other)==expected
        reject(path,raw,data,'different OS anchor')
        assert enroll(state)==expected
        (path/'tpm').rename(path/'foreign')
        (path/'original').rename(path/'tpm')
        with machine(path,1,raw) as g:
            boot(g,path,0)
        assert enroll(state)==anchor42_seed(img)
        print('PASS selector did not enroll or replace foreign state, original VM boots')
def anchor42_seed(img):return digest(bytes(32)+digest(initial(img)))
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,profile():test(Path(tmp))
