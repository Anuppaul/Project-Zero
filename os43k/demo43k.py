"""Run the README sequence with new processes, one deployment and four reboots."""
import sys,subprocess,tempfile
from pathlib import Path

def demo(parent):
    lab=parent/'disk'
    def run(*args):
        subprocess.run([sys.executable,'-B','-u',str(Path(__file__).with_name('media43k.py')),
                        args[0],str(lab),*args[1:]],check=True,stdin=subprocess.DEVNULL)
    run('prepare')
    for filename,seq in [
            ('files','f9 v n t e s t ret ret s a v e d +ret wait'),
            ('read','f9 v ret'),
            ('done','f9 v g 5 1 3 8 6 ret s 1 0 0 6 6 3 4 1 9 +ret f10 g o wait f9'),
            ('tail','f9 v ret f7')]:
        screen=parent/(filename+'.png')
        run('session',*seq.split(),'--screen',str(screen))
        assert screen.read_bytes().startswith(b'\x89PNG')
    print('PASS four desktop sessions and captures')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    with tempfile.TemporaryDirectory() as td:demo(Path(td))
