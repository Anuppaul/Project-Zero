"""External assertions and deterministic signing oracle. All keys are public test keys."""
from pathlib import Path
import contextlib, fcntl, os, signal, subprocess as sp, sys, tempfile
from collections import Counter
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22l'))
from vectors import packet,packages,signer,public,key
P=[packet(i) for i in range(2)]
ENV={'PATH':'/usr/bin:/bin','LC_ALL':'C'}
assert all(p[:144]==(R.parent/'r22l'/f'v{i}.manifest').read_bytes() for i,p in enumerate(P))
counts=Counter()
def put(p,data,mode=0o600):
    p.write_bytes(data);p.chmod(mode)
def current(root):
    p=root/'active.pkg'
    return p.read_bytes() if p.exists() else None
def check(group,root,status,want,expected):
    assert status==want,(group,status,want)
    assert current(root)==expected,(group,'active mismatch')
    counts[group]+=1
@contextlib.contextmanager
def fixture(active=None):
    with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
        root=Path(d)/'root';root.mkdir(mode=0o700)
        for i,p in enumerate(P):put(root/f'v{i}',p)
        if active is not None:put(root/'active.pkg',packages[active])
        fd=os.open(root,os.O_DIRECTORY)
        try:yield root,fd
        finally:os.close(fd)
def command(fd,op,src,exe='lifecycle'):
    return [str(R/exe),str(fd),op,src]
def run(fd,op,src,exe='lifecycle'):
    return sp.run(command(fd,op,src,exe),pass_fds=(fd,),env=ENV,timeout=3).returncode
@contextlib.contextmanager
def stopped(fd,op,src,exe):
    c=sp.Popen(command(fd,op,src,exe),pass_fds=(fd,),env=ENV)
    try:
        # Poll instead of an unbounded wait if a diagnostic fails to stop.
        import time
        deadline=time.monotonic()+3
        while True:
            p,s=os.waitpid(c.pid,os.WUNTRACED|os.WNOHANG)
            if p:break
            assert time.monotonic()<deadline,'stop timeout'
            time.sleep(.001)
        if not os.WIFSTOPPED(s):
            c.returncode=os.waitstatus_to_exitcode(s)
            raise AssertionError((exe,'did not stop',s))
        assert os.WSTOPSIG(s)==signal.SIGSTOP
        yield c
    finally:
        if c.poll() is None:c.kill();c.wait(timeout=3)
def resume(c):c.send_signal(signal.SIGCONT);return c.wait(timeout=3)
def kill(c):c.kill();return c.wait(timeout=3)
def flip(p,off,mask=1):return p[:off]+bytes([p[off]^mask])+p[off+1:]

