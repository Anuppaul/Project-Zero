"""Independent digest oracle, package tamper/cleanup/protection checks, external integration."""
import pathlib,ctypes as C,mmap,hashlib,random,os,socket,stat,struct,subprocess as sp,tempfile,signal,resource,time,errno
R=pathlib.Path(__file__).resolve().parent
PKG=R.parent/'r22h'/'network-sdk.bin'
SIZE=6335;MAP=8192;MAX=1048576
PIN='a6c3d2b09f394f52b06ba9b422c570506c627a3c4a6f06b2e84a8fb6da85d290'
libc=C.CDLL(None,use_errno=True)
libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
libc.munmap.argtypes=[C.c_void_p,C.c_size_t]
def rx(raw):
    m=mmap.mmap(-1,len(raw),prot=3);m.write(raw)
    ptr=C.addressof(C.c_char.from_buffer(m));assert libc.mprotect(ptr,len(raw),5)==0
    return m,ptr
def maps():
    rows=[]
    for l in pathlib.Path('/proc/self/maps').read_text().splitlines():
        p=l.split(maxsplit=5);a,b=(int(x,16) for x in p[0].split('-'))
        rows.append((a,b,p[1],p[5] if len(p)==6 else ''))
    return rows
def map_at(ptr):
    return next((row for row in maps() if row[0]<=ptr<row[1]),None)
def anon_count():
    # Exact matching-sized anonymous maps may merge or split; count total by protection.
    rows=maps()
    return {prot:sum(b-a for a,b,p,name in rows if p==prot and not name) for prot in ('rw-p','r-xp','rwxp')}
