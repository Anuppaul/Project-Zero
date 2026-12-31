"""Run the current Zero OS fixtures on the same socketpair configuration as R31-O."""
from pathlib import Path
import contextlib,os,subprocess,sys,tempfile
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os43'))
import lab43 as lab,secure43,barrier43,replay43
sys.path.insert(0,str(ROOT/'os31o'))
import vtpm

@contextlib.contextmanager
def attach(state):
    real=subprocess.Popen
    with vtpm.device(state) as (devices,fds):
        def launch(args,**kw):
            if '-machine' in args:
                kw['pass_fds']=(*kw.get('pass_fds',()),*fds)
                args=args+devices
            return real(args,**kw)
        with patch.object(subprocess,'Popen',launch):yield

def main():
    if not __debug__:raise RuntimeError('assertions required')
    machine=lab.lab42.machine
    results=[]
    @contextlib.contextmanager
    def checked(*args,**kw):
        with machine(*args,**kw) as g:
            expected='tpm-tis' if lab.m.attach is attach else None
            vtpm.check(g.qmp,'tcg',expected)
            results.append(expected)
            yield g
    old=os.umask(0o077)
    try:
        with patch.object(lab.m,'attach',attach),patch.object(lab.lab42,'machine',checked):
            for title,fn in [('flush and retry',barrier43.exercise),('secure boot',secure43.test),
                             ('missing TPM and replay',replay43.exercise)]:
                with tempfile.TemporaryDirectory() as tmp,lab.profile():
                    print('START',title,flush=True)
                    fn(Path(tmp))
        assert results==['tpm-tis']*4+[None]+['tpm-tis']*3,results
        print('PASS R43 desktop fixture, 7 TIS launches and 1 no-device control, same vTPM transport')
    finally:os.umask(old)
if __name__=='__main__':main()