def main():
    for active in [None,0,1]:
        for op in 'iur':
            for minor in [0,1]:
                with fixture(active) as (root,fd):
                    ok=(active,op,minor) in [(None,'i',0),(0,'u',1),(1,'r',0)]
                    check('transition matrix',root,run(fd,op,f'v{minor}'),0 if ok else 3,
                          packages[minor] if ok else None if active is None else packages[active])
    for minor in [0,1]:
        active=None if minor==0 else 0
        expected=None if active is None else packages[active]
        op='i' if minor==0 else 'u'
        with fixture(active) as (root,fd):
            target=root/'mutant'
            for i in range(144):
                for b in range(8):
                    put(target,flip(P[minor],i,1<<b))
                    check('all envelope header/signature single-bit mutations',root,run(fd,op,'mutant'),3,expected)
            for i in range(144,len(P[minor])):
                put(target,flip(P[minor],i))
                check('payload low-bit mutations',root,run(fd,op,'mutant'),3,expected)
            bad=[b'',P[minor][:-1],P[minor]+b'\0',P[minor][:144],
                 P[minor][:80]+P[1-minor][80:144]+P[minor][144:],
                 P[minor][:144]+packages[1-minor],
                 P[minor][:80]+bytes(64)+P[minor][144:],
                 P[minor][:80]+b'\xff'*64+P[minor][144:]]
            other=signer(1)
            bad += [P[minor][:80]+other.sign(P[minor][:80])+P[minor][144:]]
            msg=P[minor][:8]+public(other)+P[minor][40:80]
            bad += [msg+other.sign(msg)+P[minor][144:]]
            for off in (0,8,40,44,48):
                msg=flip(P[minor][:80],off)
                bad += [msg+key.sign(msg)+P[minor][144:]]
            for p in bad:
                put(target,p)
                check('length, substitution and re-signed policy negatives',root,run(fd,op,'mutant'),3,expected)
            assert not (root/'stage.pkg').exists()
    with fixture(0) as (root,fd):
        for src in ['','.','..','/v1','../v1','v1/','bad space','é','a'*65,'active.pkg','stage.pkg','absent']:
            check('component names',root,run(fd,'u',src),3,packages[0])
        for op in ('','install','x','uu'):
            # Empty argv operation is malformed; check original active.
            check('CLI',root,run(fd,op,'v1'),1,packages[0])
        for mode in (0o644,0o700,0o200,0o666,0o000):
            (root/'v1').chmod(mode)
            check('source modes',root,run(fd,'u','v1'),3,packages[0])
        (root/'v1').chmod(0o600)
        for mode in (0o755,0o770,0o777):
            root.chmod(mode)
            check('root modes',root,run(fd,'u','v1'),3,packages[0])
        root.chmod(0o700)
        (root/'link').symlink_to('v1')
        os.link(root/'v1',root/'hard')
        (root/'dir').mkdir();os.mkfifo(root/'fifo',0o600)
        for src in ('link','v1','hard','dir','fifo'):
            check('source types/link count',root,run(fd,'u',src),3,packages[0])
        (root/'hard').unlink()
        (root/'v1').chmod(0o400)
        check('0400 source',root,run(fd,'u','v1'),0,packages[1])
    # After approval, source may be changed or replaced: stage exact private original.
    for replacement in ('manifest','payload','inode','unlink'):
        with fixture(0) as (root,fd),stopped(fd,'u','v1','lifecycle-snapshot') as c:
            check('independent dirfd lock',root,run(fd,'u','v1'),2,packages[0])
            src=root/'v1'
            if replacement=='manifest':put(src,flip(P[1],80))
            if replacement=='payload':put(src,flip(P[1],200))
            if replacement=='inode':src.rename(root/'old');put(src,P[0])
            if replacement=='unlink':src.unlink()
            check('after approval source replacement',root,resume(c),0,packages[1])
    # Before readable reopen, preserve original inode (rename) or reject modified original.
    for change in ('rename','corrupt'):
        with fixture(0) as (root,fd),stopped(fd,'u','v1','lifecycle-open') as c:
            if change=='rename':
                (root/'v1').rename(root/'old');(root/'v1').symlink_to('v0')
            else:put(root/'v1',flip(P[1],80))
            check('O_PATH before readable reopen',root,resume(c),0 if change=='rename' else 3,packages[1 if change=='rename' else 0])
    with fixture(0) as (root,fd),stopped(fd,'u','v1','lifecycle-snapshot') as c:
        moved=root.with_name('moved');root.rename(moved);root.mkdir(mode=0o700)
        put(root/'active.pkg',packages[0]);put(root/'v1',P[0])
        check('root rename target',moved,resume(c),0,packages[1])
        check('root replacement unchanged',root,0,0,packages[0])
    for change in ('opposite','corrupt','missing','symlink','hardlink','mode'):
        with fixture(0) as (root,fd),stopped(fd,'u','v1','lifecycle-before') as c:
            stage=root/'stage.pkg'
            assert stage.read_bytes()==packages[1]
            if change=='opposite':put(stage,packages[0])
            if change=='corrupt':put(stage,flip(packages[1],200))
            if change=='missing':stage.unlink()
            if change=='symlink':stage.unlink();stage.symlink_to('active.pkg')
            if change=='hardlink':os.link(stage,root/'other')
            if change=='mode':stage.chmod(0o644)
            check('stage replacement',root,resume(c),2,packages[0])
    for probe in ('snapshot','before','after'):
        for op,active,minor in [('i',None,0),('u',0,1),('r',1,0)]:
            with fixture(active) as (root,fd),stopped(fd,op,f'v{minor}',f'lifecycle-{probe}') as c:
                old=None if active is None else packages[active]
                expected=packages[minor] if probe=='after' else old
                check('kill checkpoints',root,kill(c),-signal.SIGKILL,expected)
                # Before commit retry; after commit reject replay.
                check('recovery/replay',root,run(fd,op,f'v{minor}'),3 if probe=='after' else 0,packages[minor])
    # Independent seccomp error injection in child only, no host policy changes.
    import ctypes as C, errno
    class Insn(C.Structure):
        _fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint)]
    class Prog(C.Structure):
        _fields_=[('len',C.c_ushort),('filter',C.POINTER(Insn))]
    libc=C.CDLL(None,use_errno=True)
    def deny(nr):
        ins=(Insn*4)(Insn(0x20,0,0,0),Insn(0x15,0,1,nr),Insn(6,0,0,0x50000|errno.EPERM),Insn(6,0,0,0x7fff0000))
        prog=Prog(len(ins),ins)
        def apply():
            if libc.prctl(38,1,0,0,0)!=0 or libc.prctl(22,2,C.byref(prog),0,0)!=0:os._exit(77)
        return apply
    for nr,want in [(437,3),(316,2),(74,2)]:
        with fixture(0) as (root,fd):
            x=sp.run(command(fd,'u','v1'),pass_fds=(fd,),env=ENV,preexec_fn=deny(nr),timeout=3)
            if x.returncode==77:print('SKIP seccomp syscall',nr)
            else:check('injected required syscall failure',root,x.returncode,want,packages[0])
    with fixture(0) as (root,fd):
        for p in (root/'v1',root):
            try:os.chown(p,65534,-1)
            except OSError:print('SKIP foreign UID', 'root' if p==root else 'file')
            else:
                try:check('foreign UID',root,run(fd,'u','v1'),3,packages[0])
                finally:os.chown(p,os.geteuid(),-1)
    for group,count in counts.items():print(f'{group}: {count}')
    print('PASS',sum(counts.values()),'status and exact active-state checks')
if __name__=='__main__':main()
