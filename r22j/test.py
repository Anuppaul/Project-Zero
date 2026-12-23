"""Independent lifecycle, two-version loader and two-consumer acceptance."""
import pathlib,os,sys,struct,subprocess as sp,tempfile,socket,ctypes as C,mmap,hashlib,random,signal,resource,errno,fcntl,threading,time
R=pathlib.Path(__file__).resolve().parent;V0=R.parent/'r22h'/'network-sdk.bin';V1=R/'network-sdk-v1.1.bin';VERSIONS=(V0,V1);RAW=tuple(x.read_bytes() for x in VERSIONS);SIZE=6335;MAP=8192
libc=C.CDLL(None,use_errno=True);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];libc.munmap.argtypes=[C.c_void_p,C.c_size_t]
def rx(raw):
    m=mmap.mmap(-1,len(raw),prot=3);m.write(raw);p=C.addressof(C.c_char.from_buffer(m));assert libc.mprotect(p,len(raw),5)==0;return m,p
def native():
    m,p=rx((R/'loader.bin').read_bytes());return m,C.CFUNCTYPE(C.c_void_p,C.c_char_p)(p)
def loader_tests():
    assert len(RAW[0])==len(RAW[1])==SIZE and RAW[0][:12]==RAW[1][:12] and RAW[0][12:16]==bytes(4) and RAW[1][12:16]==b'\1\0\0\0' and RAW[0][16:]==RAW[1][16:]
    memory,load=native();n=0;approved=0
    with tempfile.TemporaryDirectory() as d:
        f=pathlib.Path(d)/'p'
        for minor,raw in enumerate(RAW):
            for i in range(SIZE):
                altered=bytearray(raw);altered[i]^=1;f.write_bytes(altered)
                p=load(os.fsencode(f))
                if i==12:
                    assert p and C.string_at(p,SIZE)==RAW[1-minor];assert libc.munmap(p,MAP)==0;approved+=1
                else:assert not p,(minor,i);n+=1
        assert n==12668 and approved==2
        for i,raw in enumerate(RAW):
            f.write_bytes(raw);p=load(os.fsencode(f));assert p and C.string_at(p,SIZE)==raw
            assert libc.munmap(p,MAP)==0
    # Raw resolver checks both canonical headers with guard-backed valid spans.
    rm,rp=rx((R/'resolver.bin').read_bytes());resolve=C.CFUNCTYPE(C.c_void_p,C.c_void_p,C.c_size_t,C.c_uint32,C.c_uint32)(rp)
    page=mmap.PAGESIZE;gm=mmap.mmap(-1,page*4,prot=3);g=C.addressof(C.c_char.from_buffer(gm));base=g+3*page-SIZE
    assert libc.mprotect(g,page,0)==libc.mprotect(g+3*page,page,0)==0
    rejects=0
    for raw in RAW:
        C.memmove(base,raw,SIZE)
        for eid,off in enumerate((160,4384,4518,5360,5530),1):assert resolve(base,SIZE,eid,1)==base+off
        for i in range(160):
            v=raw[i]^1;C.memmove(base+i,bytes((v,)),1)
            for eid in range(1,6):
                if i==12:assert resolve(base,SIZE,eid,1)
                else:assert not resolve(base,SIZE,eid,1);rejects+=1
            C.memmove(base+i,raw[i:i+1],1)
        for args in ((base,SIZE,0,1),(base,SIZE,6,1),(base,SIZE,1,2),(base,SIZE-1,1,1),(None,SIZE,1,1),(2**64-100,SIZE,1,1)):
            assert not resolve(*args);rejects+=1
    print(f'Versioned loader: {n} nonapproved one-low-bit mutations, 2 exact other-approved-version mutations accepted; 10 valid exports; {rejects} native resolver rejections')
def fnv(d):
    h=14695981039346656037
    for b in d:h=((h^b)*1099511628211)&0xffffffffffffffff
    return h
def expected(d):return struct.pack('<QQ',len(d),fnv(d))+d
def run(d,op,p,bin='lifecycle',preexec_fn=None):
    return sp.run([R/bin,d,op,p],capture_output=True,timeout=5,preexec_fn=preexec_fn)
def result(d,op,p,code,bin='lifecycle',preexec_fn=None):
    q=run(d,op,p,bin,preexec_fn);assert(q.returncode,q.stdout,q.stderr)==(code,b'',b''),(op,p,q.returncode,q.stderr)
def active(d,minor):
    f=pathlib.Path(d)/'active.pkg'
    if minor is None:assert not f.exists() and not f.is_symlink()
    else:assert f.read_bytes()==RAW[minor]
def stage(d,minor):
    f=pathlib.Path(d)/'stage.pkg'
    if minor is None:assert not f.exists() and not f.is_symlink()
    else:assert f.read_bytes()==RAW[minor]
