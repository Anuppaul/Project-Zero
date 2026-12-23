"""External process-death fixture. All child processes/data are disposable."""
import csv,ctypes,fcntl,os,runpy,select,signal,subprocess as sp,sys,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parent; T=runpy.run_path(str(R.parent/'r23i/test.py'))
A,S,stage,rec,image,target_pid=(T[x] for x in ('A','S','stage','rec','image','target_pid'))
counts={}
rows=[]
def ok(label,condition=True):
    assert condition,label
    counts[label]=counts.get(label,0)+1
def subreaper():
    lib=ctypes.CDLL(None,use_errno=True)
    if lib.prctl(36,1,0,0,0)!=0:raise OSError(ctypes.get_errno(),'PR_SET_CHILD_SUBREAPER')
def status(pid):
    try:return Path(f'/proc/{pid}/status').read_text()
    except FileNotFoundError:return ''
def reap(pid,timeout=4):
    limit=time.monotonic()+timeout
    while time.monotonic()<limit:
        got,st=os.waitpid(pid,os.WNOHANG)
        if got:return st
        time.sleep(.002)
    raise AssertionError(f'adopted child failed to terminate before deadline')
def wait_stopped(parent,marker):
    assert select.select([parent.stderr],[],[],4)[0], 'probe marker timeout'
    assert os.read(parent.stderr.fileno(),1)==marker,'unexpected marker'
    limit=time.monotonic()+4
    while time.monotonic()<limit:
        for path in Path('/proc').iterdir():
            if path.name.isdecimal():
                st=status(int(path.name))
                if f'PPid:\t{parent.pid}\n' in st and 'State:\tT' in st:
                    return int(path.name)
        time.sleep(.002)
    raise AssertionError('stopped child not observed')
def locked(root):
    _,fd=S.parent_fd(root)
    try:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return True
        return False
    finally:os.close(fd)
def cleanup(p,child):
    if p.poll() is None:p.kill();p.wait(timeout=4)
    if child is not None:
        st=status(child)
        if f'PPid:\t{os.getpid()}\n' in st:
            try:os.kill(child,signal.SIGKILL)
            except ProcessLookupError:pass
            try:reap(child)
            except ChildProcessError:pass
    for fd in (p.stdin,p.stdout,p.stderr):
        if fd is not None and not fd.closed:fd.close()
