"""Cancel a real, disposable TCG endurance run after the first sample."""
import json,os,subprocess,sys,tempfile,time
from pathlib import Path
from journal43d import verify,Incomplete
from qualify43d import HERE

def test(tmp):
    output=tmp/'trial'
    data=tmp/'vm'
    data.mkdir(mode=0o700)
    worker=[sys.executable,'-B',str(HERE/'qualify43d.py'),str(output),'--seconds','180','--accel','tcg']
    with (tmp/'supervisor.log').open('xb') as log:
        proc=subprocess.Popen(worker,env=dict(os.environ,TMPDIR=str(data)),stdout=log,stderr=subprocess.STDOUT)
        try:
            deadline=time.monotonic()+300
            while True:
                assert proc.poll() is None and time.monotonic()<deadline
                progress=output/'progress.json'
                if progress.exists():
                    row=json.loads(progress.read_text())['latest']
                    if row['kind']=='sample':break
                time.sleep(.25)
            print('INTERRUPT after',row['elapsed_ns']/1e9,'seconds',row['cycles'],'cycles',flush=True)
        finally:
            proc.terminate()
            proc.wait(timeout=30)
    result=json.loads((output/'report.json').read_text())
    assert proc.returncode==2 and result['status']=='FAILED' and not result['kvm_24h_verified']
    assert 'measurement' not in result and 'KeyboardInterrupt' in result['error']
    assert not list(data.iterdir()),list(data.iterdir())
    with (output/'run.journal').open('rb') as fp:
        try:verify(fp,'tcg',180)
        except (Incomplete,ValueError) as err:print('REJECT',err)
        else:raise AssertionError('accepted an interrupted run')
    print('PASS cancelled live TCG workload, FAILED report, exit 2, no VM files left')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    with tempfile.TemporaryDirectory() as td:test(Path(td))
