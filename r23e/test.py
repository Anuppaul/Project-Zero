"""Independent Unix FD receiver, differential artifact checks and mutation fixtures."""
import array,csv,errno,fcntl,hashlib,mmap,os,select,signal,socket,stat,resource,subprocess,sys,tempfile,time,statistics
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r23d'))
from oracle import packet,check,SIZES,signer
P=packet(); N=len(P)
ADMIT=str(R/'admit-release'); PROBE=str(R/'admit-probe'); CONSUME=str(R/'consume-release')
D=str(R.parent/'r23d/verify-release')
PARTS=[]; off=256
for n in SIZES:PARTS.append(P[off:off+n]);off+=n
COUNTS={}
def ok(label,x):
    assert x,label
    COUNTS[label]=COUNTS.get(label,0)+1
def receive(s,success):
    s.settimeout(3)
    msg,anc,flags,_=s.recvmsg(1,socket.CMSG_SPACE(4),socket.MSG_CMSG_CLOEXEC)
    fds=[]
    try:
        for l,t,d in anc:
            assert (l,t)==(socket.SOL_SOCKET,socket.SCM_RIGHTS)
            a=array.array('i');a.frombytes(d);fds.extend(a)
        assert not flags&(socket.MSG_CTRUNC|socket.MSG_TRUNC)
        assert msg==(b'Z' if success else b'') and len(fds)==int(success),(msg,anc,flags)
        return fds.pop() if success else None
    finally:
        for fd in fds:os.close(fd)
def admit(data,expected=0,typ=socket.SOCK_STREAM):
    a,b=socket.socketpair(type=typ)
    with a,b:
        p=subprocess.run([ADMIT],input=data,stdout=b,stderr=subprocess.PIPE,timeout=5)
        assert p.returncode==expected and p.stderr==b'',(p.returncode,p.stderr)
        b.close()
        return receive(a,expected==0)
def consume(fd,sel,expected=0):
    p=subprocess.run([CONSUME,str(sel)],stdin=fd,capture_output=True,timeout=5)
    assert p.returncode==expected and p.stderr==b'',(sel,p.returncode,p.stderr)
    assert p.stdout==(PARTS[sel] if expected==0 else b''),(sel,len(p.stdout))
def inspect(fd):
    st=os.fstat(fd)
    ok('sealed regular mode size',stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o400 and st.st_size==N)
    ok('six seals',fcntl.fcntl(fd,1034)==63)
    ok('receiver CLOEXEC',not os.get_inheritable(fd))
    b=os.pread(fd,N+1,0)
    ok('same complete signed record',b==P and check(b))
    for i,part in enumerate(PARTS):
        os.lseek(fd,17+i,os.SEEK_SET)
        consume(fd,i)
        ok('native consumer artifact parity & unchanged offset',os.lseek(fd,0,os.SEEK_CUR)==17+i)
def deny(label,fn):
    try:
        obj=fn()
        if hasattr(obj,'close'):obj.close()
    except OSError as e:ok(label,e.errno in (errno.EPERM,errno.EACCES))
    else:raise AssertionError(label)
def mutate(fd):
    deny('sealed pwrite denial',lambda:os.pwrite(fd,b'X',0))
    deny('sealed shrink denial',lambda:os.ftruncate(fd,N-1))
    deny('sealed grow denial',lambda:os.ftruncate(fd,N+1))
    deny('sealed mmap write denial',lambda:mmap.mmap(fd,N,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE))
    deny('sealed execute-mode denial',lambda:os.fchmod(fd,0o500))
    ok('record unchanged after attempts',os.pread(fd,N,0)==P)
def flip(b,i,v):return b[:i]+bytes([b[i]^v])+b[i+1:]
def probe(mode,typ):
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'record';src.write_bytes(P)
        a,b=socket.socketpair(type=typ)
        with a,b,src.open('rb') as f:
            p=subprocess.Popen([PROBE],stdin=f,stdout=b,stderr=subprocess.PIPE)
            b.close()
            try:
                deadline=time.monotonic()+3
                while True:
                    pid,status=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
                    if pid:break
                    assert time.monotonic()<deadline,'stop deadline'
                    time.sleep(.001)
                ok('probe stopped after verification',os.WIFSTOPPED(status) and os.WSTOPSIG(status)==signal.SIGSTOP)
                ok('no early FD publication',not select.select([a],[],[],0)[0])
                if mode=='kill':
                    p.kill();p.wait(timeout=5)
                    ok('killed after verification no FD',p.returncode==-signal.SIGKILL and receive(a,False) is None)
                    return
                if mode=='overwrite':src.write_bytes(b'X'*N)
                elif mode=='replacement':src.rename(Path(d)/'old');src.write_bytes(b'Y'*N);(Path(d)/'old').write_bytes(b'Z'*N)
                else:src.unlink()
                os.kill(p.pid,signal.SIGCONT)
                assert p.communicate(timeout=5)[1]==b'' and p.returncode==0
                fd=receive(a,True)
                try:inspect(fd);mutate(fd);ok('post-verification source mutation original retained',True)
                finally:os.close(fd)
            finally:
                if p.poll() is None:p.kill();p.wait()
def sealed(data,mode=0o400,mask=63):
    fd=os.memfd_create('fixture',0xb)
    assert os.write(fd,data)==len(data)
    os.fchmod(fd,mode)
    if mask:fcntl.fcntl(fd,1033,mask)
    return fd
