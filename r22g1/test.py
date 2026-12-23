"""Run frozen independent wire suite and private byte cap guard tests."""
import pathlib,sys,importlib.util,socket,ctypes as C,mmap,struct
R=pathlib.Path(__file__).resolve().parent
G=R.parent/'r22g'
sys.path.insert(0,str(G))
spec=importlib.util.spec_from_file_location('frozen_test',G/'test.py')
t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
def private(cap):
    raw=(R/f'client-{cap//1024}k').read_bytes()
    boot=(R.parent/'r22d2'/'bootstrap.bin').read_bytes()
    assert raw.endswith(boot);raw=raw[-len(boot)-975:-len(boot)]
    original=(G/'engine.bin').read_bytes()
    pat=bytes.fromhex('4c8b7338 4901c6 4829c2 b800100000 4839c2 480f47d0')
    assert original.count(pat)==1
    off=original.index(pat)+11
    assert raw==original[:off]+struct.pack('<I',cap)+original[off+4:]
    libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
    libc.munmap.argtypes=[C.c_void_p,C.c_size_t]
    def rx(data):
        m=mmap.mmap(-1,len(data),prot=3);m.write(data)
        p=C.addressof(C.c_char.from_buffer(m));assert libc.mprotect(p,len(data),5)==0
        return m,p
    bm,bp=rx(boot);em,ep=rx(raw)
    vdso=int(next(l for l in pathlib.Path('/proc/self/maps').read_text().splitlines() if l.endswith('[vdso]')).split('-')[0],16)
    stack=(C.c_uint64*10)(1,1,0,0,6,4096,33,vdso,0,0)
    sdk=C.CFUNCTYPE(C.c_void_p,C.c_void_p,C.c_int)(bp)(C.addressof(stack),1);assert sdk
    offsets={k:int(v,16) for v,k in (l.split() for l in (G/'engine.map').read_text().splitlines())}
    init=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_size_t)(ep+offsets['engine.init'])
    step=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_int)(ep+offsets['engine.step'])
    page=mmap.PAGESIZE;gm=mmap.mmap(-1,page*2+t.MAX,prot=3);g=C.addressof(C.c_char.from_buffer(gm));body=g+page
    payload=bytes(range(256))*4096;C.memmove(body,payload,len(payload))
    assert libc.mprotect(g,page,0)==libc.mprotect(g+page+t.MAX,page,0)==libc.mprotect(body,t.MAX,1)==0
    state=C.create_string_buffer(128)
    def pos():return struct.unpack_from('<I',state.raw,36)[0]
    def digest():return struct.unpack_from('<Q',state.raw,48)[0]
    def exact(s,n):
        out=bytearray()
        while len(out)<n:
            data=s.recv(n-len(out));assert data;out.extend(data)
        return bytes(out)
    try:
        for length in (cap-1,cap,cap+1,t.MAX):
            a,b=socket.socketpair()
            with a,b:
                b.settimeout(2);a.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,2*cap)
                assert init(state,sdk,a.fileno(),body+t.MAX-length,length)==0
                assert step(state,sdk,1)==1 and exact(b,16)==t.header(length)
                expected=payload[-length:];sent=0;calls=0
                while sent<length:
                    result=step(state,sdk,1);calls+=1;n=min(cap,length-sent)
                    assert exact(b,n)==expected[sent:sent+n];sent+=n
                    assert result==(2 if sent==length else 1)
                    if result==1:assert pos()==sent
                assert digest()==t.fnv(expected)
                assert calls==(length+cap-1)//cap
                if length==t.MAX:print(f'{cap}: direct 1 MiB body send visits={calls}, peer actively drains each visit')
                assert step(state,sdk,1)==3 and t.readall(b)==b''
                t.respond(b,t.receipt(expected));assert step(state,sdk,1)==4 and step(state,sdk,1)==5
        a,b=socket.socketpair()
        with a,b:
            a.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,4096);b.settimeout(2)
            assert init(state,sdk,a.fileno(),body,t.MAX)==0 and step(state,sdk,1)==1
            assert step(state,sdk,1)==1
            n=pos();assert 0<n<cap and digest()==t.fnv(payload[:n]),(cap,n)
            for _ in range(16):
                prev=pos();assert step(state,sdk,1)==1
                if pos()==prev:break
            else:raise AssertionError('EAGAIN not forced')
            before=state.raw;assert step(state,sdk,1)==1 and state.raw==before
            assert exact(b,16+pos())==t.header(t.MAX)+payload[:pos()]
        print(f'{cap}: exact cap boundary, guarded maximum, forced partial send {n} bytes, actual-count hash and EAGAIN preserved')
    finally:assert libc.munmap(sdk,page)==0

if __name__=='__main__':
    t.raw_tests()
    for cap in (16384,65536):
        private(cap)
        t.exe=lambda build,cd=None: R/f'client-{cap//1024}k'
        t.suite(f'private-{cap//1024}k')
        t.cross();t.full_native_cross();t.local_source_wait()
