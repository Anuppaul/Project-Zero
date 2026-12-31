"""Recovery, publication, storage and clock tests with explicit accelerator selection."""
from pathlib import Path
import argparse,tempfile
from lab43d import lab,platform,native
from unittest.mock import patch
import clock43c
import late43d,barrier43,volatile43,inflight43c,power43,check43,fault43,replay43,secure43
from retry43c import trial

def clock(path):
    with patch.object(clock43c,'code',native):
        for name in ('wrong-base','frozen'):
            (path/name).mkdir()
            clock43c.test(path/name,name)

def main():
    tests={'clock':clock,'power':power43.exercise,'inflight':inflight43c.run,
           'primary':lambda p:late43d.trial(p,False,0),'archive':lambda p:late43d.trial(p,False,1),
           'cache':lambda p:volatile43.trials(p,False),'secure-cache':lambda p:volatile43.trials(p,True),
           'barrier':barrier43.exercise,'errors':fault43.errors,'retry':lambda p:trial(p,False),
           'replay':replay43.exercise,'signed':secure43.test,
           'generations':lambda p:check43.run(p,opts.cpus)}
    cli=argparse.ArgumentParser()
    cli.add_argument('test',choices=tests)
    cli.add_argument('--cpus',type=int,choices=[1,2,4,8],default=2)
    cli.add_argument('--accel',choices=['tcg','kvm'],default='kvm')
    opts=cli.parse_args()
    with platform(opts.accel),tempfile.TemporaryDirectory() as tmp,lab.profile():
        print('R43-D',opts.test,opts.accel,flush=True)
        tests[opts.test](Path(tmp))
        print('COMPLETE',opts.test,opts.accel,flush=True)
if __name__=='__main__':main()
