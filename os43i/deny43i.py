"""Allocation and identity limits. A denied command must issue no writes."""
from audit43i import *
from repair43i import flip
def test(m):
    model=Model(m)
    def reject(case,op,*args,gen=None,**kw):
        print('CONTROL',case,flush=True)
        run(m,op,model.gen if gen is None else gen,*args,deny=True,**kw)
    for path,offset in [(m.disk,(m.sectors-34)*512+511),(m.path/'replica.img',8)]:
        flip(path,offset)
        reject('occupied' if path==m.disk else 'wrong-role','format')
        flip(path,offset)
    model.check()
    model.execute('format')
    model.execute('put',b'full',b'x'*65536)
    reject('no-space','put',b'next',b'n')
    reject('no-cow','put',b'full',b'over')
    reject('shrink','grow',size=15)
    reject('overflow','grow',size=model.max+1)
    reject('bad-generation','delete',b'full',gen=1)
    reject('reformat','format',gen=0)
    reject('missing','get',b'absent')
    reject('oversize','put',b'full',size=1048577)
    reject('reserved','delete',b'@home')
    reject('slash','rename',b'full',other=b'a/b')
    reject('padding','rename',b'full',other=b'a\0bad')
    reject('unterminated','rename',b'full',other=b'x'*64)
    model.execute('get',b'full')
    model.execute('delete',b'full')
    model.execute('put',b'z'*63,b'y'*65536)
    model.execute('get',b'z'*63)
    print('PASS 14 refusals, 63-byte name and exact-fit reclamation')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),135169) as m:test(m)