def ping(pkg,minor,reply='valid'):
    a,b=socket.socketpair();p=sp.Popen([R/'ping',pkg,str(a.fileno())],pass_fds=(a.fileno(),),stdout=sp.PIPE,stderr=sp.PIPE);a.close()
    with b:
        b.settimeout(3);wire=b''
        while x:=b.recv(1024):wire+=x
        body=b'PZ-PING-1';assert wire==b'PZE1\x01\x01\x00\x00'+struct.pack('<Q',len(body))+body
        ack=b'PZE1\x01\x02\x00\x00'+struct.pack('<QQ',len(body),fnv(body))
        if reply=='bad':ack=ack[:-1]+bytes((ack[-1]^1,))
        if reply=='trailing':ack+=b'x'
        if reply!='missing':b.sendall(ack)
        if reply!='timeout':b.shutdown(socket.SHUT_WR)
        out,err=p.communicate(timeout=4)
        assert (p.returncode,out,err)==((0,struct.pack('<IQ',minor,fnv(body)),b'') if reply=='valid' else (2,b'',b'')),(reply,p.returncode,out)
def consumers():
    rng=random.Random(2213);sizes=(0,1,7,4095,4096,4097,65536,1048575,1048576)
    for minor in (0,1):
        for n in sizes:
            data=rng.randbytes(n);frame=struct.pack('<Q',n)+data;want=expected(data)
            for mode in ('a','b','f'):
                p=sp.run([R/'exchange',VERSIONS[minor],mode],input=frame,capture_output=True,timeout=4)
                assert (p.returncode,p.stdout,p.stderr)==(0,want,b'')
        for reply in ('valid','bad','trailing','missing','timeout'):ping(VERSIONS[minor],minor,reply)
    with tempfile.TemporaryDirectory() as d:
        d=pathlib.Path(d)
        for op,pkg,m in (('i',V0,0),('u',V1,1),('r',V0,0)):
            result(d,op,pkg,0);active(d,m);stage(d,None)
            p=sp.run([R/'exchange',d/'active.pkg'],input=struct.pack('<Q',3)+b'abc',capture_output=True,timeout=4)
            assert (p.returncode,p.stdout)==(0,expected(b'abc'));ping(d/'active.pkg',m)
        invalid=d/'bad';invalid.write_bytes(b'bad')
        p=sp.run([R/'ping',invalid,'3'],capture_output=True,timeout=4);assert (p.returncode,p.stdout)==(3,b'')
        for fd in ('0','-1','3x','2147483648',''):
            p=sp.run([R/'ping',V0,fd],capture_output=True,timeout=4);assert(p.returncode,p.stdout)==(1,b'')
    print('Consumers: 54 exact exchange cases; 2 valid + 8 malformed/stalled ping cases; 6 actual shared-active-package transfers across install/update/rollback; 6 invalid ping cases')
def policy():
    with tempfile.TemporaryDirectory() as d:
        d=pathlib.Path(d)
        # Absent state: install only v1.0.
        for op,p in (('i',V1),('u',V0),('u',V1),('r',V0),('r',V1)):result(d,op,p,3);active(d,None)
        result(d,'i',V0,0);active(d,0);stage(d,None)
        for op,p in (('i',V0),('i',V1),('u',V0),('r',V0),('r',V1)):result(d,op,p,3);active(d,0)
        result(d,'u',V1,0);active(d,1)
        for op,p in (('i',V0),('i',V1),('u',V0),('u',V1),('r',V1)):result(d,op,p,3);active(d,1)
        result(d,'r',V0,0);active(d,0)
        # Bad package and path, stage type, current tamper, symlink current.
        bad=d/'bad';bad.write_bytes(RAW[1][:-1]);result(d,'u',bad,3);active(d,0)
        x=bytearray(RAW[1]);x[-1]^=1;bad.write_bytes(x);result(d,'u',bad,3);active(d,0)
        result(d,'u',d/'absent',3);active(d,0)
        (d/'stage.pkg').mkdir();result(d,'u',V1,2);active(d,0);(d/'stage.pkg').rmdir()
        a=d/'active.pkg';a.write_bytes(b'corrupt')
        result(d,'u',V1,3);result(d,'i',V0,3);assert a.read_bytes()==b'corrupt'
        a.unlink();a.symlink_to(V0);result(d,'u',V1,3);result(d,'i',V0,3);assert a.is_symlink() and V0.read_bytes()==RAW[0]
        a.unlink();result(d,'i',V0,0)
        for op in ('','ii','x'):result(d,op,V0,1)
        result(d/'missing','u',V1,2)
        sym=d/'dirlink';sym.symlink_to(d,target_is_directory=True);result(sym,'u',V1,2)
        # Directory lock excludes cooperative writer.
        fd=os.open(d,os.O_DIRECTORY|os.O_RDONLY);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        result(d,'u',V1,2);active(d,0);fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
        result(d,'u',V1,0);active(d,1);stage(d,None)
    print('Policy: 15 invalid state/operation pairs, 4 bad source/stage, 4 corrupt/symlink active, 5 invocation/path, held directory lock rejected; install/update/explicit rollback accepted')
def stop_at(p):
    deadline=time.monotonic()+3
    while time.monotonic()<deadline:
        pid,status=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
        if pid:
            assert os.WIFSTOPPED(status) and os.WSTOPSIG(status)==signal.SIGSTOP,(pid,status)
            return
        time.sleep(.002)
    p.kill();p.wait();raise AssertionError('checkpoint not reached')
