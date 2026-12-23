"""External direct-call ABI tests; map already-produced bytes RX."""
import ctypes as C,mmap,os,tempfile,random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from test import encode,frame,magic
root=Path(__file__).resolve().parent
data=(root/'pack').read_bytes()
def offset(signature):
    sig=bytes.fromhex(signature);p=data.find(sig,4096)
    assert p>=4096 and data.find(sig,p+1)==-1
    return p
code=mmap.mmap(-1,len(data),prot=mmap.PROT_READ|mmap.PROT_WRITE)
code.write(data);addr=C.addressof(C.c_char.from_buffer(code))
libc=C.CDLL(None,use_errno=True)
libc.mprotect.argtypes=(C.c_void_p,C.c_size_t,C.c_int)
libc.mprotect.restype=C.c_int
assert libc.mprotect(addr,len(data),mmap.PROT_READ|mmap.PROT_EXEC)==0
callback=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_size_t,C.c_void_p)
pack=C.CFUNCTYPE(C.c_int,C.c_int,C.c_int)(addr+offset('4154415541564157534881EC204400004189FC4189F5'))
parse=C.CFUNCTYPE(C.c_int,C.c_int,callback,C.c_void_p)(addr+offset('4154415541564157534881EC204400004189FC4989F5'))
read_fill=C.CFUNCTYPE(C.c_ssize_t,C.c_int,C.c_void_p,C.c_size_t)(addr+offset('4531C94989D04D85C0'))
write_all=C.CFUNCTYPE(C.c_int,C.c_int,C.c_void_p,C.c_size_t)(addr+offset('4989D04D85C00F8429000000B801000000'))
assert read_fill(-1,None,0)==0 and write_all(-1,None,0)==0
buf=C.create_string_buffer(8)
assert read_fill(-1,buf,8)==-1 and write_all(-1,buf,8)==1
with tempfile.TemporaryFile() as f:
    f.write(b'abc');f.seek(0)
    assert read_fill(f.fileno(),buf,8)==3 and buf.raw[:3]==b'abc'
    assert read_fill(f.fileno(),buf,8)==0
def one(seed):
    payload=random.Random(seed).randbytes(seed*1133)
    with tempfile.TemporaryFile() as a,tempfile.TemporaryFile() as b:
        a.write(payload);a.seek(0)
        assert pack(a.fileno(),b.fileno())==0
        b.seek(0);assert b.read()==encode(payload);b.seek(0)
        chunks=[];context=C.c_uint64(seed);ptr=C.addressof(context)
        @callback
        def receive(p,n,ctx):
            if ctx!=ptr or not 0<n<=16384:return 1
            chunks.append(C.string_at(p,n));return 0
        assert parse(b.fileno(),receive,ptr)==0
        assert b''.join(chunks)==payload and context.value==seed
        assert not b.read()
with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(one,range(64)))
with tempfile.TemporaryFile() as f:
    f.write(magic+frame(0,b'abc')+frame(1,b'def')+frame(2,b''));f.seek(0)
    seen=[]
    @callback
    def reject(p,n,ctx):
        seen.append(C.string_at(p,n));return 1
    assert parse(f.fileno(),reject,None)==1 and seen==[b'abc'] and f.tell()==27
print('64 concurrent direct pack/parse contexts, borrowed callback span/context, callback rejection offset, 6 fill/write status cases PASS')
