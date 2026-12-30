"""External R30-L reference model, corruption injection and process tests."""
import bisect
import ctypes as C
import fcntl
import mmap
import os
from pathlib import Path
import random
import resource
import signal
import struct
import subprocess
import sys
import tempfile
import zlib

D = Path(sys.argv[1])
P,U,Q = C.c_void_p,C.c_uint32,C.c_uint64
LIMIT = 8208
rng = random.Random(30247)


def native(index,*args):
    b = (D/f'{index}.bin').read_bytes()
    m = mmap.mmap(-1,len(b),prot=3)
    m.write(b)
    address = C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(address),Q(len(b)),5)==0
    fn = C.CFUNCTYPE(C.c_int64,*args)(address)
    fn.mapping = m
    return fn


check = native(247,P,Q,U)
lower = native(248,P,U,U)
apply = native(249,P,Q,P,Q,P,Q)
store = native(250,C.c_int,P,Q,P,Q)


def pack(*values):
    return struct.pack('<'+'I'*len(values),*values)


def seal(body):
    return body+pack(zlib.crc32(body))


def image(generation,records):
    return seal(b'PZD1'+pack(generation,len(records))+b''.join(pack(k,v) for k,v in sorted(records.items())))


def batch(gen,*ops):
    return pack(gen,len(ops))+b''.join(pack(*op) for op in ops)


