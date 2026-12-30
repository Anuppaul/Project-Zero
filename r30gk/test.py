"""External checks of the catalog machine bytes."""
import ctypes as C, mmap, random, struct, subprocess, sys
from pathlib import Path
D=Path(sys.argv[1])
P=C.c_void_p;U=C.c_uint32;Q=C.c_uint64
maps=[]
def load(i,*args):
    b=(D/f'{i}.bin').read_bytes()
    m=mmap.mmap(-1,len(b),prot=3);m.write(b);maps.append(m)
    p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0
    return C.CFUNCTYPE(C.c_int64,*args)(p)
r=random.Random(305)
def animation():
    tick=load(225,P,U,Q,U,U);lerp=load(226,U,U,U)
    st=(Q*4)()
    assert tick(None,1,0,1,2)==-22
    for d,p in [(0,1),(1,0),(4,6)]:
        assert tick(st,1,2**64-3,d,p)==-22 and not any(st)
    assert tick(st,3,0,0,0)==-22 and lerp(0,4,65537)==-22
    for _ in range(2000):
        start=r.randrange(2**60);d=r.randrange(1,2**32);p=r.randrange(1,2**30)
        assert tick(st,1,start,d,p)==0
        due=min(p,d);before=bytes(st)
        assert tick(st,0,start-1,0,0)==-22 and bytes(st)==before
        for t in sorted([0,due-1,due,d,d+3,*[r.randrange(d) for i in range(5)]]):
            phase=65537
            if due and t>=due:
                phase=min(65536,t*65536//d)
                due=min((t//p+1)*p,d) if t<d else 0
            assert tick(st,0,start+t,0,0)==phase and st[1]==(start+due if due else 0)
        assert tick(st,1,start,d,p)==0 and tick(st,2,start,0,0)==65538 and tick(st,0,start+d,0,0)==65537
    for t in range(65537):
        a,b=r.getrandbits(32),r.getrandbits(32)
        assert lerp(a,b,t)==(a*(65536-t)+b*t)//65536
    print('G: 2000 timeline traces, all 65537 interpolation phases and refusals passed')
def paint():
    import zlib
    area=load(227,U,U,U,U);blur=load(228,P,U);fetch=load(229,P,U,U,U,U)
    def coverage(x,y,ro,ri):
        return 16*sum(ri**2<=(x+i)**2+(y+j)**2<ro**2 for i in (-3,-1,1,3) for j in (-3,-1,1,3))
    for _ in range(2048):
        x,y=r.randint(-8192,8192),r.randint(-8192,8192);ro=r.randint(1,8192);ri=r.randrange(ro)
        assert area(x,y,ro,ri)==coverage(x,y,ro,ri)
        s=(C.c_uint16*9)(*[r.randrange(257) for _ in range(9)])
        assert blur(s,6)==(sum(s)+4)//9
    assert area(0,0,2,2)==area(-8193,0,1,0)==area(0,0,8193,0)==-22
    s[3]=257
    assert blur(s,6)==blur(s,5)==blur(None,6)==-22
    tile=(U*64)(*range(64))
    for op in range(8):
        for x in range(8):
            for y in range(8):
                u,v=(y,x) if op&1 else (x,y)
                assert fetch(tile,8,x,y,op)==(7-u if op&2 else u)+8*(7-v if op&4 else v)
    assert fetch(None,1,0,0,0)==fetch(tile,8,8,0,0)==fetch(tile,8,0,0,8)==-22
    raw=subprocess.check_output([D/'paint'],timeout=4)
    assert len(raw)==196608
    def mix(a,b,t):
        return sum((((a>>k&255)*(256-t)+(b>>k&255)*t)//256)<<k for k in (0,8,16))
    m=[coverage(x*8-1020,y*8-764,565,394) for y in range(192) for x in range(256)]
    scan=bytearray()
    for i,(got,) in enumerate(struct.iter_unpack('<I',raw)):
        y,x=divmod(i,256)
        if x==0:scan.append(0)
        shade=(sum(m[i-(6+j)*256-4-k] for j in (-1,0,1) for k in (-1,0,1))+4)//9 if x>=5 and y>=7 else 0
        c=mix(0xfcf6ef,0x132642,shade//4)
        c=mix(c,0x177c70 if (7-y-2*x)%8<4 else 0x2b9682,m[i])
        c=mix(c,0xec974b,coverage(x*8-1020,y*8-764,234,0))
        assert got==c,(x,y,hex(got),hex(c))
        scan.extend(got.to_bytes(3,'big'))
    def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
    Path(sys.argv[2]).write_bytes(bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',256,192,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b''))
    print('H: 49152 native pixels, 2048 masks and blur kernels, 512 transformed samples and refusals passed')
animation();paint()
def library():
    utf=load(231,P,Q);total=load(232,P,Q);insert=load(233,P,U,U,U)
    move=load(234,P,P,Q);wire=load(235,P,Q,U,U);find=load(236,P,Q,U)
    for i in range(0x110000):
        if 0xd800<=i<=0xdfff:continue
        b=chr(i).encode();assert utf(b,len(b))==(len(b)<<32)|i
    def enc(n):
        b=bytearray()
        while n>=128:b.append(n%128+128);n>>=7
        return b+bytes([n])
    for i in [0,127,128,16383,16384,2**32-1]+[r.getrandbits(32) for _ in range(5000)]:
        b=enc(i);s=C.create_string_buffer(5)
        assert wire(s,5,i,0)==len(b) and s.raw[:len(b)]==b
        assert wire(s,len(b),0,1)==(len(b)<<32)|i
        assert wire(s,len(b)-1,0,1)==-22
    for b in (b'\x80\0',b'\xff'*5,b'\x80'*4+b'\x10'):
        assert wire(b,len(b),0,1)==-22
    for _ in range(1500):
        a=bytearray(r.randbytes(128));s=(C.c_char*128).from_buffer(a)
        i,j,n=[r.randrange(64) for k in range(3)]
        ref=a[:];ref[i:i+n]=a[j:j+n]
        assert move(C.byref(s,i),C.byref(s,j),n)==n and a==ref
        assert find(s,128,n)==ref.find(n)%129
    v=(U*100)();assert total(None,0)==0
    for i,value in enumerate(r.sample(range(2**32),100)):
        assert insert(v,i,100,value)==i+1 and insert(v,i+1,100,value)==i+1
        assert list(v[:i+1])==sorted(v[:i+1]) and total(v,i+1)==sum(v[:i+1])
    assert insert(v,100,100,int(not v[0]))==-28
    assert move(None,v,2)==find(None,1,2)==total(None,4)==wire(None,4,0,0)==-22
    for text in ['', 'English বাংলা\nপরীক্ষা', 'a\0b\n', 'x'*1024, ''.join(map(chr,range(256)))]:
        b=text.encode();s=sorted(set(map(ord,text)))
        out=subprocess.check_output([D/'text-index'],input=b,timeout=2)
        assert out==struct.pack('<IIQ',b.find(b'\n')%(len(b)+1),len(s),sum(s))+b''.join(map(enc,s))
    for b in (b'\x80',b'\xc0\xaf',b'\xe0\x80\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xf0\x90',b'a'*1025):
        p=subprocess.run([D/'text-index'],input=b,capture_output=True,timeout=2)
        assert p.returncode==1 and p.stdout==b''
    print('I: 1112064 scalars, 5006 varints, 1500 moves and searches, sorted set and 12 application cases passed')
library()
def files():
    import os,tempfile,resource,signal
    leaf=load(237,P);op=load(238,C.c_int,U,P,Q);put=load(239,C.c_int,P,P,Q);recover=load(240,C.c_int)
    for name in [None,b'',b'.',b'..',b'../test',b'/',b'/tmp',b'a/b',b'a\\b',b'.pz-stage',b'x'*64,b'\xff']:
        assert leaf(name)==-22
    assert leaf(b'x'*63)==63
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp);root=base/'private';root.mkdir()
        outside=base/'normal';outside.write_bytes(b'keep')
        (root/'link').symlink_to(outside);(root/'up').symlink_to(base)
        fd=os.open(root,os.O_DIRECTORY|os.O_RDONLY)
        try:
            assert op(fd,1,b'link',0)<0 and op(fd,0,b'up',0)<0
            assert op(fd,0,b'..',0)==put(fd,b'../normal',b'a',1)==-22
            assert op(fd,4,b'child',0)==0
            child=op(fd,0,b'child',0);assert child>=0
            try:
                assert put(child,b'file',b'first',5)==0
                old=op(child,1,b'file',0);assert old>=0
                assert put(child,b'file',b'new',3)==0
                assert os.read(old,64)==b'first';os.close(old)
                assert (root/'child/file').read_bytes()==b'new'
                assert op(child,3,b'file',0)==0
            finally:os.close(child)
            assert op(fd,5,b'child',0)==0
            assert put(fd,b'link',b'x',1)==0 and outside.read_bytes()==b'keep'
            assert put(fd,b'x',None,1)==put(fd,b'x',b'',65537)==-22
            assert put(fd,b'x',None,0)==0 and (root/'x').stat().st_size==0
            (root/'.pz-stage').symlink_to(outside)
            assert put(fd,b'x',b'x',1)==-17 and recover(fd)==0 and outside.read_bytes()==b'keep'
            assert op(fd,9,b'x',0)==op(fd,2,None,8)==recover(-100)==-22
        finally:os.close(fd)
        def run(b,interrupt=False):
            def setup():
                if interrupt:resource.setrlimit(resource.RLIMIT_FSIZE,(17,17))
            directory=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
            try:
                def inherit():
                    os.dup2(directory,3)
                    setup()
                return subprocess.run([D/'snapshot'],input=b,capture_output=True,pass_fds=tuple({3,directory}),preexec_fn=inherit,timeout=3)
            finally:os.close(directory)
        dest=root/'index.bin'
        assert run(b'Sold').returncode==0 and dest.read_bytes()==b'old'
        assert run(b'S'+b'a'*4096,True).returncode==-signal.SIGXFSZ
        assert dest.read_bytes()==b'old' and (root/'.pz-stage').stat().st_size==17
        assert run(b'Sthird').returncode==1 and dest.read_bytes()==b'old'
        assert run(b'R').returncode==run(b'R').returncode==0
        assert dest.read_bytes()==b'old' and not (root/'.pz-stage').exists()
        blob=r.randbytes(65536)
        assert run(b'S'+blob).returncode==0 and dest.read_bytes()==blob
        assert run(b'S'+blob+b'x').returncode==1 and dest.read_bytes()==blob
        rows=run(b'L').stdout;names=set()
        while rows:
            n=struct.unpack_from('<H',rows,16)[0];assert 19<n<=len(rows)
            names.add(rows[19:n].split(b'\0')[0]);rows=rows[n:]
        assert names=={b'.',b'..',b'x',b'up',b'link',b'index.bin'}
        assert run(b'Rjunk').returncode==run(b'').returncode==1
    print('J: directory traversal, symlink refusals, snapshots, real SIGXFSZ interruption, recovery, max payload and listing passed')
files()
