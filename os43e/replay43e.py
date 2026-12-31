"""Run the private media drill in independent processes with two host controls."""
from media43e import prepare,drill,Path,tempfile
import subprocess,sys

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'demo'
        for action in ('prepare','drill'):
            subprocess.run([sys.executable,'-B','-u',str(Path(__file__).with_name('media43e.py')),
                            action,str(p)],check=True)
        for action,error in [(prepare,FileExistsError),(drill,ValueError)]:
            if action==drill:
                with (p/'spare.img').open('r+b') as f:f.write(b'bad')
            try:action(p)
            except error:print('PASS refuse',action.__name__,error.__name__)
            else:raise AssertionError(action)
