"""Use new storage while the primary bay is empty, then rejoin without a key."""
from owner43u import run,tempfile,Path
from hashlib import sha256

def inspect(lab):
    disks=[(lab/name).read_bytes() for name in ('extraA.img','extraB.img')]
    assert disks[0][4096:]==disks[1][4096:]==bytes(8*4096)+b'ok'+bytes(24*4096-2)
    print('EXPANDED_PAIR',2241,72,*(sha256(d).hexdigest() for d in disks),flush=True)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        lab=Path(td)/'disk'
        run(lab,'prepare','--sectors','131072')
        keys='f9 v add:32 e n a ret s 9 1 7 5 0 4 0 ret n b ret primary-unplug ret o k ret primary-return synced k'
        run(lab,'session',*keys.split(),'--expansion')
        inspect(lab)
        run(lab,'session','f9','v','down','ret','--expansion')
        inspect(lab)
        print('PASS expanded write while promoted, automatic primary repair and paired cold read')
