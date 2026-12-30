"""Independent ABI tests and a headless real libwayland-server surface."""
import ctypes as C,mmap,os,random,socket,struct,subprocess,sys
from pathlib import Path
from wayland_lab import Lab
D=Path(sys.argv[1]);exe=D/'wayland-surface'
P=C.c_void_p;U=C.c_uint32;Q=C.c_uint64
maps=[]
def load(i,*args):
    b=(D/f'{i}.bin').read_bytes()
    m=mmap.mmap(-1,len(b),prot=3);m.write(b);maps.append(m)
    p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0
    return C.CFUNCTYPE(C.c_int64,*args)(p)
pool=load(277,U,U,U,U,U);parse=load(278,P,Q);batch=load(279,P,U,U,U,U,U)
def global_event(key,interface,version=1):
    s=interface+b'\0';size=(20+len(s)+3)&~3
    return struct.pack('<IHHII',2,0,size,key,len(s))+s+b'\0'*(-len(s)%4)+struct.pack('<I',version)
for obj in (1,2,8,64,999,0xffffffff):
    for ver in (1,2,10):
        for i,interface in enumerate([b'wl_output',b'wl_compositor',b'wl_shm']):
            b=global_event(obj,interface,ver)
            assert parse(b,len(b))==(i<<32|obj if i else 0)
            for n in range(len(b)):assert parse(b,n)==-22
for b in [global_event(0,b'wl_compositor'),global_event(73,b'wl_shm',0),global_event(1,b'wl_shm').replace(b'm\0',b'mx')]:
    assert parse(b,len(b))==-22
assert parse(None,32)==-22
def req(o,op,*args):
    return struct.pack('<IHH'+'I'*len(args),o,op,8+4*len(args),*args)
rng=random.Random(277)
for k in range(1024):
    w=h=k+1
    if k%2:w=rng.randint(1,1024)
    p,s,b=rng.sample(range(2,65535,2),3)
    out=C.create_string_buffer(b'x'*104,104)
    assert batch(out,p,s,b,w,h)==96
    assert out.raw==req(p,0,b,0,w,h,4*w,1)+req(s,1,b,0,0)+req(s,2,0,0,w,h)+req(s,3,b+1)+req(s,6)+b'x'*8
for p,s,b,w,h in [(7,6,8,0,1),(7,6,8,1,1025),(0,6,8,8,8),(8,6,8,7,9),(9,6,8,1,1),(7,6,0xfeffffff,8,8)]:
    out=C.create_string_buffer(b'x'*96,96)
    assert batch(out,p,s,b,w,h)==-22 and out.raw==b'x'*96
assert batch(None,7,6,8,8,8)==-22
a,b=socket.socketpair()
with a,b:
    assert pool(a.fileno(),3,3,0,100)==-22
    fd=os.memfd_create('pz-wayland-test')
    try:
        os.write(fd,b'PZ!')
        assert pool(a.fileno(),3,8,fd,4096)==16
        data,control,_,_=b.recvmsg(100,64)
        assert data==req(3,0,8,4096) and len(control)==1
        level,kind,raw=control[0]
        assert (level,kind)==(socket.SOL_SOCKET,socket.SCM_RIGHTS)
        received=struct.unpack('i',raw)[0]
        try:assert os.pread(received,3,0)==b'PZ!'
        finally:os.close(received)
        for args in [(-1,3,8,fd,5),(a.fileno(),0,8,fd,3),(a.fileno(),3,8,-1,1),(a.fileno(),3,8,fd,0),(a.fileno(),3,8,fd,4194305)]:
            assert pool(*args)==-22
    finally:os.close(fd)
lab=Lab();frames=lab.run(exe)
assert lab.destroyed==1 and len(frames)==3
total=0
for (w,h,raw),(width,height,accent) in zip(frames,[(80,48,0x1a7258),(128,72,0x1a7258),(128,72,0xe67831)]):
    assert (w,h)==(width,height)
    for n,(c,) in enumerate(struct.iter_unpack('<I',raw)):
        y,x=divmod(n,w)
        dx=max(0,16-x,x+17-w);dy=max(0,16-y,y+17-h)
        assert c==(accent if dx*dx+dy*dy<=64 else 0xfbf7f1),(x,y,hex(c))
        total+=1
assert total==22272
for payload in [b'',b'\1\0',req(1,0,99),req(3,0,1),struct.pack('<IHH',2,0,516),struct.pack('<IHH',2,0,9)]:
    a,b=socket.socketpair()
    with a,b:
        fd=b.fileno()
        with subprocess.Popen([str(exe)],pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3)) as child:
            b.close();a.settimeout(3)
            assert a.recv(24,socket.MSG_WAITALL)==req(1,1,2)+req(1,0,3)
            a.sendall(payload);a.shutdown(socket.SHUT_WR)
            assert child.wait(timeout=3)==1
print('B: real Wayland server, SCM_RIGHTS, 54 registry announcements, 1024 batches, 22272 pixels, resize, redraw, teardown and six disconnect/protocol refusals passed')
