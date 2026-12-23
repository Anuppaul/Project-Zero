"""External actual 10s deadline/lock fixture; disposable staged trees only."""
import csv,fcntl,os,runpy,signal,subprocess as sp,sys,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23i/test.py'))
A,S,stage,rec,image,target_pid=(T[k] for k in ('A','S','stage','rec','image','target_pid'))
L=runpy.run_path(str(R.parent/'r23ja/lifecycle.py'))
wait_stopped=L['wait_stopped'];locked=L['locked'];status=L['status']
D=lambda s:b'active launch refused: '+s.encode()+b'\n'
TIMEOUT=D('target timed out; effects may be committed')
VERIFY=D('profile verification timed out')
LOCK=D('parent lock admission timed out')
counts={};rows=[]
def ok(k,v=True):
    assert v,k
    counts[k]=counts.get(k,0)+1
def sleep_until(t):
    while (delta:=t-time.monotonic())>0:time.sleep(delta)
def gone(pid):
    return not Path(f'/proc/{pid}').exists()
def run_case(label,baseline=False):
    exe=R.parent/'r23jb/launch-active' if baseline else R/'launch-active'
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700)
        a=stage(root);A.operate(root,'activate',0,a.name)
        state=root/A.STATE;pointer=state.read_bytes()
        pending=root/A.PENDING;pending.write_bytes(b'pending sentinel');pending.chmod(0o600)
        d=t/'data';d.mkdir(mode=0o700);j=d/'versions.pzt'
        r1=rec(1,{1:b'prior'});r2=rec(2,{1:b'next'})
        before=image([r1]);after=image([r1,r2]);j.write_bytes(before);j.chmod(0o600)
        fd=None;p=None;child=None;begin=None;release_ms=None;child_ms=None;committed=False;prefix=b''
        def lock():
            nonlocal fd
            _,fd=S.parent_fd(root);fcntl.flock(fd,fcntl.LOCK_EX)
        def release():
            nonlocal fd,release_ms
            os.close(fd);fd=None;release_ms=(time.monotonic()-begin)*1000
        def start(probe=None,sel='store-commit'):
            nonlocal p,begin
            begin=time.monotonic()
            p=sp.Popen([probe or exe,root,'1',a.name,sel,d],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
        def observe():
            nonlocal child,child_ms
            child=target_pid(p);child_ms=(time.monotonic()-begin)*1000;ok('actual target observed',locked(root))
        def stop_parent():
            p.send_signal(signal.SIGSTOP)
            pid,st=os.waitpid(p.pid,os.WUNTRACED)
            ok('coordinator stopped',pid==p.pid and os.WIFSTOPPED(st) and os.WSTOPSIG(st)==signal.SIGSTOP)
        def finish(expected,err,window=None):
            nonlocal child
            p.wait(timeout=15);elapsed=(time.monotonic()-begin)*1000
            out,actual_err=p.communicate()
            ok(label+' exact result',(p.returncode,out,actual_err)==(expected,b'',err))
            if window:ok(label+' observed elapsed within window',window[0]<=elapsed<=window[1])
            if child is not None:
                ok('observed child reaped',gone(child));child=None
            ok('lock released',not locked(root))
            ok('exact journal',j.read_bytes()==(after if committed else before))
            ok('no torn journal',not (d/'.pz-txn-pending').exists())
            ok('exact pointer and pending',state.read_bytes()==pointer and pending.read_bytes()==b'pending sentinel')
            rows.append((label,'JB' if baseline else 'JC',elapsed,release_ms,child_ms,p.returncode,committed))
        try:
            if label=='baseline-lock':
                lock();start(sel='store-check');sleep_until(begin+10.25)
                ok('JB still waiting past ten seconds',p.poll() is None)
                release();finish(0,b'',(10250,12500))
            elif label=='baseline-lock-target':
                lock();start();sleep_until(begin+3);release();observe()
                finish(126,TIMEOUT,(12500,15000))
            elif label=='lock-timeout':
                lock();start(sel='store-check');p.wait(timeout=13)
                elapsed=(time.monotonic()-begin)*1000
                ok('lock still held by fixture',locked(root))
                ok('lock timeout elapsed',9800<=elapsed<=12000)
                release();finish(125,LOCK)
            elif label=='lock-release':
                lock();start(sel='store-check');sleep_until(begin+.20)
                ok('waiting before release',p.poll() is None);release()
                finish(0,b'',(180,2000))
            elif label=='lock-stale':
                lock();start(sel='store-check');sleep_until(begin+.15)
                pointer=A.encode({'generation':2,'current':a.name,'previous':None})
                tmp=root/'fixture-state';tmp.write_bytes(pointer);tmp.chmod(0o600);os.replace(tmp,state)
                release();finish(125,D('committed identity or state'),(130,2000))
            elif label=='target-timeout':
                start();observe();finish(126,TIMEOUT,(9800,12000))
            elif label=='lock-target-timeout':
                lock();start();sleep_until(begin+3);release();observe()
                ok('lock wait consumed operation budget',child_ms>=2900)
                finish(126,TIMEOUT,(9800,12000))
                ok('target got less than 8s',rows[-1][2]-child_ms<8000)
            elif label=='target-success':
                start();observe();p.stdin.write(r2);p.stdin.flush();p.stdin.close();p.stdin=None;committed=True
                finish(0,b'',(0,2000))
            elif label in ('verifier-pre','verifier-armed','lock-verifier'):
                if label=='lock-verifier':lock()
                start(probe=R/'lifecycle-probe')
                if label=='lock-verifier':sleep_until(begin+3);release()
                child=wait_stopped(p,b'P');prefix=b'P'
                if label=='verifier-armed':
                    os.kill(child,signal.SIGCONT);ok('same verifier armed',wait_stopped(p,b'A')==child);prefix+=b'A'
                child_ms=(time.monotonic()-begin)*1000
                ok('verifier stopped and lock held',locked(root) and 'State:\tT' in status(child))
                finish(125,VERIFY,(9800,12000))
                if label=='lock-verifier':ok('verifier got less than 8s',rows[-1][2]-child_ms<8000)
            elif label=='verifier-target':
                start(probe=R/'lifecycle-probe')
                child=wait_stopped(p,b'P')
                os.kill(child,signal.SIGCONT);ok('same verifier armed',wait_stopped(p,b'A')==child)
                sleep_until(begin+3);verifier=child;os.kill(child,signal.SIGCONT)
                child=wait_stopped(p,b'P');ok('verifier reaped before launcher',child!=verifier and gone(verifier))
                os.kill(child,signal.SIGCONT);ok('same launcher armed',wait_stopped(p,b'A')==child)
                os.kill(child,signal.SIGCONT);observe()
                ok('verifier consumed operation budget',child_ms>=2900)
                finish(126,TIMEOUT,(9800,12000))
                ok('target got less than 8s after verifier',rows[-1][2]-child_ms<8000)
            elif label=='postseal-expired':
                start(probe=R/'launch-probe');pid,st=os.waitpid(p.pid,os.WUNTRACED)
                ok('postseal coordinator stopped',pid==p.pid and os.WIFSTOPPED(st))
                ok('postseal lock held',locked(root));p.stdin.write(r2);p.stdin.flush();p.stdin.close();p.stdin=None
                sleep_until(begin+10.25);p.send_signal(signal.SIGCONT)
                finish(126,TIMEOUT,(10250,12500))
            elif label=='ready-after-deadline':
                start();observe();stop_parent()
                p.stdin.write(r2);p.stdin.flush();p.stdin.close();p.stdin=None
                lim=time.monotonic()+3
                while time.monotonic()<lim and (j.read_bytes()!=after or 'State:\tZ' not in status(child)):time.sleep(.005)
                ok('target committed and exited while parent stopped',j.read_bytes()==after and 'State:\tZ' in status(child));committed=True
                sleep_until(begin+10.25);p.send_signal(signal.SIGCONT)
                finish(126,TIMEOUT,(10250,12500))
            else:raise AssertionError(label)
        finally:
            if fd is not None:os.close(fd)
            if p is not None:L['cleanup'](p,child)
def main():
    L['subreaper']()
    baseline='--baseline' in sys.argv
    cases=('baseline-lock','baseline-lock-target') if baseline else ('lock-timeout','lock-release','lock-stale','target-timeout','lock-target-timeout','target-success','verifier-pre','verifier-armed','lock-verifier','verifier-target','postseal-expired','ready-after-deadline')
    dest=Path(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1]!='--baseline' else R/'run/deadline-baseline.csv'
    for label in cases:
        run_case(label,baseline);print('PASS',label,round(rows[-1][2],3),flush=True)
        with dest.open('w',newline='') as f:
            w=csv.writer(f);w.writerow(('scenario','impl','wall_ms','lock_release_ms','child_observed_ms','status','committed'));w.writerows(rows)
    for k,v in counts.items():print(k,v)
    print('TOTAL',sum(counts.values()),'deadline assertions;',len(cases),'cases')
if __name__=='__main__':main()
