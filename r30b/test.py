"""Independent native component oracle; TCP connected stream tests."""
import ctypes as C,mmap,random,struct,socket,time,threading,json,sys,fcntl
from pathlib import Path
HERE=Path(__file__).resolve().parent
U=C.c_uint32;Q=C.c_uint64;S=C.c_int64;P=C.c_void_p
maps=[]
def native(i,*args):
    b=(HERE/"fixtures"/f"{i}.bin").read_bytes();m=mmap.mmap(-1,len(b),prot=mmap.PROT_READ|mmap.PROT_WRITE);m.write(b)
    p=C.addressof(C.c_char.from_buffer(m));lib=C.CDLL(None);assert lib.mprotect(P(p),C.c_size_t(len(b)),5)==0;maps.append(m)
    return C.CFUNCTYPE(S,*args)(p)
def pair():
    s=socket.socket();s.bind(("127.0.0.1",0));s.listen(1);a=socket.create_connection(s.getsockname());b,_=s.accept();s.close();return a,b
def pack(sw,sh,dw,dh):return sw|(sh<<16)|(dw<<32)|(dh<<48)
def main():
    rng=random.Random(30);rows={}
    resize=native(120,P,Q,P,Q,Q);header=native(121,P,U,U,U,U);stream=native(122,C.c_int,P,Q,U,Q)
    for i in range(2000):
        sw,sh,dw,dh=[rng.randrange(1,50) for _ in range(4)]
        src=(U*(sw*sh))(*(rng.getrandbits(32) for j in range(sw*sh)))
        dst=(U*(dw*dh+2))(0xdeadbeef,*([0]*(dw*dh)),0xcafebabe)
        assert resize(C.byref(dst,4),dw*dh,src,sw*sh,pack(sw,sh,dw,dh))==0
        assert list(dst)==[0xdeadbeef,*[src[y*sh//dh*sw+x*sw//dw] for y in range(dh) for x in range(dw)],0xcafebabe]
    a=(U*16)(*range(16));b=(U*16)(*([7]*16))
    for dst,dc,src,sc,d in [(b,15,a,16,pack(4,4,4,4)),(b,16,a,15,pack(4,4,4,4)),(b,16,a,16,pack(0,4,4,4)),(b,16,a,16,pack(4,4,1025,4)),(a,16,a,16,pack(4,4,4,4)),(C.byref(a,4),16,a,16,pack(4,4,4,4)),(None,16,a,16,pack(4,4,4,4)),(b,16,None,16,pack(4,4,4,4))]:
        assert resize(dst,dc,src,sc,d)==-22 and list(a)==list(range(16)) and list(b)==[7]*16
    rows["resize"]=2008
    for i in range(2000):
        w=rng.randrange(1,1025);h=rng.randrange(1,16378//w+1);x=rng.randrange(-32768,32768);y=rng.randrange(-32768,32768)
        d=rng.randrange(1,2**32);g=rng.randrange(1,2**32);b=(C.c_ubyte*26)(*([0xa5]*26))
        n=header(C.byref(b,1),d,g,w|(h<<16),(x&65535)|((y&65535)<<16))
        assert n==24+w*h*4 and bytes(b)==b"\xa5"+struct.pack("<BBHIIHHhhBBH",72,2,6+w*h,d,g,w,h,x,y,0,24,0)+b"\xa5"
    for d,g,w,h in [(0,1,1,1),(1,0,1,1),(1,1,0,1),(1,1,1,0),(1,1,16379,1),(1,1,65535,65535)]:
        b=(C.c_ubyte*24)(*([0xa5]*24));assert header(b,d,g,w|(h<<16),0)==-22 and bytes(b)==b"\xa5"*24
    assert header(None,1,1,0x10001,0)==-22
    rows["x11_header"]=2007
    deadline=lambda:time.monotonic_ns()+2_000_000_000
    a,b=pair()
    try:
        for size in [1,17,4096,65536]:
            raw=rng.randbytes(size);buf=C.create_string_buffer(size);b.sendall(raw)
            assert stream(a.fileno(),buf,size,0,deadline())==size and buf.raw==raw
            assert stream(a.fileno(),buf,size,1,deadline())==size
            received=b""
            while len(received)<size:received+=b.recv(size-len(received))
            assert received==raw
        flags=fcntl.fcntl(a,fcntl.F_GETFL)
        buf=C.create_string_buffer(4)
        def fragment():
            b.sendall(b"ab");time.sleep(.025);b.sendall(b"cd")
        th=threading.Thread(target=fragment);th.start()
        assert stream(a.fileno(),buf,4,0,deadline())==4 and buf.raw==b"abcd"
        th.join();assert fcntl.fcntl(a,fcntl.F_GETFL)==flags
        a.setblocking(False);flags=fcntl.fcntl(a,fcntl.F_GETFL)
        b.sendall(b"efgh");assert stream(a.fileno(),buf,4,0,deadline())==4 and buf.raw==b"efgh" and fcntl.fcntl(a,fcntl.F_GETFL)==flags
        t=time.monotonic_ns();buf=C.create_string_buffer(4)
        assert stream(a.fileno(),buf,4,0,t+30_000_000)==-110 and time.monotonic_ns()-t>=20_000_000
        # Partial frame must not extend absolute deadline.
        b.sendall(b"ab");assert stream(a.fileno(),buf,4,0,time.monotonic_ns()+30_000_000)==-110 and buf.raw[:2]==b"ab"
        assert stream(a.fileno(),buf,65537,0,deadline())==-22
        assert stream(a.fileno(),buf,4,2,deadline())==-22
        assert stream(-1,buf,4,0,deadline())==-9
        assert stream(a.fileno(),None,4,0,deadline())==-22
        assert stream(a.fileno(),buf,0,0,deadline())==0
        assert stream(a.fileno(),buf,4,0,time.monotonic_ns()-1)==-110
        assert stream(a.fileno(),buf,4,0,time.monotonic_ns()+61_000_000_000)==-22
        assert stream(a.fileno(),buf,4,0,0)==-22
        b.close();assert stream(a.fileno(),buf,4,0,deadline())==-32
        rows["socket_exact"]=21
    finally:a.close();b.close()
    # Exact earlier executable rebuilds against extended catalog.
    import tarfile,tempfile,subprocess,hashlib
    from build import ROOT
    base=(ROOT/"r30a/fixtures/graphics.pzc").read_bytes()
    cat=(HERE/"fixtures/surface.pzc").read_bytes()
    assert cat[24:24+56*25]==base[24:24+56*25]
    assert cat[24+56*28:24+56*28+len(base)-24-56*25]==base[24+56*25:]
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as tf,tempfile.TemporaryDirectory() as td:
        def member(name):return tf.extractfile(next(n for n in tf.getnames() if n==name or n.endswith("/"+name))).read()
        sdk=Path(td)/"sdk";sdk.write_bytes(member("bin/pz-sdk"));sdk.chmod(0o700)
        def rebuild(wire,expected):
            ln=struct.unpack_from("<I",wire,12)[0]
            new=wire[:12]+struct.pack("<I",len(cat))+wire[16:40]+cat+wire[40+ln:]
            p=subprocess.run([sdk,hashlib.sha256(cat).hexdigest()],input=new,capture_output=True,timeout=10)
            assert p.returncode==0 and p.stdout==expected
        for n in ("exportquery-v10","exportquery-v11","native-relay","service-probe","note-mirror","textcount","signal-panel","text-summary","text-fingerprint"):
            rebuild(member("requests/"+n+".pzs"),member("examples/"+n))
        rebuild((ROOT/"r30a/fixtures/graphics-demo.pzs").read_bytes(),(ROOT/"r30a/fixtures/graphics-demo").read_bytes())
        rows["legacy_exact_rebuilds"]=10
    return rows
if __name__=="__main__":
    rows=main();print(rows);Path(sys.argv[1]).write_text(json.dumps(rows,indent=2)+"\n")
