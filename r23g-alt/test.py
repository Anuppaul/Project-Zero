"""External test and measurement harness for laboratory lifecycle orchestration."""
import csv
import errno
import hashlib
import importlib.util
import os
from pathlib import Path
import select
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter
from unittest.mock import patch

import lifecycle as L

R = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('parent_f_test', R.parent/'r23f/test.py')
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)
counts = Counter()


def ok(label, condition):
    assert condition, label
    counts[label] += 1


def staged(p):
    return F.stage(F.P, p).name


def run(p, cmd, target=None):
    return L.operate(p, cmd, target)


def record(p):
    q = p/L.ACTIVE
    return q.read_bytes() if q.exists() else None


def inventory(p):
    return {x.name for x in p.iterdir() if L.name_ok(x.name)}


def refuse(label, fn, p):
    before = record(p)
    stages = inventory(p)
    try:
        fn()
    except (L.Refusal, OSError, subprocess.SubprocessError, ValueError):
        ok(label, record(p)==before and inventory(p)==stages)
    else:
        raise AssertionError(label + ' accepted')


def fresh():
    td = tempfile.TemporaryDirectory()
    p = Path(td.name)
    (p/'sentinel').write_bytes(b'untouched')
    return td,p


def lifecycle_tests():
    td,p = fresh()
    with td:
        a,b,c = (staged(p) for _ in range(3))
        names = {a,b,c}
        ok('inactive status', run(p,'status') is None)
        refuse('rollback without previous', lambda:run(p,'rollback'), p)
        mask = os.umask(0o777)
        try:
            ok('initial activation', run(p,'activate',a)==(a,None))
        finally:
            os.umask(mask)
        ok('exact state initial', record(p)==L.encode((a,None)) and (p/L.ACTIVE).stat().st_mode&0o777==0o600)
        refuse('same stage refused', lambda:run(p,'activate',a), p)
        for bad in ('../'+a, str(p/a), a+'/', '.pz-stage-'+'A'*32, '.', '', 'x'*200):
            refuse('bad stage identifiers',lambda bad=bad:run(p,'activate',bad),p)
        refuse('missing stage refused',lambda:run(p,'activate','.pz-stage-'+'0'*32),p)
        ok('update',run(p,'activate',b)==(b,a))
        ok('rollback',run(p,'rollback')==(a,b))
        ok('reverse rollback',run(p,'rollback')==(b,a))
        ok('status',run(p,'status')==(b,a))
        # Every profile and tools regular file altered independently.
        files = sorted(x for x in (p/c).rglob('*') if x.is_file())
        ok('exact 33 mutation fixtures',len(files)==33)
        for q in files:
            data=q.read_bytes()
            q.write_bytes(bytes([data[0]^1])+data[1:])
            refuse('staged file mutation refused',lambda:run(p,'activate',c),p)
            q.write_bytes(data)
        target=p/c/'profile'/'ABI.md'
        data=target.read_bytes()
        target.chmod(0o600)
        refuse('wrong file mode',lambda:run(p,'activate',c),p)
        target.chmod(0o644)
        target.unlink()
        refuse('missing file',lambda:run(p,'activate',c),p)
        target.write_bytes(data);target.chmod(0o644)
        # Symlink, hardlink and FIFO not accepted even if external bytes identical.
        for kind in ('symlink','hardlink','fifo'):
            target.unlink()
            if kind=='symlink':target.symlink_to(p/a/'profile'/'ABI.md')
            elif kind=='hardlink':os.link(p/a/'profile'/'ABI.md',target)
            else:os.mkfifo(target,0o644)
            refuse('special or linked profile file',lambda:run(p,'activate',c),p)
            target.unlink();target.write_bytes(data);target.chmod(0o644)
        for directory in (p/c,p/c/'profile',p/c/'tools',p/c/'profile'/'bin'):
            directory.chmod(0o755)
            refuse('wrong stage directory mode',lambda:run(p,'activate',c),p)
            directory.chmod(0o700)
            extra=directory/'extra';extra.write_bytes(b'x')
            refuse('extra stage namespace entry',lambda:run(p,'activate',c),p)
            extra.unlink()
        t=p/c/'tools'/'verify-profile';old=t.read_bytes();t.unlink()
        t.symlink_to(p/a/'tools'/'verify-profile')
        refuse('symlink verifier refused',lambda:run(p,'activate',c),p)
        t.unlink();t.write_bytes(old);t.chmod(0o755)
        t.unlink();os.link(p/a/'tools'/'verify-profile',t)
        refuse('hardlinked verifier refused',lambda:run(p,'activate',c),p)
        t.unlink();t.write_bytes(old);t.chmod(0o755)
        fake=p/('.pz-stage-'+'f'*32);fake.symlink_to(p/c,target_is_directory=True)
        refuse('symlink stage refused',lambda:run(p,'activate',fake.name),p);fake.unlink()
        # Active corruption blocks normal activate/status; valid previous can recover.
        broken=p/b/'profile'/'ABI.md';original=broken.read_bytes();broken.write_bytes(b'!')
        refuse('corrupt current blocks activate',lambda:run(p,'activate',c),p)
        refuse('corrupt current blocks status',lambda:run(p,'status'),p)
        ok('rollback recovers corrupt current',run(p,'rollback')==(a,b))
        refuse('rollback to corrupt previous denied',lambda:run(p,'rollback'),p)
        broken.write_bytes(original)
        ok('restored previous rollback',run(p,'rollback')==(b,a))
        ok('retained stage identities',inventory(p)==names and (p/'sentinel').read_bytes()==b'untouched')
        F.check_tree(p/b,True)
        ok('140 packaged smoke + native exchange',F.COUNTS['packaged smoke suite 140 assertions']==1 and F.COUNTS['staged sealed launcher integration']==1)
        # Invalid state syntax and metadata. Read independently, no pending creation.
        state=p/L.ACTIVE;good=state.read_bytes()
        for value in (b'',b'x'*129,good[:-1],good+b'\n',good.replace(b'PZACT001',b'PZACT000'),
                      L.encode((a,None)).replace(a.encode(),b'../escape'),b'\xff',good.replace(a.encode(),b.encode()),
                      b'PZACT001\n'+b.encode()+b'\n\n'):
            state.write_bytes(value)
            refuse('malformed state refused',lambda:run(p,'activate',c),p)
            ok('malformed state retained',state.read_bytes()==value and not (p/L.PENDING).exists())
        state.write_bytes(good)
        state.chmod(0o644);refuse('insecure state mode refused',lambda:run(p,'status'),p);state.chmod(0o600)
        q=p/'hard';os.link(state,q);refuse('hardlinked state refused',lambda:run(p,'status'),p);q.unlink()
        state.rename(q);state.symlink_to(q)
        refuse('symlink state refused',lambda:run(p,'status'),p);state.unlink();q.rename(state)
        # Lock contention is observable by an independent process.
        with L.locked(p):
            proc=subprocess.run([sys.executable,R/'lifecycle.py',p,'activate',c],capture_output=True,timeout=3)
            ok('concurrent lock refusal',(proc.returncode,proc.stdout)==(1,b'') and record(p)==good)
        ok('lock released',run(p,'status')==(b,a))
        lock=p/L.LOCK;lock.unlink();os.mkfifo(lock,0o600)
        refuse('FIFO lock refused',lambda:run(p,'status'),p);lock.unlink()
        lock.symlink_to(state)
        refuse('symlink lock refused',lambda:run(p,'status'),p);lock.unlink()
        pending=p/L.PENDING
        pending.symlink_to(state)
        refuse('malformed pending metadata refused',lambda:run(p,'recover'),p)
        ok('malformed pending retained',pending.is_symlink());pending.unlink()
        pending.write_bytes(b'partial');pending.chmod(0o600)
        refuse('pending blocks transition',lambda:run(p,'activate',c),p)
        ok('explicit recovery discards pending',run(p,'recover')==(b,a) and not pending.exists() and record(p)==good)
        ok('all stages still retained',inventory(p)==names)
        # A corrupt committed target with a stale pending file is NOT repaired
        # automatically: preserve the pending and report operator action required.
        pending.write_bytes(b'partial');pending.chmod(0o600)
        broken.write_bytes(b'!')
        refuse('recover refuses corrupt committed target',lambda:run(p,'recover'),p)
        ok('pending retained on corrupt active',pending.read_bytes()==b'partial')
        broken.write_bytes(original)
        ok('recovery after active repaired',run(p,'recover')==(b,a) and not pending.exists())
        # Independent fresh lock under restrictive umask.
        lock.unlink()
        mask=os.umask(0o777)
        try:ok('restrictive umask fresh lock',run(p,'status')==(b,a) and lock.stat().st_mode&0o777==0o600)
        finally:os.umask(mask)
        # Nonregular active descriptor is refused before read; use direct check
        # rather than test record() which deliberately expects a regular file.
        state.unlink();os.mkfifo(state,0o600)
        try:run(p,'status')
        except L.Refusal:ok('FIFO active refused without blocking',state.is_fifo())
        else:raise AssertionError('FIFO accepted')
        state.unlink();state.write_bytes(good);state.chmod(0o600)
        state.write_bytes(L.encode((b,'.pz-stage-'+'0'*32)))
        refuse('missing previous stage rollback refused',lambda:run(p,'rollback'),p)
        state.write_bytes(good)
        p.chmod(0o755)
        try:refuse('insecure parent refused',lambda:run(p,'status'),p)
        finally:p.chmod(0o700)


