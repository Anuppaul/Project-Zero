"""Direct native store ABI tests, with already-produced bytes mapped RX."""
import ctypes as C,mmap,os,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from test import check,state
root=Path(__file__).resolve().parent
data=(root/'commit').read_bytes()
def offset(signature):
    sig=bytes.fromhex(signature);p=data.find(sig,4096)
    assert p>=4096 and data.find(sig,p+1)==-1
    return p
code=mmap.mmap(-1,len(data),prot=mmap.PROT_READ|mmap.PROT_WRITE)
code.write(data);addr=C.addressof(C.c_char.from_buffer(code))
libc=C.CDLL(None,use_errno=True);libc.mprotect.argtypes=(C.c_void_p,C.c_size_t,C.c_int)
libc.mprotect.restype=C.c_int
assert libc.mprotect(addr,len(data),mmap.PROT_READ|mmap.PROT_EXEC)==0
cb=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_size_t,C.c_void_p)
commit=C.CFUNCTYPE(C.c_int,C.c_char_p,C.c_int)(addr+offset('4154415541564189F5'))
get=C.CFUNCTYPE(C.c_int,C.c_char_p,cb,C.c_void_p)(addr+offset('4154415541564989F54989D6'))
def countfd():return len(os.listdir('/proc/self/fd'))
# Warm ctypes/libffi callback initialization before counting process descriptors.
@cb
def warmup(p,n,ctx):return 0
assert warmup(None,0,None)==0
before=countfd()
with tempfile.TemporaryDirectory() as td:
    path=os.fsencode(td);old=b'a'*65537;new=b'b'*32769
    with tempfile.TemporaryFile() as src:
        src.write(old);src.seek(0)
        assert commit(path,src.fileno())==0
        assert src.fileno()>=0 and src.tell()==len(old)
    parts=[];tag=C.c_uint64(2121);ptr=C.addressof(tag)
    @cb
    def receive(p,n,ctx):
        if ctx!=ptr or not 0<n<=16384:return 1
        parts.append(C.string_at(p,n))
        # Publish a new generation while old open descriptor is borrowed.
        if len(parts)==1:check('commit',td,new)
        return 0
    assert get(path,receive,ptr)==0 and b''.join(parts)==old and tag.value==2121
    state(td,new)
    @cb
    def reject(p,n,ctx):return 1
    for _ in range(64):assert get(path,reject,None)==1
    @cb
    def accept(p,n,ctx):return 0
    for _ in range(64):assert get(path,accept,None)==0
    def writer(i):
        with tempfile.TemporaryFile() as f:
            payload=bytes([i])*16385;f.write(payload);f.seek(0)
            assert commit(path,f.fileno())==0
    with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(writer,range(1,17)))
    assert get(path,accept,None)==0
assert countfd()==before,(before,countfd())
print('Native reusable commit/get ABI: borrowed fd/context, snapshot across publication, 128 repeated callbacks, 16 concurrent commits and no fd leak PASS')
