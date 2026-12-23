"""Independent PZRF oracle, CLI, concurrency and live process crash checks."""
import ctypes as C, errno, os, random, signal, subprocess as sp, sys, tempfile, threading, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('r21_oracle',root.parent/'r21/test.py')
oracle=module_from_spec(spec);spec.loader.exec_module(oracle)
encode=oracle.encode
def run(app,d,data=b''):
    return sp.run([root/app,d],input=data,capture_output=True,timeout=10)
def check(app,d,data=b'',out=b'',status=0):
    p=run(app,d,data)
    assert (p.returncode,p.stdout,p.stderr)==(status,out,b''),(app,p)
def state(d,expected):
    d=Path(d)
    if expected is None:
        assert not (d/'current.pzrf').exists()
        check('check',d,status=4);check('get',d,status=4)
    else:
        assert (d/'current.pzrf').read_bytes()==encode(expected)
        check('check',d);check('get',d,out=expected)
def functional():
    rng=random.Random(2120)
    samples=[b'',b'abc',bytes(range(256)),b'a'*65537]+[rng.randbytes(n) for n in (1,16383,16384,16385,32768,32769,1048576)]
    samples += [rng.randbytes(rng.randrange(0,100000)) for _ in range(50)]
    for app in ('commit','get','check','recover'):
        assert sp.check_output(['bash',root/'build.sh',app])==(root/app).read_bytes()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        state(d,None);check('recover',d,status=4)
        for data in samples:
            check('commit',d,data);state(d,data);check('recover',d)
            assert not (d/'.pz-pending').exists()
        old=samples[-1]
        # External corruption is detected; recovery does not promote a pending object.
        (d/'.pz-pending').write_bytes(encode(b'not published'))
        check('recover',d);state(d,old)
        assert not (d/'.pz-pending').exists()
        (d/'current.pzrf').write_bytes(encode(b'abc')[:-1])
        check('check',d,status=1);check('recover',d,status=1)
        assert run('get',d).returncode==1
        check('commit',d,old);state(d,old)
        # Missing directory, nonregular current, and invalid reserved pending path.
        check('commit',d/'missing',b'x',status=1)
        (d/'current.pzrf').unlink();os.mkfifo(d/'current.pzrf')
        check('check',d,status=1);check('recover',d,status=1)
        (d/'current.pzrf').unlink()
        (d/'current.pzrf').symlink_to('/dev/null')
        check('check',d,status=1)
        check('commit',d,old);state(d,old) # replaces link itself
        (d/'.pz-pending').mkdir();check('commit',d,b'x',status=1);state(d,old)
        (d/'.pz-pending').rmdir()
        check('get',d/'current.pzrf',status=1)
        for app in ('commit','get','check','recover'):
            assert sp.run([root/app],capture_output=True).returncode==1
        fd=os.open(d,os.O_RDONLY)
        try:
            p=sp.run([root/'commit',d],stdin=fd,capture_output=True,timeout=5)
            assert p.returncode==1
        finally:os.close(fd)
        state(d,old)
    print(len(samples),'durable replace/format/recovery cases and malformed/path/input checks PASS')
    # Readers race multiple cooperating writers. Reopen each snapshot; no torn record.
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);payloads=[bytes([i])*65537 for i in range(1,17)]
        check('commit',d,payloads[0])
        def writer(x):check('commit',d,x)
        def reader(_):
            for _ in range(12):
                p=run('get',d);assert p.returncode==0 and p.stdout in payloads
        with ThreadPoolExecutor(max_workers=8) as pool:
            fs=[pool.submit(reader,i) for i in range(4)]+[pool.submit(writer,x) for x in payloads[1:]]
            for f in fs:f.result()
        p=run('get',d);assert p.stdout in payloads
        state(d,p.stdout);check('recover',d)
        assert not (d/'.pz-pending').exists()
    print('16 serialized writers, 48 racing snapshot reads PASS')

# External test-only byte variants. Production binaries have no injection hook.
# SIGSTOP checkpoint saves flags and every register changed by getpid/kill.
STOP='9C 50 51 52 56 57 4150 4151 4152 4153 B827000000 0F05 89C7 BE13000000 B83E000000 0F05 415B415A41594158 5F5E5A5958 9D'
def source():
    return {name:(root/name).read_text() for name in ('lib/store.z','lib/pack.z')}
def variant(tmp,name,fragment,needle,replacement):
    parts=source()
    assert parts[fragment].count(needle)==1,(name,needle)
    parts[fragment]=parts[fragment].replace(needle,replacement)
    raw=(root.parent/'r20/lib/crc.z').read_text()+(root.parent/'r21/lib/io.z').read_text()+(root.parent/'r21/lib/record.z').read_text()+parts['lib/pack.z']+parts['lib/store.z']+(root/'app/commit.z').read_text()
    p=Path(tmp)/name
    p.write_bytes(sp.check_output([root.parent/'r20b/zero-cli'],input=raw.encode()));p.chmod(0o700)
    return p
