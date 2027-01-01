"""Reproduce the operator workflow with no editing or deletion of retired images."""
from owner43u import *
import hashlib
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        lab=Path(td)/'disk'
        run(lab,'prepare','--sectors','131072')
        run(lab,'session',*'f9 v add:8 e add:8 e n a ret s 9 1 4 2 2 7 2 ret n b ret ret h i ret'.split(),'--expansion')
        old=[(lab/f'extra{x}.img').read_bytes() for x in 'AB']
        assert all(data[4096:4098]==b'hi' for data in old)
        run(lab,'session',*'f9 v swap:1 swap:2 down ret'.split(),'--expansion')
        for idx,name in enumerate('AB'):
            assert old[idx]==(lab/f'extra{name}.img').read_bytes()==(lab/f'extra{name}.spare.img').read_bytes()
            print('RETIRED',idx+1,hashlib.sha256(old[idx]).hexdigest(),flush=True)
        run(lab,'session',*'f9 v down ret esc k'.split(),'--expansion')
        print('PASS operator paired growth, two independent swaps, preserved originals and cold scrub')
