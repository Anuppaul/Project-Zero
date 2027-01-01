"""Reproduce the full Q35 suite and verify fresh evidence in a new directory."""
from pathlib import Path
import sys,subprocess
from verify43i import CASES,HERE

def run(folder):
    folder.mkdir(mode=0o700)
    def task(output,*scripts):
        with (folder/(output+'.log')).open('xb') as f:
            for script in scripts:
                args=[sys.executable,'-B','-u',str(script)]
                if script.stem in ('negative43i','verify43i'):args.append(str(folder))
                print('RUN',script.stem,flush=True)
                subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True)
    task('prior',*[HERE.parent/'os43h'/(v+'43h.py') for v in ('verify','negative','host')])
    task('host',HERE/'host43i.py')
    for name in CASES:task(name,HERE/(name+'43i.py'))
    task('verified',HERE/'verify43i.py')
    task('negative',HERE/'negative43i.py')
    print((folder/'verified.log').read_text(),(folder/'negative.log').read_text())

if __name__=='__main__':
    if len(sys.argv)!=2 or not __debug__:raise SystemExit('run43i.py NEW_DIRECTORY')
    run(Path(sys.argv[1]).absolute())
