"""Persistent hardware launcher exercise across three separate processes."""
from owner43u import run,tempfile,Path
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        lab=Path(td)/'disk'
        run(lab,'prepare','--sectors','131072')
        run(lab,'session',*'f9 v add:32 e n t ret ret o k ret k'.split(),'--expansion')
        run(lab,'session','f9','v','ret','--expansion')
        print('PASS physical expansion from Files with two independent desktop sessions')