def fds():return len(os.listdir('/proc/self/fd'))
def sha_tests():
    raw=(R/'sha256.bin').read_bytes();m,p=rx(raw)
    sha=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_size_t,C.c_void_p)(p)
    page=mmap.PAGESIZE;assert page==4096
    source=mmap.mmap(-1,MAX+2*page,prot=3);g=C.addressof(C.c_char.from_buffer(source))
    out=mmap.mmap(-1,3*page,prot=3);q=C.addressof(C.c_char.from_buffer(out));dest=q+2*page-32
    assert libc.mprotect(g,page,0)==libc.mprotect(g+page+MAX,page,0)==0
    assert libc.mprotect(q,page,0)==libc.mprotect(q+2*page,page,0)==0
    C.memset(dest-16,0xa5,16)
    rng=random.Random(2212)
    cases=[(b'', 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'),
           (b'abc','ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'),
           (b'a'*1000000,'cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0')]
    sizes=list(range(130))+[255,256,257,511,512,513,4095,4096,4097,6335,65535,65536,MAX-1,MAX]+[rng.randrange(MAX+1) for _ in range(48)]
    cases += [(rng.randbytes(n),None) for n in sizes]+[(PKG.read_bytes(),PIN)]
    for d,want in cases:
        ptr=g+page+MAX-len(d)
        assert libc.mprotect(g+page,MAX,3)==0
        if d:C.memmove(ptr,d,len(d))
        assert libc.mprotect(g+page,MAX,1)==0
        assert sha(ptr,len(d),dest)==0
        digest=C.string_at(dest,32).hex();assert digest==hashlib.sha256(d).hexdigest() and (want is None or digest==want)
        assert C.string_at(dest-16,16)==b'\xa5'*16
    invalid=((None,0,dest),(g+page,0,None),(g+page,MAX+1,dest),(2**64-2,3,dest),(g+page,1,2**64-16))
    for src,n,dst in invalid:
        before=C.string_at(dest,32);assert sha(src,n,dst)==-1 and C.string_at(dest,32)==before
    print(f'SHA-256: {len(cases)} guard-backed oracle matches including known vectors, 5 invalid arguments')
def loader_factory():
    m,p=rx((R/'loader.bin').read_bytes())
    return m,C.CFUNCTYPE(C.c_void_p,C.c_char_p)(p)
def load_tests():
    code,load=loader_factory();raw=PKG.read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
    with tempfile.TemporaryDirectory() as d:
        d=pathlib.Path(d);f=d/'package';f.write_bytes(raw)
        # Warm Python allocations before recording leak counters.
        assert not load(None);fds();maps();anon_count()
        initial_fds=fds();initial_rx=anon_count()['r-xp']
        p=load(os.fsencode(f));assert p and fds()==initial_fds
        region=map_at(p);assert region and region[0]<=p and p+MAP<=region[1] and region[2]=='r-xp' and region[3]==''
        assert C.string_at(p,SIZE)==raw and C.string_at(p+SIZE,MAP-SIZE)==bytes(MAP-SIZE)
        # Mutate original after load; snapshot remains exact, another load rejects.
        altered=bytearray(raw);altered[-1]^=1;f.write_bytes(altered)
        assert C.string_at(p,SIZE)==raw and not load(os.fsencode(f))
        # A processor write to RX must fault; child only, core disabled.
        pid=os.fork()
        if pid==0:
            resource.setrlimit(resource.RLIMIT_CORE,(0,0));C.memset(p,0,1);os._exit(99)
        _,status=os.waitpid(pid,0)
        assert os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGSEGV,status
        assert libc.munmap(p,MAP)==0 and map_at(p) is None
        assert fds()==initial_fds and anon_count()['r-xp']==initial_rx
        # Repeated opens reject all 6335 one-bit substitutions, including header and alignment.
        # Warm once so small interpreter allocation changes do not masquerade as a mapping leak.
        f.write_bytes(raw);p=load(os.fsencode(f));assert p;assert libc.munmap(p,MAP)==0
        baseline=anon_count()
        for i in range(SIZE):
            altered=bytearray(raw);altered[i]^=1;f.write_bytes(altered)
            assert not load(os.fsencode(f)),i
        after=anon_count()
        assert fds()==initial_fds and after['r-xp']==baseline['r-xp'] and after['rwxp']==baseline['rwxp']
        # Python may allocate RW arenas; ensure every rejected mapping was removed by
        # comparing address maps during an isolated repeated same-input subtest.
        f.write_bytes(altered);maps();anon_count();before=anon_count()
        for _ in range(64):assert not load(os.fsencode(f))
        assert fds()==initial_fds and anon_count()==before
        lengths=(0,1,159,160,SIZE-1,SIZE+1,8192,MAX)
        for n in lengths:
            f.write_bytes((raw+b'\x00'*MAX)[:n]);assert not load(os.fsencode(f))
        f.write_bytes(raw)
        # Missing/empty path, final symlink, directory, FIFO, Unix socket device.
        sym=d/'symlink';sym.symlink_to(f)
        fifo=d/'fifo';os.mkfifo(fifo)
        sockpath=d/'socket'
        bad_paths=[b'',os.fsencode(d/'missing'),os.fsencode(sym),os.fsencode(d),os.fsencode(fifo),b'/dev/null']
        sock=None
        try:
            sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);sock.bind(str(sockpath))
            bad_paths.append(os.fsencode(sockpath))
        except PermissionError:
            print('Pathname Unix socket fixture blocked by sandbox EPERM; not verified')
        try:
            for bad in bad_paths:assert not load(bad),bad
        finally:
            if sock is not None:sock.close()
        # Diagnostic only: replace the embedded pin with the actual digest of
        # each malformed header so it passes SHA but must fail strict metadata.
        # Never execute foreign package code or publish these modified loaders.
        native=(R/'loader.bin').read_bytes();assert native.count(bytes.fromhex(PIN))==1
        for offset in (0,8,12,16,20,24,28,80,88,159):
            bad=bytearray(raw);bad[offset]^=1;f.write_bytes(bad)
            diagnostic=native.replace(bytes.fromhex(PIN),hashlib.sha256(bad).digest())
            dm,dp=rx(diagnostic);diag=C.CFUNCTYPE(C.c_void_p,C.c_char_p)(dp)
            assert not diag(os.fsencode(f)),offset
            dm.close()
        f.write_bytes(raw);assert fds()==initial_fds and anon_count()['r-xp']==initial_rx
        print('10 re-pinned malformed metadata diagnostic loads rejected after digest match')
        # Successful repeated loads use distinct private mappings without fd leaks.
        p=load(os.fsencode(f));q=load(os.fsencode(f));assert p and q and p!=q
        assert C.string_at(p,SIZE)==C.string_at(q,SIZE)==raw
        assert libc.munmap(p,MAP)==libc.munmap(q,MAP)==0 and fds()==initial_fds
        print(f'Loader: {SIZE} single-bit package substitutions, {len(lengths)} wrong sizes, {len(bad_paths)+1} invalid/null path/type cases; verified private snapshot, RX write fault, distinct mappings and cleanup')
        # Actual mprotect failure with process-local seccomp injection. Python harness
        # may not alter host policy; child filter applies only in test child.
        class Insn(C.Structure):_fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint)]
        class Prog(C.Structure):_fields_=[('len',C.c_ushort),('filter',C.POINTER(Insn))]
        ins=(Insn*4)(Insn(0x20,0,0,0),Insn(0x15,0,1,10),Insn(0x06,0,0,0x00050000|errno.EPERM),Insn(0x06,0,0,0x7fff0000))
        prog=Prog(4,ins)
        pid=os.fork()
        if pid==0:
            try:
                before_fd=fds();before=anon_count()
                if libc.prctl(38,1,0,0,0)!=0 or libc.prctl(22,2,C.byref(prog),0,0)!=0:os._exit(77)
                # Independently verify filter prevents mprotect: existing RX loader remains callable.
                assert libc.mprotect(C.cast(load,C.c_void_p),len((R/'loader.bin').read_bytes()),5)==-1 and C.get_errno()==errno.EPERM
                assert not load(os.fsencode(f))
                assert fds()==before_fd and anon_count()==before
                os._exit(0)
            except BaseException:os._exit(98)
        _,status=os.waitpid(pid,0)
        code=os.waitstatus_to_exitcode(status)
        assert code in (0,77),code
        print('Forced mprotect EPERM and cleanup '+('passed' if code==0 else 'blocked by seccomp policy; not verified'))