def crash(exe,d,data):
    with tempfile.TemporaryFile() as f:
        f.write(data);f.seek(0)
        p=sp.Popen([exe,d],stdin=f,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        try:
            until=time.monotonic()+5
            while time.monotonic()<until:
                pid,status=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
                if pid:
                    assert os.WIFSTOPPED(status) and os.WSTOPSIG(status)==signal.SIGSTOP,(exe,status)
                    os.kill(p.pid,signal.SIGKILL)
                    assert p.wait(timeout=5)==-signal.SIGKILL
                    return
                time.sleep(.001)
            raise AssertionError(f'checkpoint not reached {exe}')
        finally:
            if p.returncode is None:
                try:p.kill()
                except ProcessLookupError:pass
                p.wait()
def interruption():
    old=b'old-committed'*100;new=random.Random(42).randbytes(40000)
    # Stop on both sides of calls. Before/after is explicit byte placement,
    # not inferred timing. Post-rename tests expect visible new generation.
    stages=[
      ('lock','lib/store.z','4489E7 /.dL 4885C0 0F88%.kF','/.dL',False),
      ('cleanup','lib/store.z','4489E7 /.dU 4885C0 0F88%.kF','/.dU',False),
      ('open','lib/store.z','4489E7 /.dT 4885C0 0F88%.kF 4189C6','/.dT',False),
      ('magic','lib/pack.z','4489EF 488D35%.rM BA08000000 /.iW 85C0','/.iW',False),
      ('frame-read','lib/pack.z','BA00400000 /.iR 4885C0','/.iR',False),
      ('frame-write','lib/pack.z','498D5710 /.iW 85C0','/.iW',False),
      ('prepare','lib/store.z','4489EF 4489F6 /.zP 85C0','/.zP',False),
      ('sync-temp','lib/store.z','4489F7 /.dS 4885C0 0F88%.kT','/.dS',False),
      ('close-temp','lib/store.z','4489F7 /.dX 4885C0 0F88%.kU','/.dX',False),
      ('rename','lib/store.z','4489E7 /.dA 4885C0 0F88%.kQ','/.dA',True),
      ('sync-dir','lib/store.z','4489E7 /.dS 4885C0 0F88%.kQ','/.dS',True)]
    with tempfile.TemporaryDirectory() as tmp:
        count=0
        for name,fragment,needle,call,published in stages:
            for phase in ('before','after'):
                hook=STOP+' '+call if phase=='before' else call+' '+STOP
                exe=variant(tmp,name+'-'+phase,fragment,needle,needle.replace(call,hook))
                for prev in (old,None):
                    with tempfile.TemporaryDirectory() as td:
                        d=Path(td)
                        if prev is not None:check('commit',d,prev)
                        crash(exe,d,new)
                        expected=new if published and (name!='rename' or phase=='after') else prev
                        state(d,expected)
                        check('recover',d,status=0 if expected is not None else 4)
                        state(d,expected);assert not (d/'.pz-pending').exists()
                        count+=1
        print(count,'actual SIGKILL cases at test-only byte checkpoints, old/new/empty + recovery PASS')
        # Substitute negative syscall-equivalent result at exact call sites.
        # This validates error flow, not real kernel fault injection.
        failures=[('lock',errno.EIO,1),('cleanup',errno.EACCES,1),('open',errno.ENOSPC,1),
            ('frame-read',errno.EIO,1),('magic',errno.ENOSPC,1),('frame-write',errno.ENOSPC,1),
            ('sync-temp',errno.EIO,1),('close-temp',errno.EIO,1),('rename',errno.EIO,2),('sync-dir',errno.EIO,2)]
        for name,err,status in failures:
            _,fragment,needle,call,_=next(x for x in stages if x[0]==name)
            # .iW returns 1; all other substituted results use negative errno.
            # .zP not substituted. Simulated close still closes when child exits.
            value='B801000000' if call=='/.iW' else '48C7C0'+((-err)%2**32).to_bytes(4,'little').hex().upper()
            exe=variant(tmp,'fail-'+name,fragment,needle,needle.replace(call,value))
            with tempfile.TemporaryDirectory() as td:
                check('commit',td,old)
                p=sp.run([exe,td],input=new,capture_output=True,timeout=5)
                assert p.returncode==status,(name,p)
                expected=new if name=='sync-dir' else old
                state(td,expected);check('recover',td);state(td,expected)
        print(len(failures),'simulated syscall-result failures including ambiguous directory fsync PASS')
    # Actual unmodified production binary interrupted during incomplete pipe input.
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);check('commit',d,old)
        p=sp.Popen([root/'commit',d],stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        try:
            p.stdin.write(b'x'*100);p.stdin.flush()
            until=time.monotonic()+5
            while not (d/'.pz-pending').exists() and time.monotonic()<until:time.sleep(.001)
            assert (d/'.pz-pending').exists()
            assert p.poll() is None
            p.kill();assert p.wait(timeout=5)==-signal.SIGKILL
            state(d,old);check('recover',d);state(d,old);assert not (d/'.pz-pending').exists()
        finally:
            if p.poll() is None:p.kill();p.wait()
            p.stdin.close()
    print('Unmodified production commit SIGKILL during partial input PASS')
if __name__=='__main__':
    functional();interruption()
