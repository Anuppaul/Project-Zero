"""External active-stage integration, independent native protocol fixtures."""
import csv,errno,fcntl,hashlib,json,os,resource,signal,statistics,struct,subprocess as sp,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'r23h'))
import launch as H
A=H.A;S=H.S
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r23d'))
from oracle import packet
sys.path.insert(0,str(R.parent/'r21c'))
from test import rec,image,query,LATEST
P=packet()
CAT=json.loads(P[256:10372])
DIGESTS={e['path']:e['sha256'] for e in CAT['entries']}
COUNTS={}
def ok(label,cond):
    assert cond,label
    COUNTS[label]=COUNTS.get(label,0)+1
def stage(root):
    with tempfile.TemporaryFile() as f:
        f.write(P);f.seek(0);return S.stage(f.fileno(),root)
def cmd(root,g,name,selector,*args):
    return [R/'launch-active',root,str(g),name,selector,*map(str,args)]
def run(root,g,name,selector,*args,data=b''):
    p=sp.run(cmd(root,g,name,selector,*args),input=data,capture_output=True,timeout=15)
    return p.returncode,p.stdout,p.stderr
def raw(root):
    p=root/A.STATE
    return p.read_bytes() if p.exists() else None
# J-B adds fixed coordinator-local diagnostics; immutable I/JA fixture remains upstream.
DIAGS={b'active launch refused: '+x+b'\n' for x in (
    b'invalid generation or stage',b'parent directory or lock',b'committed identity or state',
    b'unsupported selector or storage path',b'stage or tool integrity',b'profile verification',
    b'native launch coordination',b'usage')}
def deny(root,label,fn):
    before=raw(root)
    p=fn()
    ok(label,p.returncode==125 and not p.stdout and p.stderr in DIAGS and raw(root)==before)
def fnv(data):
    v=14695981039346656037
    for c in data:v=((v^c)*1099511628211)&((1<<64)-1)
    return v
def frame(data):return struct.pack('<Q',len(data))+data
def reply(data):return struct.pack('<QQ',len(data),fnv(data))+data
def target_pid(parent):
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
        if parent.poll() is not None:raise AssertionError('coordinator exited before target observation')
        for proc in Path('/proc').iterdir():
            if not proc.name.isdecimal():continue
            try:
                status=(proc/'status').read_text()
                if f'PPid:\t{parent.pid}\n' in status and 'memfd:pz-verified' in os.readlink(proc/'exe'):
                    return int(proc.name)
            except (FileNotFoundError,ProcessLookupError,PermissionError):pass
        time.sleep(.002)
    raise AssertionError('native sealed target not observed')