def fnv(data):
    h=14695981039346656037
    for b in data:h=((h^b)*1099511628211)&0xffffffffffffffff
    return h
def frame(d):return struct.pack('<Q',len(d))+d
def expected(d):return struct.pack('<QQ',len(d),fnv(d))+d
def run(args,source):return sp.run([R/'exchange',*args],input=source,capture_output=True,timeout=4)
def cli():
    rng=random.Random(2213);sizes=(0,1,7,4095,4096,4097,65536,MAX-1,MAX);cases=[rng.randbytes(n) for n in sizes]
    for d in cases:
        want=expected(d)
        for mode in ([],['a'],['b'],['f']):
            p=run([PKG,*mode],frame(d));assert(p.returncode,p.stdout,p.stderr)==(0,want,b''),(mode,len(d),p.returncode)
    invalid=(b'',b'\0'*7,struct.pack('<Q',MAX+1),struct.pack('<Q',2**64-1),struct.pack('<Q',4)+b'abc',frame(b'x')+b'x',frame(b'')+b'x')
    for mode in ([],['a'],['b'],['f']):
        for d in invalid:
            p=run([PKG,*mode],d);assert(p.returncode,p.stdout)==(1,b'')
    for args in ([],[PKG,''],[PKG,'x'],[PKG,'aa'],[PKG,'a','f']):
        p=run(args,frame(b'abc'));assert(p.returncode,p.stdout)==(1,b'')
    raw=PKG.read_bytes()
    # Every component and header version/tamper, trailing/truncated, missing.
    with tempfile.TemporaryDirectory() as d:
        d=pathlib.Path(d);file=d/'p'
        for off in (0,8,12,16,20,28,88,159,160,4373,4384,5358,5360,SIZE-1):
            x=bytearray(raw);x[off]^=1;file.write_bytes(x)
            p=run([file],frame(b'abc'));assert(p.returncode,p.stdout)==(3,b'')
        for x in (raw[:SIZE-1],raw+b'!'):
            file.write_bytes(x);p=run([file],frame(b'abc'));assert(p.returncode,p.stdout)==(3,b'')
        p=run([d/'missing'],frame(b'abc'));assert(p.returncode,p.stdout)==(3,b'')
    # Delayed local source still outside network deadline.
    p=sp.Popen([R/'exchange',PKG],stdin=sp.PIPE,stdout=sp.PIPE)
    try:
        d=frame(b'fragmented');p.stdin.write(d[:3]);p.stdin.flush();time.sleep(1.1);assert p.poll() is None
        p.stdin.write(d[3:]);p.stdin.close();assert p.wait(timeout=4)==0 and p.stdout.read()==expected(b'fragmented')
    finally:
        if p.poll() is None:p.kill();p.wait()
    print('External CLI: 36 valid transfers, 28 invalid framing, 5 invalid invocation, 17 package rejections, delayed source passed')
if __name__=='__main__':sha_tests();load_tests();cli()
