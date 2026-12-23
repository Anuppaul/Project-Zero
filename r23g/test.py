"""Independent activation lifecycle, mutation and process-death fixtures."""
import csv,errno,hashlib,json,os,resource,shutil,signal,statistics,subprocess,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
import activate as A
S=A.S
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r23d'))
from oracle import packet
P=packet()
COUNTS={}
def ok(label,condition):
    assert condition,label
    COUNTS[label]=COUNTS.get(label,0)+1
def stage(root):
    with tempfile.TemporaryFile() as f:
        f.write(P);f.seek(0)
        return S.stage(f.fileno(),root)
def state(g,c,p=None):return {'generation':g,'current':c,'previous':p}
def raw(root):
    p=root/A.STATE
    return p.read_bytes() if p.exists() else None
def deny(root,label,fn):
    before=raw(root)
    try:fn()
    except (S.Refusal,OSError,ValueError,RecursionError,subprocess.SubprocessError):
        ok(label,raw(root)==before)
    else:raise AssertionError(label+' accepted')
def cli(root,*args):
    return subprocess.run([sys.executable,R/'activate.py',root,*map(str,args)],capture_output=True,timeout=15)
def execute(root,*args):
    p=cli(root,*args)
    assert p.returncode==0 and not p.stderr,p.stderr
    return json.loads(p.stdout)
def death(root,phase,op,g,c=None):
    pid=os.fork()
    if not pid:
        try:
            def stop(point):
                if point==phase:os.kill(os.getpid(),signal.SIGKILL)
                if phase=='partial' and point=='created':
                    def partial(fd,data):
                        os.write(fd,data[:7]);os.kill(os.getpid(),signal.SIGKILL)
                    S.write_all=partial
            A.checkpoint=stop
            A.operate(root,op,g,c)
        except BaseException:os._exit(91)
        os._exit(92)
    _,status=os.waitpid(pid,0)
    ok('actual SIGKILL at checkpoint',os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGKILL)
