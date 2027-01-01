"""Collect new VM observations in a fresh directory, then verify them."""
from pathlib import Path
import sys,subprocess
from verify43k import HERE,CASES
def run(out):
    out.mkdir(mode=0o700)
    def task(name,*programs):
        with (out/(name+'.log')).open('xb') as f:
            for path in programs:
                args=[sys.executable,'-B','-u',str(path)]
                if path.stem in ('verify43k','negative43k'):args.append(str(out))
                print('RUN',path.stem,flush=True)
                subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True)
    task('prior',*[HERE.parent/'os43j'/(k+'43j.py') for k in ('verify','negative','host')])
    task('host',HERE/'host43k.py')
    for name in CASES:task(name,HERE/(name+'43k.py'))
    for name,script in [('verified','verify'),('negative','negative')]:
        task(name,HERE/(script+'43k.py'))
        print((out/(name+'.log')).read_text())
if __name__=='__main__':
    if len(sys.argv)!=2 or not __debug__:raise SystemExit('use run43k.py NEW_DIRECTORY')
    run(Path(sys.argv[1]).absolute())
