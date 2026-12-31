"""Run each isolated external VM qualification in its own process."""
from lab43c import fixture,lab
from pathlib import Path
import tempfile,subprocess
from unittest.mock import patch
import argparse,check43,soak43,power43,volatile43,secure43,replay43,barrier43,fault43

def soak(path,args):
    # An interrupt-by-interrupt QEMU log can fill tmpfs during endurance
    # runs. Keep QMP, serial, boot receipts and all workload assertions.
    launch=subprocess.Popen
    def bounded(argv,**kw):
        if '-machine' in argv and '-d' in argv:
            i=argv.index('-d')
            if argv[i+1:i+4]==['int','-D','exceptions.log']:
                argv=argv[:i]+argv[i+4:]
        return launch(argv,**kw)
    with patch.object(subprocess,'Popen',launch if args.interrupt_log else bounded):
        soak43.exercise(path,args.seconds,args.cpus,False)

def main():
    tests={'power':power43.exercise,'cache':lambda p:volatile43.trials(p,False),
           'secure-cache':lambda p:volatile43.trials(p,True),'signed':secure43.test,
           'barrier':barrier43.exercise,'replay':replay43.exercise,'errors':fault43.errors,
           'generations':lambda p:check43.run(p,args.cpus),
           'soak':lambda p:soak(p,args)}
    cli=argparse.ArgumentParser()
    cli.add_argument('test',choices=tests)
    cli.add_argument('--cpus',type=int,choices=[1,2,4,8],default=2)
    cli.add_argument('--seconds',type=int,default=86400)
    cli.add_argument('--interrupt-log',action='store_true',help='keep the large QEMU interrupt trace during a short soak')
    args=cli.parse_args()
    if args.seconds<1:cli.error('duration must be positive')
    with fixture(),tempfile.TemporaryDirectory() as td,lab.profile():
        print('R43-C',args.test,flush=True)
        tests[args.test](Path(td))
if __name__=='__main__':main()