def run():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);a,b=stage(root),stage(root);x,y=a.name,b.name
        (root/'keep').write_bytes(b'sentinel')
        def op(*args):return A.operate(root,*args)
        def reset():
            for name in (A.STATE,A.PENDING):
                (root/name).unlink(missing_ok=True)
            assert op('activate',0,x)==state(1,x)
        ok('initial',execute(root,'status')==A.EMPTY)
        deny(root,'no rollback at initial',lambda:op('rollback',0))
        ok('first activation',execute(root,'activate',0,x)==state(1,x))
        ok('upgrade',execute(root,'activate',1,y)==state(2,y,x))
        deny(root,'stale activation',lambda:op('activate',1,x))
        deny(root,'same active',lambda:op('activate',2,y))
        ok('rollback',execute(root,'rollback',2)==state(3,x))
        deny(root,'no repeated rollback',lambda:op('rollback',3))
        deny(root,'stale rollback',lambda:op('rollback',2))
        for name in ('../'+y,'/tmp/'+y,'profile','',y.upper(),y+'/profile'):
            deny(root,'bad candidate name',lambda:op('activate',3,name))
        # All 33 file contents changed one at a time.
        for f in sorted(b.rglob('*')):
            if not f.is_file():continue
            data=f.read_bytes()
            f.write_bytes(bytes([data[0]^1])+data[1:] if data else b'X')
            try:deny(root,'mutated candidate file',lambda:op('activate',3,y))
            finally:f.write_bytes(data)
        for f in (b,b/'profile',b/'tools',b/'tools/verify-profile',next((b/'profile/bin').iterdir())):
            mode=f.stat().st_mode&0o777;f.chmod(0o777)
            try:deny(root,'candidate metadata',lambda:op('activate',3,y))
            finally:f.chmod(mode)
        for sub in (b,b/'profile',b/'tools'):
            (sub/'extra').write_bytes(b'x')
            try:deny(root,'extra candidate entry',lambda:op('activate',3,y))
            finally:(sub/'extra').unlink()
        tool=b/'tools/verify-profile';save=tool.with_name('saved')
        tool.rename(save);tool.symlink_to(save)
        try:deny(root,'symlink tool',lambda:op('activate',3,y))
        finally:tool.unlink();save.rename(tool)
        link=root/'link';os.link(tool,link)
        try:deny(root,'hardlinked tool',lambda:op('activate',3,y))
        finally:link.unlink()
        fake=root/('.pz-stage-'+'f'*32);fake.symlink_to(b)
        try:deny(root,'symlink stage',lambda:op('activate',3,fake.name))
        finally:fake.unlink()
        ok('valid after restoring mutations',op('activate',3,y)==state(4,y,x))
        f=a/'profile/profile.json';data=f.read_bytes();f.write_bytes(b'bad')
        try:deny(root,'corrupt rollback target',lambda:op('rollback',4))
        finally:f.write_bytes(data)
        f=b/'profile/profile.json';data=f.read_bytes();f.write_bytes(b'bad')
        try:
            deny(root,'corrupt current status',lambda:op('status'))
            ok('rollback damaged current',op('rollback',4)==state(5,x))
        finally:f.write_bytes(data)
        active=root/A.STATE; good=active.read_bytes()
        for data in (b'',b'{}',b'[]',b' '*513,b'\xff',good[:-1],good+b'\n',
                     A.encode(state(True,x)),A.encode(state(-1,x)),A.encode(state(2,x,x)),
                     A.encode(state(1,x,y)),A.encode(state(2,'../x')),A.encode(state(1<<63,x)),
                     good.replace(b'"generation":5',b'"generation":5,"generation":5')):
            active.write_bytes(data)
            deny(root,'malformed state',lambda:op('recover'))
            active.write_bytes(good)
        active.chmod(0o644)
        try:deny(root,'bad state mode',lambda:op('status'))
        finally:active.chmod(0o600)
        active.rename(root/'saved-state');active.symlink_to(root/'saved-state')
        try:
            p=cli(root,'status')
            ok('state symlink refused',p.returncode!=0 and not p.stdout)
        finally:active.unlink();(root/'saved-state').rename(active)
        pending=root/A.PENDING;pending.symlink_to(root/'keep')
        try:deny(root,'suspicious pending',lambda:op('activate',5,y))
        finally:pending.unlink()
        root.chmod(0o755)
        try:deny(root,'insecure parent',lambda:op('status'))
        finally:root.chmod(0o700)
        for which in ('activate','rollback','first'):
            for phase in ('created','partial','written','file-synced','renamed','directory-synced'):
                reset()
                if which=='rollback':
                    op('activate',1,y);before=state(2,y,x);after=state(3,x);args=('rollback',2)
                elif which=='first':
                    active.unlink();before=A.EMPTY;after=state(1,x);args=('activate',0,x)
                else:before=state(1,x);after=state(2,y,x);args=('activate',1,y)
                death(root,phase,*args)
                want=after if phase in ('renamed','directory-synced') else before
                ok('process death exact committed state',op('status')==want)
                ok('pending phase correct',pending.exists()==(phase not in ('renamed','directory-synced')))
                ok('recover ignores pending',op('recover')==want and not pending.exists())
                ok('all stages retained',a.is_dir() and b.is_dir() and (root/'keep').read_bytes()==b'sentinel')
        for phase in ('created','written','file-synced','renamed','directory-synced'):
            reset()
            def fail(point):
                if point==phase:raise OSError(errno.EIO,'injected')
            with patch.object(A,'checkpoint',fail):
                try:op('activate',1,y)
                except OSError:ok('catchable injected failure',True)
                else:raise AssertionError('fault did not fire')
            want=state(2,y,x) if phase in ('renamed','directory-synced') else state(1,x)
            ok('catchable failure recovery',op('recover')==want and not pending.exists())
        reset()
        with patch.object(A.os,'fsync',side_effect=OSError(errno.EIO,'file fsync')):
            deny(root,'file fsync failure',lambda:op('activate',1,y))
        ok('file fsync recovery',op('recover')==state(1,x))
        with patch.object(A.os,'replace',side_effect=OSError(errno.EIO,'rename')):
            deny(root,'rename failure',lambda:op('activate',1,y))
        ok('rename recovery',op('recover')==state(1,x))
        sync=os.fsync; calls=0
        def fail_dir(fd):
            nonlocal calls
            calls+=1
            if calls==2:raise OSError(errno.EIO,'directory fsync')
            return sync(fd)
        with patch.object(A.os,'fsync',fail_dir):
            try:op('activate',1,y)
            except OSError:ok('directory sync uncertainty',True)
            else:raise AssertionError('directory sync failure absent')
        ok('postrename failure committed',op('recover')==state(2,y,x))
        for i in range(12):
            reset()
            cmd=[sys.executable,R/'activate.py',root,'activate','1',y]
            ps=[subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(2)]
            outs=[p.communicate(timeout=15) for p in ps]
            ok('serialized generation competition',sorted(p.returncode for p in ps)==[0,1])
            ok('one exact acknowledgement',sum(o[0]==A.encode(state(2,y,x)) and not o[1] for o in outs)==1)
            ok('race exact committed pointer',op('status')==state(2,y,x))
        ok('no leftover pending or deleted stages',set(p.name for p in root.iterdir())=={x,y,A.STATE,'keep'})
        ok('final previous stage verified',op('rollback',2)==state(3,x))
    for k,v in COUNTS.items():print(k,v)
    print('TOTAL',sum(COUNTS.values()),'activation assertions')

def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN);return (r.ru_utime+r.ru_stime)*1000
def measure(root,activate):
    c=cpu();t=time.perf_counter_ns()
    p=subprocess.run([sys.executable,R.parent/'r23f/stage.py',root],input=P,capture_output=True,timeout=15)
    assert p.returncode==0 and not p.stderr
    path=Path(p.stdout.decode().strip())
    if activate:assert execute(root,'activate',0,path.name)==state(1,path.name)
    result=(time.perf_counter_ns()-t)/1e6,cpu()-c
    (root/A.STATE).unlink(missing_ok=True);shutil.rmtree(path)
    return result
def bench():
    with tempfile.TemporaryDirectory() as td,(R/'run/benchmark.csv').open('w',newline='') as f:
        root=Path(td);w=csv.writer(f);w.writerow(('repeat','pair','order','F_wall_ms','G_wall_ms','F_cpu_ms','G_cpu_ms'))
        for rep in range(2):
            rows=[]
            for i in range(30):
                order=('F','G') if i%2==0 else ('G','F')
                v={k:measure(root,k=='G') for k in order}
                row=tuple(v[k][j] for j in range(2) for k in ('F','G'))
                rows.append(row);w.writerow((rep+1,i+1,'/'.join(order),*row))
            print('repeat',rep+1,'F/G wall then CPU medians ms',*[round(statistics.median(x),3) for x in zip(*rows)])
if __name__=='__main__':
    if sys.argv[1:]==['bench']:bench()
    else:run()
