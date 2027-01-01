"""Run the README sequence with new processes, one deployment and four reboots."""
import sys,subprocess,tempfile
from pathlib import Path

def demo(parent):
    lab=parent/'disk'
    def run(*args):
        subprocess.run([sys.executable,'-B','-u',str(Path(__file__).with_name('media43l.py')),
                        args[0],str(lab),*args[1:]],check=True,stdin=subprocess.DEVNULL)
    run('prepare')
    for filename,seq in [
            ('files','f9 v n t e s t ret ret s a v e d +ret wait'),
            ('read','f9 v ret'),
            ('done','f9 v s 4 2 9 4 9 6 7 3 0 3 ret ret f7 backspace backspace a 5 ret'),
            ('tail','f9 v ret f7')]:
        screen=parent/(filename+'.png')
        run('session',*seq.split(),'--screen',str(screen))
        assert screen.read_bytes().startswith(b'\x89PNG')
    print('PASS four desktop sessions and captures')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    with tempfile.TemporaryDirectory() as td:demo(Path(td))
