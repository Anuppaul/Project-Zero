"""Collect new VM observations in a fresh directory, then verify them."""
from pathlib import Path
import sys,subprocess
from verify43u import HERE,CASES
def run(out):
    out.mkdir(mode=0o700)
    def task(name,*programs):
        with (out/(name+'.log')).open('xb') as f:
            for path in programs:
                args=[sys.executable,'-B','-u',str(path)]
                if path.stem in ('verify43u','negative43u'):args.append(str(out))
                print('RUN',path.stem,flush=True)
                subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True)
    task('prior',*[HERE.parent/'os43p'/(k+'43p.py') for k in ('verify','negative','host','allocation','metadata')])
    task('host',HERE/'host43u.py')
    task('allocation',HERE/'allocation43u.py')
    task('metadata',HERE/'metadata43u.py')
    for name in CASES:task(name,HERE/(name+'43u.py'))
    for name,script in [('verified','verify'),('negative','negative')]:
        task(name,HERE/(script+'43u.py'))
        print((out/(name+'.log')).read_text())
if __name__=='__main__':
    if len(sys.argv)!=2 or not __debug__:raise SystemExit('use run43u.py NEW_DIRECTORY')
    run(Path(sys.argv[1]).absolute())
