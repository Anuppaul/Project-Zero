"""Independent wire oracle, resolver guard checks, integration and negative tests."""
import pathlib,struct,ctypes as C,mmap,json,subprocess as sp,tempfile,socket,random,os,time
from check_catalog import check
R=pathlib.Path(__file__).resolve().parent;MAX=1048576
def fnv(data):
    h=14695981039346656037
    for b in data:h=((h^b)*1099511628211)&0xffffffffffffffff
    return h
def pack(data):return struct.pack('<Q',len(data))+data
def expected(data):return struct.pack('<QQ',len(data),fnv(data))+data
def hdr(n,kind=1):return b'PZE1'+bytes((1,kind,0,0))+struct.pack('<Q',n)
def ack(data):return hdr(len(data),2)+struct.pack('<Q',fnv(data))
def readall(sock):
    sock.settimeout(2);out=bytearray()
    while x:=sock.recv(65536):out.extend(x)
    return bytes(out)
def run(args,source,path=R/'exchange'):
    return sp.run([path,*args],input=source,capture_output=True,timeout=5)
def cli():
    rng=random.Random(2211)
    sizes=(0,1,7,4095,4096,4097,65536,MAX-1,MAX)
    data=[rng.randbytes(n) for n in sizes]
    outputs=[expected(d) for d in data]
    for args in ([],['a'],['b'],['f']):
        for d,out in zip(data,outputs):
            p=run(args,pack(d));assert (p.returncode,p.stdout,p.stderr)==(0,out,b''),(args,len(d),p.returncode)
    malformed=[b'',b'\x00'*7,struct.pack('<Q',MAX+1),struct.pack('<Q',2**64-1),struct.pack('<Q',4)+b'abc',pack(b'abc')+b'x',pack(b'')+b'x']
    for args in ([],['a'],['b'],['f']):
        for d in malformed:
            p=run(args,d);assert (p.returncode,p.stdout)==(1,b''),(args,d)
    for args in ([''],['x'],['aa'],['a','f'],['--help']):
        p=run(args,pack(b'abc'));assert (p.returncode,p.stdout)==(1,b'')
    # Verify no output or partial success before exact EOF; delay local source beyond network budget.
    p=sp.Popen([R/'exchange'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
    try:
        p.stdin.write(pack(b'fragmented')[:3]);p.stdin.flush();time.sleep(1.1);assert p.poll() is None
        p.stdin.write(pack(b'fragmented')[3:]);p.stdin.close()
        assert p.wait(timeout=4)==0 and p.stdout.read()==expected(b'fragmented')
    finally:
        if p.poll() is None:p.kill();p.wait()
    image=(R/'network-sdk.bin').read_bytes();elf=(R/'exchange').read_bytes()
    assert elf.endswith(image)
    start=len(elf)-len(image)
    # Each corrupt fixture changes only metadata bytes. Never execute modified code payload.
    with tempfile.TemporaryDirectory() as d:
        f=pathlib.Path(d)/'reject'
        for i in (0,8,12,16,20,24,28,32,40,44,80,88,92,159):
            a=bytearray(elf);a[start+i]^=1;f.write_bytes(a);f.chmod(0o755)
            p=run([],pack(b'abc'),f);assert (p.returncode,p.stdout)==(3,b''),(i,p.returncode)
    print('CLI: 36 valid exchanges, 28 malformed framing, 5 invalid invocations, delayed fragmented input, 14 malformed embedded catalogs passed')
def raw():
    image=(R/'network-sdk.bin').read_bytes();manifest=json.loads((R/'catalog.json').read_text());exports=check(image,manifest)
    # Independent offline provenance checker: damaged metadata, padding, component bytes, length, manifest.
    offline=0
    for off in (0,8,16,20,32,40,80,88,159,160,4373,4384,5358,5360,len(image)-1):
        d=bytearray(image);d[off]^=1
        try:check(bytes(d),manifest)
        except ValueError:offline+=1
        else:raise AssertionError(off)
    for d in (image[:-1],image+b'\0'):
        try:check(d,manifest)
        except ValueError:offline+=1
        else:raise AssertionError('length')
    badmanifest=dict(manifest,sha256='0'*64)
    try:check(image,badmanifest)
    except ValueError:offline+=1
    else:raise AssertionError('manifest')
    libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];libc.munmap.argtypes=[C.c_void_p,C.c_size_t]
    page=mmap.PAGESIZE;assert page==4096
    def rx(data):
        m=mmap.mmap(-1,len(data),prot=3);m.write(data)
        addr=C.addressof(C.c_char.from_buffer(m));assert libc.mprotect(addr,len(data),5)==0
        return m,addr
    res,rp=rx((R/'resolver.bin').read_bytes());resolve=C.CFUNCTYPE(C.c_void_p,C.c_void_p,C.c_size_t,C.c_uint32,C.c_uint32)(rp)
    # Catalog ends exactly at a guard page, including metadata-only rejection tests.
    gm=mmap.mmap(-1,page*4,prot=3);g=C.addressof(C.c_char.from_buffer(gm));base=g+3*page-len(image)
    C.memmove(base,image,len(image));assert libc.mprotect(g,page,0)==libc.mprotect(g+3*page,page,0)==0
    assert libc.mprotect(g+page,2*page,1)==0
    for e in exports:assert resolve(base,len(image),e['id'],1)==base+e['offset']
    n=0
    for eid in (0,6,2**32-1):
        assert not resolve(base,len(image),eid,1);n+=1
    for ver in (0,2,2**32-1):
        assert not resolve(base,len(image),1,ver);n+=1
    for length in (0,1,159,len(image)-1,len(image)+1,2**64-1):
        assert not resolve(base,length,1,1);n+=1
    assert not resolve(None,len(image),1,1);n+=1
    assert not resolve(2**64-100,len(image),1,1);n+=1
    assert not resolve(g,len(image)-1,1,1);n+=1 # unreadable pointer rejected before access due to wrong span
    scratch=C.create_string_buffer(image)
    for i in range(160):
        scratch[i]=bytes((image[i]^1,))
        for eid in range(1,6):
            assert not resolve(C.addressof(scratch),len(image),eid,1);n+=1
        scratch[i]=bytes((image[i],))
    # Header-only native resolution is intentionally NOT a payload authenticator.
    # Alter a payload byte, assert structural lookup succeeds, never execute it.
    scratch[160]=bytes((image[160]^1,))
    assert resolve(C.addressof(scratch),len(image),1,1)==C.addressof(scratch)+160
    print(f'Catalog: 5 guard-backed valid exports; {n} native rejection checks; {offline} offline integrity negatives; payload mutation structurally resolves but is never executed')
    # Map the authenticated catalog RX; only execute original bytes, not malformed buffers.
    m,bp=rx(image)
    def export(eid,typ):return typ(resolve(bp,len(image),eid,1))
    boot=export(1,C.CFUNCTYPE(C.c_void_p,C.c_void_p,C.c_int))
    INIT=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_size_t)
    STEP=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_int)
    ri,rs,ci,cs=[export(i,INIT if i in (2,4) else STEP) for i in range(2,6)]
    vdso=int(next(l for l in pathlib.Path('/proc/self/maps').read_text().splitlines() if l.endswith('[vdso]')).split('-')[0],16)
    stack=(C.c_uint64*10)(1,1,0,0,6,4096,33,vdso,0,0)
    sdk=boot(C.addressof(stack),2);assert sdk
    # Test resolved entries with independent external wire peers, both directions.
    got=0
    try:
        for data in (b'',b'abc\x00xyz',bytes(range(256))*16):
            buf=C.create_string_buffer(MAX);state=C.create_string_buffer(128)
            a,b=socket.socketpair()
            with a,b:
                assert ri(state,sdk,a.fileno(),buf,MAX)==0
                b.sendall(hdr(len(data))+data);b.shutdown(socket.SHUT_WR)
                for _ in range(10):
                    phase=rs(state,sdk,1)
                    if phase>=5:break
                assert phase==5 and readall(b)==ack(data) and buf.raw[:len(data)]==data;got+=1
            a,b=socket.socketpair();body=C.create_string_buffer(data or b'\0')
            with a,b:
                assert ci(state,sdk,a.fileno(),body,len(data))==0
                for _ in range(10):
                    phase=cs(state,sdk,1)
                    if phase==3:break
                assert phase==3 and readall(b)==hdr(len(data))+data
                b.sendall(ack(data));b.shutdown(socket.SHUT_WR)
                assert cs(state,sdk,1)==4 and cs(state,sdk,1)==5;got+=1
        # Reject malformed or truncated request/receipt via dynamically resolved engines.
        data=b'abc';body=C.create_string_buffer(data);buf=C.create_string_buffer(MAX);state=C.create_string_buffer(128)
        for wire in (b'',b'BAD!'+hdr(3)[4:],hdr(3)+b'ab',hdr(3)+data+b'x',hdr(MAX+1)):
            a,b=socket.socketpair()
            with a,b:
                assert ri(state,sdk,a.fileno(),buf,MAX)==0
                if wire:b.sendall(wire)
                b.shutdown(socket.SHUT_WR)
                for _ in range(10):
                    phase=rs(state,sdk,1)
                    if phase>=5:break
                assert phase==6 and rs(state,sdk,1)==6;got+=1
        for wire in (b'',ack(data)[:-1],ack(data)+b'x',ack(b'abd'),ack(b'longer')):
            a,b=socket.socketpair()
            with a,b:
                assert ci(state,sdk,a.fileno(),body,len(data))==0
                for _ in range(10):
                    phase=cs(state,sdk,1)
                    if phase==3:break
                assert phase==3 and readall(b)==hdr(len(data))+data
                if wire:b.sendall(wire)
                b.shutdown(socket.SHUT_WR)
                for _ in range(10):
                    phase=cs(state,sdk,1)
                    if phase>=5:break
                assert phase==6 and cs(state,sdk,1)==6;got+=1
        # Invalid transport and no-ready deadline through both resolved functions.
        for init,step,ptr,length in ((ri,rs,buf,MAX),(ci,cs,body,len(data))):
            a,b=socket.socketpair(type=socket.SOCK_DGRAM)
            with a,b:assert init(state,sdk,a.fileno(),ptr,length)==-1;assert step(state,sdk,1)==6;got+=1
        s1=C.create_string_buffer(128);s2=C.create_string_buffer(128)
        a,b=socket.socketpair();c,d=socket.socketpair()
        with a,b,c,d:
            assert ri(s1,sdk,a.fileno(),buf,MAX)==0 and ci(s2,sdk,c.fileno(),body,len(data))==0
            assert rs(s1,sdk,0)==cs(s2,sdk,0)==0
            time.sleep(1.04);assert rs(s1,sdk,0)==cs(s2,sdk,0)==6;got+=2
    finally:assert libc.munmap(sdk,page)==0
    print(f'Resolved shared-SDK exports: {got} independent wire/negative/transport/deadline checks passed')
if __name__=='__main__':raw();cli()