def snapshots():
    b = image(31,{0:0,1:99,2**32-1:2**32-1})
    assert check(b,len(b),0)==31
    for bit in range(8*len(b)):
        broken = bytearray(b)
        broken[bit//8] ^= 1<<(bit%8)
        assert check(bytes(broken),len(b),0)==-22
    for bad in (b'',b[:-1],b+b'X',seal(b'PZD1'+pack(1,2,1,1,1,2)),
                seal(b'PZD1'+pack(1,2,5,1,3,3)),seal(b'PZD1'+pack(1,1025))):
        assert check(bad,len(bad),0)==-22
    assert check(None,16,0)==check(b,len(b),2)==-22
    table = sorted(rng.sample(range(2**32),1024))
    idx = b''.join(pack(k,0) for k in table)
    assert lower(None,0,1)==0 and lower(None,1,1)==lower(idx,1025,0)==-22
    for k in table+[0,2**32-1]+[rng.getrandbits(32) for _ in range(512)]:
        assert lower(idx,1024,k)==bisect.bisect_left(table,k)
    print('L: 320 single-bit corruptions refused, 1538 indexed lookups passed')


def transactions():
    model = {}
    gen = 0
    out = C.create_string_buffer(LIMIT)
    for _ in range(800):
        old = image(gen,model)
        ops = []
        next_model = model.copy()
        for __ in range(rng.randrange(1,16)):
            k = rng.randrange(120)
            val = rng.getrandbits(32)
            op = rng.choice((1,2,4) if k in next_model else (1,3))
            if op==4:val=next_model[k]
            elif op==2:del next_model[k];val=0
            else:next_model[k]=val
            ops.append((op,k,val))
        req = batch(gen,*ops)
        before = bytes(bytearray(old))
        n = apply(old,len(old),req,len(req),out,LIMIT)
        assert n>0 and out[:n]==image(gen+1,next_model) and old==before
        gen+=1
        model=next_model
    old = image(1,{1:2})
    def run(req,cap=LIMIT,base=old):
        return apply(base,len(base),req,len(req),out,cap)
    for req,code in [(batch(1),-22),(batch(1,(3,1,44)),-17),(batch(1,(4,1,5)),-11),
                     (batch(1,(1,3,0),(2,7,0)),-2),(batch(1,(7,1,2)),-22),
                     (batch(1,(2,1,1)),-22),(batch(2,(1,1,4)),-11)]:
        assert run(req)==code
    q = batch(1,(1,1,2))
    assert run(q,cap=LIMIT-1)==run(q[:-1])==run(q+b'X')==-22
    assert run(batch(2**32-1,(1,1,0)),base=image(2**32-1,{}))==-75
    assert run(batch(1,(1,1024,0)),base=image(1,dict(enumerate(range(1024)))))==-28
    shadow = C.create_string_buffer(old,LIMIT)
    assert apply(shadow,len(old),q,len(q),shadow,LIMIT)==-22 and shadow[:len(old)]==old
    print('L: 800 model-based transactions and stale, duplicate, overflow, alias and capacity refusals passed')


def persistence(root):
    fd = os.open(root,os.O_RDONLY|os.O_DIRECTORY)
    def run(request,expected=0):
        def inherit():
            os.dup2(fd,3)
            if expected<0:resource.setrlimit(resource.RLIMIT_FSIZE,(17,17))
        p = subprocess.run([D/'pz-db'],input=request,capture_output=True,
                           pass_fds=tuple({3,fd}),preexec_fn=inherit,timeout=4)
        assert p.returncode==expected and (expected==0 or not p.stdout),(p.returncode,p.stderr)
        return p.stdout
    get = lambda key: pack(0,key)
    scan = pack(1)
    tx = lambda gen,*ops:pack(2)+batch(gen,*ops)
    a,b,stage = [root/s for s in ('table.a','table.b','.pz-stage')]
    out = C.create_string_buffer(LIMIT)
    try:
        assert store(fd,scan,4,out,LIMIT-1)==store(-100,scan,4,out,LIMIT)==-22
        assert run(scan)==image(0,{}) and not list(root.iterdir())
        assert run(tx(0,(1,0,1),(1,7,3)))==image(1,{0:1,7:3})
        assert run(get(7))==pack(1,3)
        for bad in (get(3),b'',pack(9),scan+pack(0),tx(0,(1,7,42)),tx(1,(1,7,6),(4,7,99))):
            run(bad,1)
        assert run(scan)==b.read_bytes()==image(1,{0:1,7:3}) and not a.exists()
        fcntl.flock(fd,fcntl.LOCK_EX)
        try:assert store(fd,scan,4,out,LIMIT)==-11
        finally:fcntl.flock(fd,fcntl.LOCK_UN)
        change=tx(1,(4,7,3),(2,0,0),(1,7,42))
        run(change,-signal.SIGXFSZ)
        assert stage.stat().st_size==17 and run(scan)==image(1,{0:1,7:3})
        assert run(change)==image(2,{7:42}) and not stage.exists()
        assert run(tx(2,(1,3,87)))==image(3,{3:87,7:42})
        saved=b.read_bytes()
        for damaged in (saved[:-1],saved+b'\0',saved[:14]+bytes([saved[14]^1])+saved[15:],image(4,{9:9})):
            b.write_bytes(damaged)
            assert run(scan)==image(2,{7:42})
        assert run(tx(2,(1,5,55)))==image(3,{5:55,7:42})
        a.write_bytes(b'bad')
        b.write_bytes(b'bad')
        assert store(fd,scan,4,out,LIMIT)==-74
        run(tx(0,(1,1,0)),1)
        assert a.read_bytes()==b.read_bytes()==b'bad'
        a.unlink();b.unlink()
        a.symlink_to(root/'unrelated')
        run(scan,1)
        a.unlink()
        values={}
        for gen in range(4):
            keys=range(256*gen,256*(gen+1))
            additions=[(3,k,2*k) for k in reversed(keys)]
            values.update({k:2*k for k in keys})
            assert run(tx(gen,*additions))==image(gen+1,values)
        run(tx(4,(1,1024,1)),1)
        assert run(scan)==image(4,values)
        assert run(get(1023))==pack(4,2046)
        print('L: native restarts, abort, lock contention, real SIGXFSZ, fallback, corruption refusal and full 1024-record database passed')
    finally:os.close(fd)


snapshots()
transactions()
with tempfile.TemporaryDirectory() as tmp:
    persistence(Path(tmp))
