"""Verify the primary-bay launcher through independent owner processes."""
from pathlib import Path
import subprocess,sys,tempfile

def run(root,*args):
    subprocess.run([sys.executable,'-B','-u',str(Path(__file__).with_name('media43u.py')),
                    args[0],str(root),*args[1:]],check=True,stdin=subprocess.DEVNULL)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        lab=Path(td)/'disk'
        run(lab,'prepare','--sectors','131072')
        run(lab,'session',*'f9 v n t e s t ret ret s a v e d ret primary-unplug ret x ret k primary-return synced k'.split(),'--primary-bay')
        run(lab,'session','f9','v','ret','--primary-bay')
        print('PASS owner primary bay, degraded save, live rebuild and new session')
