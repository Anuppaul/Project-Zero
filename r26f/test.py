"""External ABI, independent application oracle, actual Linux resource and failure tests."""
import argparse,csv,ctypes as C,errno,fcntl,hashlib,mmap,os,random,resource,struct,subprocess as sp,time
from pathlib import Path

libc=C.CDLL(None,use_errno=True)
libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
libc.mincore.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p]
libc.prctl.argtypes=[C.c_int,C.c_ulong,C.c_ulong,C.c_ulong,C.c_ulong]
class Filter(C.Structure):
    _fields_=[('code',C.c_ushort),('jt',C.c_ubyte),('jf',C.c_ubyte),('k',C.c_uint32)]
class Prog(C.Structure):
    _fields_=[('len',C.c_ushort),('filter',C.POINTER(Filter))]
def deny(n,arg,value,err):
    # External test-only seccomp: single syscall and low argument word match.
    code=(Filter*6)(Filter(0x20,0,0,0),Filter(0x15,0,3,n),
                    Filter(0x20,0,0,16+8*arg),Filter(0x15,0,1,value),
                    Filter(6,0,0,0x50000|err),Filter(6,0,0,0x7fff0000))
    program=Prog(len(code),code)
    assert libc.prctl(38,1,0,0,0)==0, C.get_errno()
    assert libc.prctl(22,2,C.addressof(program),0,0)==0,C.get_errno()

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--fixtures',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    f=a.fixtures.resolve();root=a.root.resolve();rows=[];maps=[]
    def ok(label):rows.append((label,'PASS'))
    def native(id,rest,*args):
        code=(f/f'{id}.bin').read_bytes()
        m=mmap.mmap(-1,4096,prot=mmap.PROT_READ|mmap.PROT_WRITE)
        m.write(code);addr=C.addressof(C.c_char.from_buffer(m))
        assert libc.mprotect(addr,4096,mmap.PROT_READ|mmap.PROT_EXEC)==0
        maps.append(m);return C.CFUNCTYPE(rest,*args)(addr)
    class Region(C.Structure):
        _fields_=[('addr',C.c_uint64),('size',C.c_uint64)]
    class Guarded(C.Structure):
        _fields_=[('before',C.c_uint64),('r',Region),('after',C.c_uint64)]
    class FDGuard(C.Structure):
        _fields_=[('before',C.c_uint32),('fd',C.c_int32),('after',C.c_uint32)]
    acq=native(110,C.c_int64,C.c_void_p,C.c_uint64)
    rel=native(111,C.c_int64,C.c_void_p)
    dup=native(112,C.c_int64,C.c_void_p,C.c_int32)
    close=native(113,C.c_int64,C.c_void_p)
    life=native(114,C.c_int32,C.c_uint32,C.c_uint32,C.c_uint32)
    def values(r):return r.addr,r.size
    def gone(addr):
        byte=C.c_ubyte()
        assert libc.mincore(addr,1,C.byref(byte))==-1 and C.get_errno()==errno.ENOMEM
    def catalog_records(raw):
        magic,target,n,total,res=struct.unpack_from('<8s4I',raw)
        assert (magic,target,res)==(b'PZCAT01\0',1,0)
        pos=24+56*n;assert pos+total==len(raw);out=[]
        for i in range(n):
            meta=raw[24+56*i:24+56*(i+1)];size=struct.unpack_from('<I',meta,8)[0]
            b=raw[pos:pos+size];pos+=size;assert hashlib.sha256(b).digest()==meta[24:]
            out.append((meta,b))
        assert pos==len(raw);return out
    before=catalog_records(a.prior.read_bytes());after=catalog_records((f/'lifecycle.pzc').read_bytes())
    assert len(before)==15 and len(after)==20 and after[:15]==before
    for i,(meta,b) in enumerate(after[15:],110):
        assert struct.unpack_from('<6I',meta)==(i,1,len(b),16,0,0) and b==(f/f'{i}.bin').read_bytes()
    ok('exact-15-parent-entries-and-5-new')
    assert acq(None,1)==-22 and rel(None)==-22;ok('null-region')
    for n in (0,1048577,2**63,2**64-1):
        r=Region();assert acq(C.byref(r),n)==-22 and values(r)==(0,0);ok(f'invalid-size-{n}')
    for addr,n in [(0,1),(1,0),(1,1),(4096,0),(4096,1048577),(2**64-4096,4096)]:
        r=Region(addr,n);assert rel(C.byref(r))==-22 and values(r)==(addr,n)
        assert acq(C.byref(r),1)==-16 and values(r)==(addr,n);ok(f'invalid-record-{addr}-{n}')
    rng=random.Random(26006)
    for i,n in enumerate([1,4095,4096,4097,65536,65537,1048576]+[rng.randrange(1,1048577) for _ in range(100)]):
        g=Guarded(0x1122334455667788,Region(),0x8877665544332211)
        ptr=C.byref(g.r)
        assert acq(ptr,n)==0 and g.r.addr%4096==0 and g.r.size==n
        addr=g.r.addr
        assert C.string_at(addr,n)==bytes(n)
        C.memset(addr,0xa5,n)
        assert C.string_at(addr,1)==b'\xa5' and C.string_at(addr+n-1,1)==b'\xa5'
        assert acq(ptr,n)==-16 and values(g.r)==(addr,n)
        assert rel(ptr)==0 and values(g.r)==(0,0);gone(addr)
        assert rel(ptr)==0 and (g.before,g.after)==(0x1122334455667788,0x8877665544332211)
        ok(f'actual-mapping-{i}-{n}')
    r,s=Region(),Region();assert acq(C.byref(r),4096)==acq(C.byref(s),4096)==0 and r.addr!=s.addr
    C.memset(s.addr,0x6c,4096);assert rel(C.byref(r))==0 and C.string_at(s.addr,4096)==b'l'*4096
    assert rel(C.byref(s))==0;ok('independent-mappings')
    assert dup(None,0)==-22 and close(None)==-22;ok('null-fd')
    for n in (-2147483648,-2,0,1,2):
        slot=C.c_int32(n);assert close(C.byref(slot))==-22 and slot.value==n
        assert dup(C.byref(slot),0)==-16 and slot.value==n;ok(f'invalid-fd-slot-{n}')
    slot=C.c_int32(-1);assert dup(C.byref(slot),-1)==-9 and slot.value==-1
    assert dup(C.byref(slot),2147483647)==-9 and slot.value==-1 and close(C.byref(slot))==0;ok('invalid-borrowed-fd')
    fd_count=len(os.listdir('/proc/self/fd'))
    for i in range(100):
        rd,wr=os.pipe();g=FDGuard(0x12345678,-1,0x87654321)
        ptr=C.byref(g,4)
        try:
            assert dup(ptr,rd)==0 and g.fd>=3 and g.fd!=rd
            owned=g.fd
            assert fcntl.fcntl(owned,fcntl.F_GETFD)&fcntl.FD_CLOEXEC
            assert dup(ptr,rd)==-16 and g.fd==owned
            os.write(wr,b'ab');assert os.read(owned,1)==b'a' and os.read(rd,1)==b'b'
            assert close(ptr)==0 and g.fd==-1
            try:os.fstat(owned);raise AssertionError('fd still open')
            except OSError as e:assert e.errno==errno.EBADF
            # Reuse exact descriptor number; idempotent release must not close it.
            os.dup2(rd,owned)
            try:assert close(ptr)==0;os.fstat(owned)
            finally:os.close(owned)
            os.fstat(rd);assert (g.before,g.after)==(0x12345678,0x87654321)
        finally:os.close(rd);os.close(wr)
        ok(f'actual-duplicate-close-reuse-{i}')
    assert len(os.listdir('/proc/self/fd'))==fd_count;ok('no-fd-count-growth')
    rd,wr=os.pipe();slot=C.c_int32(-1)
    try:
        assert dup(C.byref(slot),rd)==0;os.close(slot.value)
        assert close(C.byref(slot))==-9 and slot.value==-1 and close(C.byref(slot))==0
    finally:os.close(rd);os.close(wr)
    ok('ebadf-release-clears-never-retries')
    def oracle(st,ev,mask):
        if st not in range(4) or ev not in range(3) or mask not in range(4):return -22
        if ev==0:return -22 if st!=0 else (-16 if mask else 1)
        if ev==1:return 2 if st<3 else -22
        return -22 if st<2 else (-16 if mask else 3)
    for st in (0,1,2,3,4,0xffffffff):
        for ev in (0,1,2,3,0xffffffff):
            for mask in (0,1,2,3,4,0xffffffff):
                assert life(st,ev,mask)==oracle(st,ev,mask)
                ok(f'lifecycle-{st}-{ev}-{mask}')
    # Real kernel refusal in an isolated child. Native release preserves
    # owned region on denial; child exit releases it at kernel boundary.
    pid=os.fork()
    if pid==0:
        try:
            r=Region();assert acq(C.byref(r),12345)==0
            addr=r.addr;deny(11,1,12345,errno.EPERM)
            assert rel(C.byref(r))==-errno.EPERM and values(r)==(addr,12345)
            C.memset(addr,0x42,12345);assert C.string_at(addr,1)==b'B'
            os._exit(0)
        except BaseException:os._exit(1)
    assert os.waitpid(pid,0)[1]==0;ok('native-munmap-denied-record-retained')
    # App output oracle: 24 bytes of unsigned little-endian byte/scalar/LF counts.
    exe=f/'text-summary'
    def expected(b):
        if len(b)>65536:return 2,b''
        try:s=b.decode('utf-8','strict')
        except UnicodeError:return 4,b''
        return 0,struct.pack('<QQQ',len(b),len(s),b.count(b'\n'))
    def run(label,b,args=(),want=None,**kw):
        r=sp.run([exe,*args],input=b,capture_output=True,timeout=5,**kw)
        target=expected(b) if want is None else want
        assert (r.returncode,r.stdout)==target and not r.stderr,(label,r.returncode,r.stdout,r.stderr,target)
        ok(label)
    cases=[b'',b'\n',b'\r\n',b'\0a\n','বাংলা\n😀 café'.encode(),b'a'*65536,b'\n'*65536,'😀'.encode()*16384,b'a'*65537,b'\xff'*65537,b'\xff',b'\xc0\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xf0\x9f\x98']
    for i,b in enumerate(cases):run(f'app-boundary-{i}',b)
    for i in range(160):
        data=''.join(chr(rng.choice([10,rng.randrange(0,0xd800),rng.randrange(0xe000,0x110000)])) for _ in range(rng.randrange(0,500))).encode()
        run(f'app-valid-{i}',data);run(f'app-random-bytes-{i}',rng.randbytes(rng.randrange(0,400)))
    run('app-usage',b'',args=('extra',),want=(1,b''))
    # Concurrent independent processes with disjoint state.
    batch=[(sp.Popen([exe],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE),f'{i}\n'.encode()*500) for i in range(8)]
    for i,(p,b) in enumerate(batch):
        out,err=p.communicate(b,timeout=5);assert (p.returncode,out)==expected(b) and not err;ok(f'concurrent-app-{i}')
    # Real app kernel-denial paths; no success report before cleanup completes.
    run('app-mmap-denied',b'a',want=(3,b''),preexec_fn=lambda:deny(9,1,65537,errno.ENOMEM))
    run('app-fd-dup-denied',b'a',want=(3,b''),preexec_fn=lambda:deny(72,1,1030,errno.EMFILE))
    run('app-real-fd-exhaustion',b'a',want=(3,b''),preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_NOFILE,(3,3)))
    run('app-munmap-denied',b'a',want=(5,b''),preexec_fn=lambda:deny(11,1,65537,errno.EPERM))
    run('app-munmap-denied-on-invalid-text',b'\xff',want=(5,b''),preexec_fn=lambda:deny(11,1,65537,errno.EPERM))
    run('app-closed-input',b'',want=(3,b''),preexec_fn=lambda:os.close(0))
    def partial_failure():
        deny(72,1,1030,errno.EMFILE)
        deny(11,1,65537,errno.EPERM)
    run('app-partial-acquire-cleanup-observed',b'a',want=(5,b''),preexec_fn=partial_failure)
    # Denial simulates a cleanup syscall failure without claiming the OS
    # performed close; the app must not publish success or retry the fd.
    run('app-close-denied',b'a',want=(5,b''),preexec_fn=lambda:deny(3,0,3,errno.EIO))
    with open('/dev/null','wb') as write_only:
        p=sp.run([exe],stdin=write_only,capture_output=True,timeout=5)
        assert (p.returncode,p.stdout,p.stderr)==(3,b'',b'')
    ok('app-read-error-after-both-acquisitions')
    with open('/dev/full','wb') as full:
        p=sp.run([exe],input=b'a',stdout=full,stderr=sp.PIPE,timeout=5);assert p.returncode==3 and not p.stderr
    ok('app-output-enospc')
    rd,wr=os.pipe();os.close(rd)
    try:
        p=sp.run([exe],input=b'a',stdout=wr,stderr=sp.PIPE,timeout=5);assert p.returncode==3 and not p.stderr
    finally:os.close(wr)
    ok('app-output-epipe')
    # Inspect a live process blocked on input; the app owns new fd and
    # anonymous writable non-executable mapping, in addition to borrowed stdin.
    p=sp.Popen([exe],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
    try:
        until=time.monotonic()+3;observed=False
        while time.monotonic()<until:
            try:
                base=Path(f'/proc/{p.pid}');links={int(k.name):os.readlink(k) for k in (base/'fd').iterdir()}
                regions=(base/'maps').read_text().splitlines()
                owned=[i for i,target in links.items() if i>=3 and target==links.get(0)]
                mapping=[line for line in regions if 'rw-p' in line and len(line.split())==5 and int(line.split()[0].split('-')[1],16)-int(line.split()[0].split('-')[0],16)==69632]
                if owned and mapping:observed=True;break
            except (FileNotFoundError,PermissionError):pass
            time.sleep(.01)
        assert observed,(links,regions)
        out,err=p.communicate(b'live\n',timeout=5);assert (p.returncode,out)==expected(b'live\n') and not err
    finally:
        if p.poll() is None:p.kill();p.wait()
    ok('live-owned-fd-and-rw-nx-mapping')
    # Kill a blocked application. Kernel exit reclamation is independent
    # from normal cleanup, and a fresh app has no stale state.
    p=sp.Popen([exe],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
    try:
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            try:
                if (Path(f'/proc/{p.pid}/fd/3')).exists():break
            except OSError:pass
            time.sleep(.01)
        else:raise AssertionError('app did not acquire fd before interruption')
        p.kill();out,err=p.communicate(timeout=5)
        assert p.returncode==-9 and not out and not err and not Path(f'/proc/{p.pid}').exists()
    finally:
        if p.poll() is None:p.kill();p.wait()
    ok('interrupted-app-kernel-reclamation')
    run('fresh-app-after-interruption',b'new\n')
    req=(f/'text-summary.pzs').read_bytes()
    p=sp.run([root/'r26a/pz-sdk','0'*64],input=req,capture_output=True,timeout=5);assert p.returncode==4 and not p.stdout;ok('wrong-catalog-pin')
    p=sp.run([root/'r25g/pz-core','inspect'],input=exe.read_bytes(),capture_output=True,timeout=5);assert p.returncode==0 and p.stdout;ok('strict-core-inspect')
    with a.report.open('w',newline='') as out:
        w=csv.writer(out,lineterminator='\n');w.writerow(['case','result']);w.writerows(rows)
    print(len(rows),'case groups passed')
if __name__=='__main__':main()