def interrupt():
    for op,source,old,new in (('i',V0,None,0),('u',V1,0,1),('r',V0,1,0)):
        for phase in ('before','after'):
            with tempfile.TemporaryDirectory() as d:
                d=pathlib.Path(d)
                if old is not None:result(d,'i',V0,0)
                if old==1:result(d,'u',V1,0)
                p=sp.Popen([R/f'lifecycle-{phase}',d,op,source])
                stop_at(p)
                active(d,old if phase=='before' else new)
                stage(d,new if phase=='before' else None)
                # Actual lock contention while stopped.
                result(d,op,source,2)
                p.kill();assert p.wait(timeout=3)==-signal.SIGKILL
                active(d,old if phase=='before' else new)
                stage(d,new if phase=='before' else None)
                if phase=='before':result(d,op,source,0)
                elif new==0:result(d,'u',V1,0);result(d,'r',V0,0)
                else:result(d,'r',V0,0);result(d,'u',V1,0)
                active(d,new);stage(d,None)
    print('Interruption: 6 SIGSTOP/SIGKILL checkpoints across install/update/rollback before and after rename, stage recovery and lock release; no power-cut claim')
def tamper_stage():
    # Pause after file fsync, before revalidation; actual stage mutation must fail.
    for other in (False,True):
        with tempfile.TemporaryDirectory() as d:
            d=pathlib.Path(d);result(d,'i',V0,0)
            p=sp.Popen([R/'lifecycle-before',d,'u',V1])
            stop_at(p);stage(d,1)
            bad=bytearray(RAW[1]);bad[-1]^=1
            (d/'stage.pkg').write_bytes(RAW[0] if other else bad)
            p.send_signal(signal.SIGCONT);assert p.wait(timeout=4)==2
            active(d,0);stage(d,None)
    with tempfile.TemporaryDirectory() as d:
        d=pathlib.Path(d);result(d,'i',V0,0);src=d/'source';src.write_bytes(RAW[1])
        p=sp.Popen([R/'lifecycle-before',d,'u',src])
        stop_at(p);stage(d,1);src.write_bytes(b'changed after snapshot')
        p.send_signal(signal.SIGCONT);assert p.wait(timeout=4)==0
        active(d,1);stage(d,None)
    print('Staged revalidation: 2 actual mutations rejected (invalid digest and other approved version); source mutation after snapshot cannot alter accepted stage')
def fail_filter(nr,arg=None):
    class Insn(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint)]
    class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Insn))]
    if arg is None:ins=(Insn*4)(Insn(0x20,0,0,0),Insn(0x15,0,1,nr),Insn(6,0,0,0x00050000|errno.EPERM),Insn(6,0,0,0x7fff0000))
    else:ins=(Insn*6)(Insn(0x20,0,0,0),Insn(0x15,0,3,nr),Insn(0x20,0,0,16),Insn(0x15,0,1,arg),Insn(6,0,0,0x00050000|errno.EPERM),Insn(6,0,0,0x7fff0000))
    prog=Prog(len(ins),ins)
    def apply():
        if libc.prctl(38,1,0,0,0)!=0 or libc.prctl(22,2,C.byref(prog),0,0)!=0:os._exit(77)
    return apply
def failures():
    with tempfile.TemporaryDirectory() as d:
        result(d,'i',V0,0)
        for nr,name in ((1,'write'),(74,'stage fsync'),(316,'renameat2')):
            result(d,'u',V1,2,preexec_fn=fail_filter(nr));active(d,0);stage(d,None)
            print('Injected '+name+' EPERM: old active preserved, stage cleaned')
        # Package loader closes fd 3; directory opens fd 3, stage fd 4.
        result(d,'u',V1,4,preexec_fn=fail_filter(74,3));active(d,1);stage(d,None)
        print('Injected directory fsync EPERM: distinct committed-unsynced exit 4; new active exact')
def concurrent():
    mem,load=native()
    with tempfile.TemporaryDirectory() as d:
        d=pathlib.Path(d);result(d,'i',V0,0);stop=threading.Event();errors=[];counts=[0,0]
        def reader():
            while not stop.is_set():
                p=load(os.fsencode(d/'active.pkg'))
                if not p:errors.append('load failed');break
                raw=C.string_at(p,SIZE);rv=libc.munmap(p,MAP)
                if rv or raw not in RAW:errors.append('invalid snapshot');break
                counts[RAW.index(raw)]+=1
        t=threading.Thread(target=reader);t.start()
        try:
            for _ in range(30):result(d,'u',V1,0);result(d,'r',V0,0)
        finally:stop.set();t.join(timeout=4)
        assert not t.is_alive() and not errors and all(x>0 for x in counts),(counts,errors)
        active(d,0);stage(d,None)
        print(f'Concurrent native reader: {sum(counts)} exact snapshots ({counts[0]} v1.0, {counts[1]} v1.1), 60 atomic activations, zero torn/missing snapshots')
if __name__=='__main__':loader_tests();policy();interrupt();tamper_stage();failures();consumers();concurrent()
