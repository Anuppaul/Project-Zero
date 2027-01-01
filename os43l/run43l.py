"""Collect new VM observations in a fresh directory, then verify them."""
from pathlib import Path
import sys,subprocess
from verify43l import HERE,CASES
def run(out):
    out.mkdir(mode=0o700)
    def task(name,*programs):
        with (out/(name+'.log')).open('xb') as f:
            for path in programs:
                args=[sys.executable,'-B','-u',str(path)]
                if path.stem in ('verify43l','negative43l'):args.append(str(out))
                print('RUN',path.stem,flush=True)
                subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True)
    task('prior',*[HERE.parent/'os43k'/(k+'43k.py') for k in ('verify','negative','host')])
    task('host',HERE/'host43l.py')
    for name in CASES:task(name,HERE/(name+'43l.py'))
    for name,script in [('verified','verify'),('negative','negative')]:
        task(name,HERE/(script+'43l.py'))
        print((out/(name+'.log')).read_text())
if __name__=='__main__':
    if len(sys.argv)!=2 or not __debug__:raise SystemExit('use run43l.py NEW_DIRECTORY')
    run(Path(sys.argv[1]).absolute())