def run():
    for typ in (socket.SOCK_STREAM,socket.SOCK_SEQPACKET):
        fd=admit(P,typ=typ)
        try:inspect(fd);mutate(fd)
        finally:os.close(fd)
    for i in range(256):
        for bit in range(8):
            ok('producer rejects envelope bit flip no FD',admit(flip(P,i,1<<bit),1) is None)
    off=256
    for n in SIZES:
        for i in sorted(set(range(0,n,127))|set(range(min(n,64)))|set(range(n-64,n))):
            q=flip(P,off+i,1<<(i%8))
            ok('producer rejects payload mutation no FD',admit(q,1) is None)
        for i in (off-1,off,off+1,off+n-1):
            ok('producer rejects boundary truncation no FD',admit(P[:i],1) is None)
        off+=n
    for n in list(range(257))+[N-1,N//2]:
        ok('producer rejects short no FD',admit(P[:n],1) is None)
    for extra in (b'\0',b'X'*64,P):
        ok('producer rejects extended no FD',admit(P+extra,1) is None)
    for i in (8,12,16,48,52,84,120,156):
        h=flip(P[:192],i,1)
        ok('producer rejects valid signature over changed identity',admit(h+signer().sign(h)+P[256:],1) is None)
    # independent consumer policy and signature check, not only producer approval.
    for data,mode,mask in [(P,0o400,0),(P,0o400,31),(P,0o600,63),(P[:-1],0o400,63),(P+b'X',0o400,63)]:
        fd=sealed(data,mode,mask if mask!=31 else 15)
        try:consume(fd,0,1);ok('consumer rejects wrong seal/mode/length',True)
        finally:os.close(fd)
    for i in [0,8,12,16,48,84,120,156,192,255,256,10372,51384,56261,N-1]:
        fd=sealed(flip(P,i,1))
        try:consume(fd,0,1);ok('consumer rejects independently sealed tamper',True)
        finally:os.close(fd)
    with tempfile.TemporaryFile() as f:
        f.write(P);f.seek(0);consume(f.fileno(),0,1);ok('unsealed regular file rejected',True)
    fd=admit(P)
    try:
        for sel in ('','4','-1','00','x'):
            consume(fd,sel,1);ok('invalid selector rejected',True)
    finally:os.close(fd)
    # Fragmented input via an unbuffered stdin pipe.
    for chunk in (31,4093):
        a,b=socket.socketpair()
        with a,b:
            p=subprocess.Popen([ADMIT],stdin=subprocess.PIPE,stdout=b,stderr=subprocess.PIPE,bufsize=0)
            b.close()
            try:
                for i in range(0,N,chunk):
                    x=P[i:i+chunk];pos=0
                    while pos<len(x):pos+=p.stdin.write(x[pos:])
                p.stdin.close();p.stdin=None
                assert p.communicate(timeout=5)[1]==b'' and p.returncode==0
                fd=receive(a,True)
                try:ok('fragmented input FD parity',os.pread(fd,N,0)==P)
                finally:os.close(fd)
            finally:
                if p.poll() is None:p.kill();p.wait()
    p=subprocess.run([ADMIT],input=P,capture_output=True,timeout=5)
    ok('non-socket stdout rejected',p.returncode==2 and p.stdout==p.stderr==b'')
    a,b=socket.socketpair(type=socket.SOCK_DGRAM)
    with a,b:
        p=subprocess.run([ADMIT],input=P,stdout=b,stderr=subprocess.PIPE,timeout=5)
        ok('datagram transport rejected',p.returncode==2 and p.stderr==b'' and not select.select([a],[],[],0)[0])
    a,b=socket.socketpair();a.close()
    with b:
        p=subprocess.run([ADMIT],input=P,stdout=b,stderr=subprocess.PIPE,timeout=5)
        ok('dead peer rejected without SIGPIPE',p.returncode==2 and p.stderr==b'')
    a,b=socket.socketpair()
    with a,b:
        p=subprocess.run(['sh','-c','exec 0<&-; exec "$1"','sh',ADMIT],stdout=b,stderr=subprocess.PIPE,timeout=5)
        b.close();ok('closed stdin rejected no FD',p.returncode==2 and receive(a,False) is None)
    for typ in (socket.SOCK_STREAM,socket.SOCK_SEQPACKET):
        probe('kill',typ)
        for mode in ('overwrite','replacement','unlink'):
            for _ in range(2):probe(mode,typ)
    for k,v in COUNTS.items():print(k,v)
    print('TOTAL',sum(COUNTS.values()),'assertions')
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN);return (r.ru_utime+r.ru_stime)*1000
def measure(which):
    c=cpu();t=time.perf_counter_ns()
    if which=='D':
        p=subprocess.run([D],input=P,capture_output=True,timeout=5)
        assert p.returncode==0 and p.stdout==p.stderr==b''
    else:
        fd=admit(P)
        try:
            if which=='chain':consume(fd,1)
            else:assert os.pread(fd,N,0)==P
        finally:os.close(fd)
    return (time.perf_counter_ns()-t)/1e6,cpu()-c
def bench():
    import itertools
    with (R/'run/benchmark.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['repeat','trial','order','D_wall_ms','admit_wall_ms','chain_wall_ms','D_cpu_ms','admit_cpu_ms','chain_cpu_ms'])
        orders=list(itertools.permutations(('D','admit','chain')))
        for rep in range(2):
            rows=[]
            for i in range(60):
                order=orders[i%6];v={k:measure(k) for k in order}
                row=tuple(v[k][j] for j in range(2) for k in ('D','admit','chain'))
                rows.append(row);w.writerow((rep+1,i+1,'/'.join(order),*row))
            print('repeat',rep+1,'D/admit/chain wall then CPU medians ms',*[round(statistics.median(x),3) for x in zip(*rows)])
if __name__=='__main__':
    if sys.argv[1:]==['bench']:bench()
    else:run()