def fixture():
    subreaper()
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700);a=stage(root)
        A.operate(root,'activate',0,a.name);pointer=(root/A.STATE).read_bytes()
        r1=rec(1,{1:b'prior'});r2=rec(2,{1:b'next'})
        before=image([r1]);after=image([r1,r2])
        def data(name):
            d=t/name;d.mkdir(mode=0o700);(d/'versions.pzt').write_bytes(before);(d/'versions.pzt').chmod(0o600);return d
        def check_state(d,expected=before):
            ok('exact journal', (d/'versions.pzt').read_bytes()==expected)
            ok('no torn pending journal',not (d/'.pz-txn-pending').exists())
            ok('manager pointer unchanged',(root/A.STATE).read_bytes()==pointer)
        def start(d,impl='J',probe=False,inherit=False):
            head={'H':[sys.executable,R.parent/'r23h/launch.py'],'I':[R.parent/'r23i/launch-active'],'J':[R/('lifecycle-probe' if probe else 'launch-active')]}[impl]
            def ignored():
                for s in (signal.SIGINT,signal.SIGTERM):signal.signal(s,signal.SIG_IGN)
                signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGINT,signal.SIGTERM})
            return sp.Popen([*head,root,'1',a.name,'store-commit',d],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,
                            preexec_fn=ignored if inherit else None)
        # Negative baselines: H and I direct target survives SIGKILL and can commit after lock loss.
        for impl in ('H','I'):
            for rep in range(3):
                d=data(f'baseline-{impl}-{rep}');p=start(d,impl);child=None
                try:
                    child=target_pid(p);ok('baseline lock held',locked(root))
                    p.kill();ok('baseline parent killed',p.wait(timeout=4)==-signal.SIGKILL)
                    ok('baseline target remains alive',f'PPid:\t{os.getpid()}\n' in status(child) and 'memfd:pz-verified' in os.readlink(f'/proc/{child}/exe'))
                    ok('baseline lock released while target alive',not locked(root))
                    start_ns=time.perf_counter_ns()
                    p.stdin.write(r2);p.stdin.flush();p.stdin.close()
                    st=reap(child);child=None
                    rows.append(('baseline-orphan-commit',impl,rep+1,'SIGKILL',False,st,(time.perf_counter_ns()-start_ns)/1e6))
                    ok('baseline orphan actually committed',os.WIFEXITED(st) and os.WEXITSTATUS(st)==0)
                    check_state(d,after)
                finally:cleanup(p,child)
        # Production target killed on coordinator death, including ignored/blocked inherited INT/TERM.
        for sig in (signal.SIGKILL,signal.SIGTERM,signal.SIGINT):
            for rep in range(4):
                inherit=sig!=signal.SIGKILL and rep%2==1
                d=data(f'death-{sig}-{rep}');p=start(d,inherit=inherit);child=None
                try:
                    child=target_pid(p);ok('production lock held',locked(root))
                    if inherit:
                        st=status(p.pid)
                        mask=(1<<(signal.SIGINT-1))|(1<<(signal.SIGTERM-1))
                        fields=dict(line.split(':',1) for line in st.splitlines() if ':' in line)
                        ok('inherited ignored/blocked reset',not (int(fields['SigIgn'].strip(),16)&mask) and not (int(fields['SigBlk'].strip(),16)&mask))
                    start_ns=time.perf_counter_ns()
                    p.send_signal(sig);ok('production coordinator signal exit',p.wait(timeout=4)==-sig)
                    st=reap(child);child=None
                    rows.append(('production-parent-death','J',rep+1,sig.name,inherit,st,(time.perf_counter_ns()-start_ns)/1e6))
                    ok('direct target killed by parent death',os.WIFSIGNALED(st) and os.WTERMSIG(st)==signal.SIGKILL)
                    ok('lock released after target death',not locked(root))
                    check_state(d)
                finally:cleanup(p,child)
        # Child signals propagate to still-alive coordinator; no timeout misclassification.
        for sig in (signal.SIGKILL,signal.SIGTERM,signal.SIGINT):
            d=data(f'child-signal-{sig}');p=start(d);child=None
            try:
                child=target_pid(p);start_ns=time.perf_counter_ns();os.kill(child,sig)
                ok('target signal status propagated',p.wait(timeout=4)==128+sig)
                rows.append(('direct-target-signal','J',1,sig.name,False,p.returncode,(time.perf_counter_ns()-start_ns)/1e6))
                ok('target reaped by coordinator',not status(child));child=None
                ok('lock released after child signal',not locked(root));check_state(d)
            finally:cleanup(p,child)
        # Test-only pre-/post-arm stops at verifier and launcher fork.
        for phase in ('verifier-pre','verifier-armed','launcher-pre','launcher-armed'):
            for rep in range(3):
                d=data(f'probe-{phase}-{rep}');p=start(d,probe=True);child=None
                try:
                    pre=wait_stopped(p,b'P');child=pre
                    if phase.startswith('launcher'):
                        os.kill(pre,signal.SIGCONT)
                        v=wait_stopped(p,b'A');assert v==pre
                        os.kill(v,signal.SIGCONT)
                        child=wait_stopped(p,b'P');assert child!=pre
                    if phase.endswith('armed'):
                        os.kill(child,signal.SIGCONT)
                        q=wait_stopped(p,b'A');assert q==child
                    ok('probe lock held',locked(root))
                    start_ns=time.perf_counter_ns()
                    p.kill();ok('probe coordinator killed',p.wait(timeout=4)==-signal.SIGKILL)
                    if phase.endswith('pre'):
                        ok('prearm stopped orphan holds inherited lock',locked(root) and f'PPid:\t{os.getpid()}\n' in status(child))
                        os.kill(child,signal.SIGCONT);st=reap(child);child=None
                        ok('prearm parent identity mismatch refused before exec',os.WIFEXITED(st) and os.WEXITSTATUS(st)==125)
                    else:
                        st=reap(child);child=None
                        ok('armed stopped child killed',os.WIFSIGNALED(st) and os.WTERMSIG(st)==signal.SIGKILL)
                    rows.append((phase,'J',rep+1,'SIGKILL',False,st,(time.perf_counter_ns()-start_ns)/1e6))
                    ok('probe lock released',not locked(root));check_state(d)
                finally:cleanup(p,child)
        ok('final canonical committed state',A.operate(root,'status')=={'generation':1,'current':a.name,'previous':None})
    for k,v in counts.items():print(k,v)
    print('TOTAL',sum(counts.values()),'lifecycle assertions')
    if len(sys.argv)>1:
        with Path(sys.argv[1]).open('w',newline='') as f:
            w=csv.writer(f);w.writerow(('scenario','implementation','trial','signal','inherited_ignored_blocked','wait_status_or_coordinator_exit','observed_interval_ms'));w.writerows(rows)
if __name__=='__main__':fixture()
