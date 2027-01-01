"""Compare complete disks, TPM roots and owner reads across real cold starts."""
from audit43i import *
from home43i import desktop
def test(m):
    model=Model(m)
    step=model.execute
    step('format')
    step('put',b'alpha',b'first'*1700)
    step('put',b'beta',b'beta'*512)
    step('grow',size=model.max)
    step('put',b'alpha',bytes(range(256))*4096)
    name='বাংলা'.encode()
    step('rename',b'alpha',other=name)
    step('delete',b'beta')
    step('put',b'empty')
    step('put',b'reuse',b'r'*12287)
    step('list')
    step('get',name)
    step('get',b'empty')
    step('scrub',expect=[0]*4)
    desktop(m)
    model.check()
    print('PASS growth, allocation, reuse, rename, exact reads and independent boot')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:test(m)
