"""External ABI and application tests. No instruction generation."""
import ctypes as C, mmap, os, random, re, struct, subprocess as sp, sys
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec
root=Path(__file__).resolve().parent
spec=spec_from_file_location('old_oracle',root.parent/'r20/test.py')
old=module_from_spec(spec); spec.loader.exec_module(old)
old.test([root.parent/'r20b/crc',root/'stats'])
for name in ('stats','abi'):
    assert sp.check_output(['bash',root/'build.sh',name])==(root/name).read_bytes()
assert sp.run([root/'abi'],input=b'x').returncode==0
assert sp.run([root/'abi'],input=b'').returncode==1
print('Reproduction and extended native ABI / vector and scalar register / reader fixture PASS')
# Directly map the already-built, position-independent component bytes as RX.
# Offsets are inspected from the emitted image. No instruction bytes are generated.
image=(root/'stats').read_bytes()
assert image[0x10bc:0x10c3]==bytes.fromhex('48c70700000000')
assert image[0x10d8:0x10db]==bytes.fromhex('480132')
libc=C.CDLL(None,use_errno=True)
libc.mprotect.argtypes=(C.c_void_p,C.c_size_t,C.c_int)
libc.mprotect.restype=C.c_int
page=mmap.PAGESIZE
code=mmap.mmap(-1,len(image),prot=mmap.PROT_READ|mmap.PROT_WRITE)
code.write(image)
addr=C.addressof(C.c_char.from_buffer(code))
assert libc.mprotect(addr,len(image),mmap.PROT_READ|mmap.PROT_EXEC)==0
init=C.CFUNCTYPE(None,C.c_void_p)(addr+0x10bc)
consume=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_size_t,C.c_void_p)(addr+0x10d8)
ctx=(C.c_ubyte*40)()
cp=C.addressof(ctx)
assert cp%8==0
def reset(counts=(0,0,0),flag=0):
    C.memset(cp,0xa5,len(ctx))
    init(cp)
    assert bytes(ctx[:25])==bytes(25) and bytes(ctx[25:])==b'\xa5'*15
    struct.pack_into('<QQQB',ctx,0,*counts,flag)
def check(expected):
    assert struct.unpack_from('<QQQB',ctx,0)==expected
    assert bytes(ctx[25:])==b'\xa5'*15
ws=b'\x09\x0a\x0b\x0c\x0d '
pattern=re.compile(rb'[^\x09-\x0d\x20]+')
mask=(1<<64)-1
def oracle(data,counts=(0,0,0),flag=0):
    word=len(pattern.findall((b'a' if flag else b'')+data))-flag
    return ((counts[0]+len(data))&mask,(counts[1]+data.count(b'\n'))&mask,
            (counts[2]+word)&mask,int(data[-1] not in ws) if data else flag)
# Input ends exactly at PROT_NONE; detects vector overread, including zero-size.
guard=mmap.mmap(-1,page*3,prot=mmap.PROT_READ|mmap.PROT_WRITE)
ga=C.addressof(C.c_char.from_buffer(guard))
assert libc.mprotect(ga,page,0)==0
assert libc.mprotect(ga+page*2,page,0)==0
def guarded(data,at_end=True):
    p=ga+page*2-len(data) if at_end else ga+page
    if data:C.memmove(p,data,len(data))
    assert consume(p,len(data),cp)==0
    if data:assert C.string_at(p,len(data))==data
# Exhaust every 16-lane whitespace mask and both boundary states.
for bits in range(65536):
    data=bytes(10 if bits>>i&1 else 255 for i in range(16))
    for prior in (0,1):
        reset(flag=prior); guarded(data); check(oracle(data,flag=prior))
print('131072 whitespace-mask and carry-state cases PASS')
for value in range(256):
    for lane in range(16):
        data=b' '*lane+bytes([value])+b' '*(15-lane)
        reset(); guarded(data); check(oracle(data))
print('4096 all-byte/all-lane classifier cases PASS')
rng=random.Random(4581)
boundary=0
for n in list(range(65))+[127,128,129,255,256,257,511,512,513,4095,4096]:
    for prior in (0,1):
        for at_end in (False,True):
            data=rng.randbytes(n)
            counts=(mask-3,mask-1,mask)
            reset(counts,prior); guarded(data,at_end); check(oracle(data,counts,prior))
            boundary+=1
print(f'{boundary} guarded exact-length / tail / modular-counter cases PASS')
for _ in range(1000):
    data=rng.randbytes(rng.randrange(0,4097))
    if rng.randrange(3)==0:data=bytes(rng.choice(b'a\n \t\0') for _ in data)
    reset(); pos=0
    while pos<len(data):
        if rng.randrange(3)==0:guarded(b'')
        n=rng.randrange(1,129); guarded(data[pos:pos+n]);pos+=n
    check(oracle(data))
print('1000 randomized split sequences PASS')