CHECKPOINTS=('before-pending','partial-pending','synced-pending','replaced','synced-parent')


def child():
    parent,command,target,point=sys.argv[2:]
    def checkpoint(label):
        if label==point:
            print(label,flush=True)
            os.kill(os.getpid(),signal.SIGSTOP)
    L.operate(parent,command,None if target=='-' else target,checkpoint)
    raise AssertionError('checkpoint did not stop')


def kill_tests():
    for command in ('initial','update','rollback'):
        for point in CHECKPOINTS:
            td,p=fresh()
            with td:
                a,b=(staged(p) for _ in range(2))
                if command!='initial':run(p,'activate',a)
                if command=='rollback':run(p,'activate',b)
                old = None if command=='initial' else (a,None) if command=='update' else (b,a)
                new = (a,None) if command=='initial' else (b,a) if command=='update' else (a,b)
                target = '-' if command=='rollback' else a if command=='initial' else b
                op='rollback' if command=='rollback' else 'activate'
                proc=subprocess.Popen([sys.executable,R/'test.py','child',p,op,target,point],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                try:
                    assert select.select([proc.stdout],[],[],10)[0], 'checkpoint timeout'
                    assert proc.stdout.readline().strip()==point.encode(), 'wrong checkpoint marker'
                    # Observe actual stopped child before sending SIGKILL.
                    end=time.monotonic()+5
                    while True:
                        pid,status=os.waitpid(proc.pid,os.WUNTRACED|os.WNOHANG)
                        if pid:break
                        assert time.monotonic()<end;time.sleep(.001)
                    assert os.WIFSTOPPED(status)
                    proc.kill()
                    ok('real SIGKILL checkpoint',proc.wait(timeout=5)==-signal.SIGKILL)
                finally:
                    if proc.poll() is None:proc.kill();proc.wait()
                    proc.stdout.close();proc.stderr.close()
                expected=new if point in ('replaced','synced-parent') else old
                expected_raw=L.encode(expected) if expected else None
                ok('old/new atomic pair after kill',record(p)==expected_raw)
                want_pending=point in ('partial-pending','synced-pending')
                ok('expected pending after kill',(p/L.PENDING).exists()==want_pending)
                if want_pending:
                    refuse('pending blocks after kill',lambda:run(p,'status'),p)
                ok('recovery returns committed pair',run(p,'recover')==expected)
                ok('recovery retains exact pair and stages',record(p)==expected_raw and not (p/L.PENDING).exists() and inventory(p)=={a,b})
                ok('post-recovery status',run(p,'status')==expected)
                print('KILL',command,point,'committed' if expected==new else 'prior','pending' if want_pending else 'no-pending')


def failure_tests():
    for point in CHECKPOINTS:
        td,p=fresh()
        with td:
            a,b=staged(p),staged(p);run(p,'activate',a)
            def fail(label):
                if label==point:raise OSError(errno.EIO,'test injected checkpoint exception')
            try:
                L.operate(p,'activate',b,fail)
            except OSError:
                ok('checkpoint exception returned failure',True)
            else:raise AssertionError('failure accepted')
            expected=(b,a) if point in ('replaced','synced-parent') else (a,None)
            ok('checkpoint exception coherent state',record(p)==L.encode(expected))
            ok('checkpoint exception recover',run(p,'recover')==expected)
    # Inject actual syscall wrapper failures before and after replace.
    for which in ('file-sync','pending-write','pending-sync','rename','post-rename-sync'):
        td,p=fresh()
        with td:
            a,b=staged(p),staged(p);run(p,'activate',a)
            real_sync=os.fsync;real_write=L.S.write_all;real_replace=os.replace
            changed=False
            def checkpoint(label):
                nonlocal changed
                if label=='replaced':changed=True
            def sync(fd):
                if which=='file-sync' or (which=='pending-sync' and os.readlink(f'/proc/self/fd/{fd}').endswith('/'+L.PENDING)) or (which=='post-rename-sync' and changed):
                    raise OSError(errno.EIO,'test sync failure')
                return real_sync(fd)
            def write(fd,data):
                if which=='pending-write':
                    os.write(fd,data[:1])
                    raise OSError(errno.ENOSPC,'test partial pending write')
                return real_write(fd,data)
            def replace(*args,**kwargs):
                if which=='rename':raise OSError(errno.EIO,'test replace failure')
                return real_replace(*args,**kwargs)
            # S.verify_profile itself calls S.write_all for its sealed memfd;
            # intercept only the pending write using its fd path.
            def scoped_write(fd,data):
                if os.readlink(f'/proc/self/fd/{fd}').endswith('/'+L.PENDING):
                    return write(fd,data)
                return real_write(fd,data)
            with patch.object(L.os,'fsync',sync),patch.object(L.S,'write_all',scoped_write),patch.object(L.os,'replace',replace):
                try:L.operate(p,'activate',b,checkpoint)
                except OSError:ok('injected syscall failure',True)
                else:raise AssertionError('injected failure accepted')
            expected=(b,a) if which=='post-rename-sync' else (a,None)
            ok('injected syscall coherent pair',record(p)==L.encode(expected))
            ok('injected syscall recovery',run(p,'recover')==expected and inventory(p)=={a,b})


def suite():
    before=len(os.listdir('/proc/self/fd'))
    lifecycle_tests()
    kill_tests()
    failure_tests()
    ok('no leaked descriptors',len(os.listdir('/proc/self/fd'))==before)
    for label,n in counts.items():print(label,n)
    print('TOTAL',sum(counts.values()),'lifecycle assertions; plus 140 packaged integration assertions')


def timed(p,cmd,target):
    t=time.perf_counter_ns()
    devnull=os.open('/dev/null',os.O_RDWR|os.O_CLOEXEC)
    try:
        # wait4 yields per-child usage, including waited descendants on Linux.
        pid=os.posix_spawn(sys.executable,[sys.executable,str(R/'lifecycle.py'),str(p),cmd,target],
                           os.environ.copy(),file_actions=[(os.POSIX_SPAWN_DUP2,devnull,1),(os.POSIX_SPAWN_DUP2,devnull,2)])
        _,status,ru=os.wait4(pid,0)
    finally:
        os.close(devnull)
    elapsed=(time.perf_counter_ns()-t)/1e6
    assert os.waitstatus_to_exitcode(status)==0,(cmd,status)
    return elapsed,ru.ru_utime*1000,ru.ru_stime*1000,ru.ru_maxrss


def bench():
    with (R/'run/benchmark.csv').open('w',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(('repeat','pair','order','verify_wall_ms','activate_wall_ms','verify_user_ms','activate_user_ms',
                         'verify_system_ms','activate_system_ms','verify_maxrss_kib','activate_maxrss_kib'))
        for repeat in (1,2):
            rows=[]
            for i in range(30):
                with tempfile.TemporaryDirectory() as x,tempfile.TemporaryDirectory() as y:
                    parents={'verify':Path(x),'activate':Path(y)}
                    names={cmd:staged(parent) for cmd,parent in parents.items()}
                    order=('verify','activate') if i%2==0 else ('activate','verify')
                    values={cmd:timed(parents[cmd],cmd,names[cmd]) for cmd in order}
                    assert record(parents['verify']) is None
                    assert record(parents['activate'])==L.encode((names['activate'],None))
                    row=[values[k][j] for j in range(4) for k in ('verify','activate')]
                    rows.append(row);writer.writerow((repeat,i+1,'/'.join(order),*row))
            print('repeat',repeat,'verify/activate wall,user,system,maxrss medians',*[round(statistics.median(z),3) for z in zip(*rows)])


if __name__=='__main__':
    if sys.argv[1:2]==['child']:child()
    elif sys.argv[1:]==['bench']:bench()
    else:suite()