def run_suite():
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700)
        a,b=stage(root),stage(root);x,y=a.name,b.name
        data=t/'data';data.mkdir(mode=0o700)
        (root/'keep').write_bytes(b'sentinel')
        def op(*args):return A.operate(root,*args)
        def launch(g,n,sel,*args,inp=b''):
            return sp.run(cmd(root,g,n,sel,*args),input=inp,capture_output=True,timeout=15)
        def ret(g,n,sel,*args,inp=b''):
            p=launch(g,n,sel,*args,inp=inp);return p.returncode,p.stdout,p.stderr
        deny(root,'no active state',lambda:launch(0,x,'store-check',data))
        op('activate',0,x)
        pending=root/A.PENDING;pending.write_bytes(b'ignored');pending.chmod(0o600)
        def storage(app,inp=b'',status=0,expected=b''):
            ok('native storage exact status/output',run(root,1,x,'store-'+app,data,data=inp)==(status,expected,b''))
        for app in ('check','recover','snapshot'):storage(app,status=4)
        storage('get',query(LATEST,1),4)
        r1=rec(1,{1:b'one',2:b'two',3:b''});r2=rec(2,{1:b'new',2:None,4:bytes(range(240))})
        for i,r in enumerate((r1,r2),1):
            storage('commit',r);storage('check');storage('snapshot',expected=image([r1,r2][:i]))
            ok('persistent journal byte identity',(data/'versions.pzt').read_bytes()==image([r1,r2][:i]))
        for g,k,v in ((1,1,b'one'),(1,2,b'two'),(1,3,b''),(2,1,b'new'),(LATEST,4,bytes(range(240)))):
            storage('get',query(g,k),expected=v)
        for g,k in ((2,2),(3,1),(LATEST,99)):storage('get',query(g,k),4)
        storage('get',b'x',1);storage('commit',r2,5)
        (data/'.pz-txn-pending').write_bytes(b'torn')
        storage('recover')
        ok('target pending removed',(data/'.pz-txn-pending').exists()==False)
        for v in ('1.0','1.1'):
            for mode in ((),('a',),('b',),('f',)):
                for payload in (b'',b'payload',bytes(range(256))*16):
                    ok('native local exchange exact status/output',run(root,1,x,'local-exchange',v,*mode,data=frame(payload))==(0,reply(payload),b''))
        p=run(root,1,x,'local-exchange','1.0',data=b'x')
        ok('native invalid input propagated',p[0] not in (0,124,125,126) and not p[1])
        ok('consumer preserves manager pending',pending.read_bytes()==b'ignored')
        for gen,name in ((0,x),(2,x),(1,y),(1,'../'+x),(True,x),('9223372036854775808',x)):
            deny(root,'identity conflict',lambda:launch(gen,name,'store-check',data))
        for sel,args in (('unknown',[data]),('../store-check',[data]),('store-check',['relative']),
                          ('store-check',[a]),('store-check',[root]),('store-check',[t]),
                          ('store-check',[data,'extra']),('local-exchange',['1.2']),
                          ('local-exchange',['1.0','unknown']),('local-exchange',['/tmp/package'])):
            deny(root,'selector/path denied',lambda:launch(1,x,sel,*args))
        sym=t/'data-link';sym.symlink_to(data)
        try:deny(root,'storage symlink refused (narrower CLI)',lambda:launch(1,x,'store-check',sym))
        finally:sym.unlink()
        sym=t/'parent-link';sym.symlink_to(root)
        try:
            p=sp.run(cmd(sym,1,x,'store-check',data),capture_output=True,timeout=15)
            ok('parent symlink refused',p.returncode==125 and not p.stdout)
        finally:sym.unlink()
        active=root/A.STATE;good=active.read_bytes()
        for invalid in (b'',b'{}',good+b'\n',A.encode({'generation':1,'current':x,'previous':x}),A.encode({'generation':1,'current':x,'previous':y}),good.replace(b'1,',b'01,'),good.replace(b'null',b'false'),good.replace(b'null',b'""'),b' '*513):
            active.write_bytes(invalid)
            try:deny(root,'bad committed pointer',lambda:launch(1,x,'store-check',data))
            finally:active.write_bytes(good)
        for f in sorted(a.rglob('*')):
            if not f.is_file():continue
            orig=f.read_bytes();f.write_bytes(bytes([orig[0]^1])+orig[1:] if orig else b'X')
            try:deny(root,'all stage file mutations denied',lambda:launch(1,x,'store-check',data))
            finally:f.write_bytes(orig)
        for f in (a,a/'tools',a/'profile',a/'tools/launch-static',a/'profile/bin/store-check'):
            mode=f.stat().st_mode&0o777;f.chmod(0o777)
            try:deny(root,'mode mismatch',lambda:launch(1,x,'store-check',data))
            finally:f.chmod(mode)
        for d in (a,a/'profile',a/'tools'):
            f=d/'extra';f.write_bytes(b'x')
            try:deny(root,'extra stage entry',lambda:launch(1,x,'store-check',data))
            finally:f.unlink()
        f=a/'tools/launch-static';hold=f.with_name('original')
        f.rename(hold);f.symlink_to(hold)
        try:deny(root,'symlink launcher',lambda:launch(1,x,'store-check',data))
        finally:f.unlink();hold.rename(f)
        link=t/'hardlink';os.link(f,link)
        try:deny(root,'hardlinked launcher',lambda:launch(1,x,'store-check',data))
        finally:link.unlink()
        # State metadata and unrelated file semantics.
        active.chmod(0o644)
        try:deny(root,'wrong state mode',lambda:launch(1,x,'store-check',data))
        finally:active.chmod(0o600)
        hold=t/'state-copy';active.rename(hold);active.symlink_to(hold)
        try:
            p=launch(1,x,'store-check',data)
            ok('state symlink denied',p.returncode==125 and not p.stdout)
        finally:active.unlink();hold.rename(active)
        os.mkfifo(active.with_name('fifo'))
        # Refuse special file before any read.
        active.rename(hold);active.with_name('fifo').rename(active)
        try:
            p=launch(1,x,'store-check',data);ok('state FIFO denied',p.returncode==125)
        finally:active.unlink();hold.rename(active)
        # Probe pauses after verified profile and sealed tool; inspect exact live launcher, mutate source.
        def probe(kind):
            f=a/'tools/launch-static' if kind=='launcher' else a/'profile/bin/store-check'
            orig=f.read_bytes()
            p=sp.Popen([R/'launch-probe',root,'1',x,'store-check',data],
                       stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
            try:
                limit=time.monotonic()+5
                while time.monotonic()<limit:
                    pid,st=os.waitpid(p.pid,os.WNOHANG|os.WUNTRACED)
                    if pid:
                        assert os.WIFSTOPPED(st) and os.WSTOPSIG(st)==signal.SIGSTOP
                        break
                    time.sleep(.002)
                else:raise AssertionError('probe stop not reached')
                matches=[fd for fd in Path(f'/proc/{p.pid}/fd').iterdir() if 'memfd:pz-active-tool' in os.readlink(fd)]
                ok('one live launcher snapshot',len(matches)==1)
                fd=os.open(matches[0],os.O_RDONLY)
                try:
                    ok('launcher exact seals and mode',fcntl.fcntl(fd,1034)==63 and os.fstat(fd).st_mode&0o7777==0o500)
                    ok('launcher exact embedded digest',hashlib.sha256(os.pread(fd,4096,0)).hexdigest()==S.PINS[3][1])
                    try:os.fchmod(fd,0o400)
                    except OSError as e:ok('launcher sealed mode mutation denied',e.errno==errno.EPERM)
                    else:raise AssertionError('mode altered')
                finally:os.close(fd)
                f.write_bytes(b'X'*len(orig))
                p.send_signal(signal.SIGCONT);out,err=p.communicate(timeout=5)
                ok('postseal source substitution result',(p.returncode,out,err)==(0 if kind=='launcher' else 125,b'',b''))
            finally:
                f.write_bytes(orig)
                if p.poll() is None:p.kill();p.wait()
        probe('launcher');probe('target')
        # Actual target timed out by native poll, reaped before return; pointer unchanged.
        p=sp.Popen(cmd(root,1,x,'store-commit',data),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
        try:
            pid=target_pid(p);start=time.monotonic()
            p.wait(timeout=12);out,err=p.communicate()
            elapsed=time.monotonic()-start
            ok('native timeout status/reap',(p.returncode,out,err)==(126,b'',b'active launch refused: target timed out; effects may be committed\n') and not Path(f'/proc/{pid}').exists())
            ok('native timeout bounded observed',8.0<=elapsed<=12.0)
            ok('timeout pointer unchanged',raw(root)==good)
        finally:
            if p.poll() is None:p.kill();p.wait()
        def observe(gen,name,selected,compete=False):
            d=t/f'live-{gen}';d.mkdir(mode=0o700)
            extra=os.open('/dev/null',os.O_RDONLY)
            p=sp.Popen(cmd(root,gen,name,'store-commit',d),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,
                       pass_fds=(extra,),env={**os.environ,'PZ_DUMMY':'not-a-secret'})
            writers=[]
            try:
                pid=target_pid(p)
                ok('actual native target selected cwd',Path(os.readlink(f'/proc/{pid}/cwd'))==selected)
                ok('actual target sealed executable exact digest',hashlib.sha256(Path(f'/proc/{pid}/exe').read_bytes()).hexdigest()==DIGESTS['bin/store-commit'])
                ok('actual target empty environment',Path(f'/proc/{pid}/environ').read_bytes()==b'')
                ok('actual target no-new-privs','NoNewPrivs:\t1' in Path(f'/proc/{pid}/status').read_text())
                ok('extra descriptor closed by target',not Path(f'/proc/{pid}/fd/{extra}').exists() or os.readlink(f'/proc/{pid}/fd/{extra}')!='/dev/null')
                if compete:
                    for _ in range(2):
                        writers.append(sp.Popen([sys.executable,R.parent/'r23g/activate.py',root,'activate',str(gen),y],stdout=sp.PIPE,stderr=sp.PIPE))
                    _,fd=S.parent_fd(root)
                    try:
                        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                        except BlockingIOError:ok('exclusive manager lock denied while live',True)
                        else:raise AssertionError('reader lock absent')
                    finally:os.close(fd)
                    time.sleep(.15)
                    ok('competing writers blocked',all(w.poll() is None for w in writers))
                    ok('pointer unchanged while target alive',raw(root)==good)
                out,err=p.communicate(r1,timeout=5)
                ok('native target completion',(p.returncode,out,err)==(0,b'',b''))
                ok('live target persistent journal',(d/'versions.pzt').read_bytes()==image([r1]))
                if compete:
                    outs=[w.communicate(timeout=5) for w in writers]
                    ok('one writer commits after reader exits',sorted(w.returncode for w in writers)==[0,1])
                    ok('writer exact acknowledgement',sum(o[0]==A.encode({'generation':2,'current':y,'previous':x}) and not o[1] for o in outs)==1)
            finally:
                os.close(extra)
                for proc in [p,*writers]:
                    if proc.poll() is None:proc.kill();proc.wait()
        observe(1,x,a,True)
        ok('active update selected',op('status')=={'generation':2,'current':y,'previous':x})
        deny(root,'stale launch after update',lambda:launch(1,x,'store-check',data))
        observe(2,y,b)
        ok('rollback selected original',op('rollback',2)=={'generation':3,'current':x,'previous':None})
        deny(root,'stale launch after rollback',lambda:launch(2,y,'store-check',data))
        observe(3,x,a)
        ok('manager state exact after all launches',op('status')=={'generation':3,'current':x,'previous':None})
        ok('both stage trees and unrelated sentinel preserved',set(p.name for p in root.iterdir())=={x,y,A.STATE,'keep'} and (root/'keep').read_bytes()==b'sentinel')
    for k,v in COUNTS.items():print(k,v)
    print('TOTAL',sum(COUNTS.values()),'native active-launch assertions')
def measure(command):
    # wait4 captures CPU and peak RSS of the coordinator process + waited children per Linux semantics.
    start=time.perf_counter_ns()
    actions=[(os.POSIX_SPAWN_OPEN,n,'/dev/null',os.O_RDWR,0) for n in range(3)]
    pid=os.posix_spawn(os.fspath(command[0]),list(map(os.fspath,command)),{},file_actions=actions)
    _,status,u=os.wait4(pid,0)
    assert os.WIFEXITED(status) and os.WEXITSTATUS(status)==0,status
    return (time.perf_counter_ns()-start)/1e6,(u.ru_utime+u.ru_stime)*1000,u.ru_maxrss
def bench():
    with tempfile.TemporaryDirectory() as td,(R/'run/benchmark.csv').open('w',newline='') as f:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700);a=stage(root);A.operate(root,'activate',0,a.name)
        d=t/'data';d.mkdir(mode=0o700);(d/'versions.pzt').write_bytes(image([rec(1,{1:b'one'})]));(d/'versions.pzt').chmod(0o600)
        commands={'H':[sys.executable,R.parent/'r23h/launch.py',root,'1',a.name,'store-check',d],'I':cmd(root,1,a.name,'store-check',d)}
        w=csv.writer(f);w.writerow(('repeat','pair','order','H_wall_ms','I_wall_ms','H_cpu_ms','I_cpu_ms','H_maxrss_kib','I_maxrss_kib'))
        for rep in range(2):
            rows=[]
            for i in range(30):
                order=('H','I') if i%2==0 else ('I','H')
                vals={k:measure(commands[k]) for k in order}
                row=tuple(vals[k][j] for j in range(3) for k in ('H','I'));rows.append(row);w.writerow((rep+1,i+1,'/'.join(order),*row))
            print('repeat',rep+1,'H/I wall CPU maxRSS medians',*[round(statistics.median(x),3) for x in zip(*rows)])
if __name__=='__main__':
    if sys.argv[1:]==['bench']:bench()
    else:run_suite()
