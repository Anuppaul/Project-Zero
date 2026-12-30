"""Independent external oracle and actual amd64 native callable verification.
No compiler or assembler; executable mapping is made RX before calling."""
import ctypes as C, hashlib, mmap, random, statistics, struct, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
U64=(1<<64)-1
SZ=1056
H=struct.Struct('<8sIIQQ')
R=struct.Struct('<QQIIQ')
D=struct.Struct('<QQII')
MAGIC=b'PZOSQ001'
lib=C.CDLL(None,use_errno=True)
lib.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];lib.mprotect.restype=C.c_int

def image_bytes(records,seq):
    return H.pack(MAGIC,32,len(records),seq,0)+b''.join(R.pack(*r) for r in records)+bytes(32*(32-len(records)))

def guard_span(n):
    p=mmap.PAGESIZE
    mm=mmap.mmap(-1,3*p,prot=mmap.PROT_READ|mmap.PROT_WRITE)
    addr=C.addressof(C.c_char.from_buffer(mm))
    assert lib.mprotect(addr,p,0)==0
    assert lib.mprotect(addr+2*p,p,0)==0
    return mm,addr+2*p-n

def main():
    data=Path(sys.argv[1] if len(sys.argv)>1 else HERE/'schedule.bin').read_bytes()
    print('SHA256', hashlib.sha256(data).hexdigest(), len(data),'bytes',flush=True)
    code=mmap.mmap(-1,mmap.PAGESIZE,prot=mmap.PROT_READ|mmap.PROT_WRITE);code.write(data)
    addr=C.addressof(C.c_char.from_buffer(code));assert lib.mprotect(addr,mmap.PAGESIZE,mmap.PROT_READ|mmap.PROT_EXEC)==0
    fn=C.CFUNCTYPE(C.c_int64,*([C.c_uint64]*6))(addr)
    sm,s=guard_span(SZ); dm,d=guard_span(24); om,o=guard_span(32)
    C.memmove(s,image_bytes([],1),SZ)
    assert fn(s,SZ,0,0,0,0)==0
    rng=random.Random(0x3101)
    rec=[];seq=1;counts={k:0 for k in ['enqueue','take','cancel','validate','errors','changed','full','duplicate','missing','overflow']}
    def test(op,arg=0,arg_size=0,result=0,status=0,expect=None):
        before=C.string_at(s,SZ); out0=bytes([0xA5])*32;C.memmove(o,out0,32)
        actual=fn(s,SZ,op,arg,arg_size,result)
        assert actual==status,(op,arg,arg_size,actual,status,rec)
        now=C.string_at(s,SZ);out=C.string_at(o,32)
        if status:
            assert now==before and out==out0
            counts['errors']+=1
        else:
            assert now==image_bytes(rec,seq)
            assert out==(expect if expect is not None else out0)
            counts['changed']+=now!=before
        assert fn(s,SZ,0,0,0,0)==0
    # Explicit order and unsigned max-time checks.
    for ident,ready,priority in [(10,9,1),(20,2,3),(30,2,1),(40,2,1),(50,U64,0)]:
        C.memmove(d,D.pack(ident,ready,priority,0),24);rec.append((ident,ready,priority,0,seq));seq+=1
        test(1,d,24);counts['enqueue']+=1
    for instant,ident in [(2,30),(2,40),(2,20),(9,10),(U64,50)]:
        r=next(x for x in rec if x[0]==ident);rec.remove(r);test(2,instant,0,o,0,R.pack(*r));counts['take']+=1
    test(2,0,0,o,-2);counts['missing']+=1
    # Capacity and sequence overflow checks.
    for ident in range(1,33):
        C.memmove(d,D.pack(ident,100,7,0),24);rec.append((ident,100,7,0,seq));seq+=1;test(1,d,24);counts['enqueue']+=1
    C.memmove(d,D.pack(90,0,0,0),24);test(1,d,24,0,-28);counts['full']+=1
    C.memmove(d,D.pack(32,0,0,0),24);test(1,d,24,0,-17);counts['duplicate']+=1
    for ident in rng.sample(range(1,33),32):
        rec.remove(next(x for x in rec if x[0]==ident));test(3,ident);counts['cancel']+=1
    C.memmove(s,image_bytes([],U64),SZ);seq=U64
    C.memmove(d,D.pack(U64,U64,7,0),24);test(1,d,24,0,-75);counts['overflow']+=1
    # Random queue/dispatch independent reference, high unsigned values included.
    seq=1;rec=[];C.memmove(s,image_bytes([],1),SZ)
    for trial in range(25000):
        op=rng.choices([0,1,2,3],[1,9,4,3])[0]
        if op==0: test(0);counts['validate']+=1
        elif op==1:
            ident=rng.choice([1,U64,rng.randint(1,90)])
            tick=rng.choice([0,U64,rng.randint(0,200),rng.getrandbits(64)])
            pri=rng.randrange(8);C.memmove(d,D.pack(ident,tick,pri,0),24)
            if any(x[0]==ident for x in rec): test(1,d,24,0,-17);counts['duplicate']+=1
            elif len(rec)==32:test(1,d,24,0,-28);counts['full']+=1
            else: rec.append((ident,tick,pri,0,seq));seq+=1;test(1,d,24);counts['enqueue']+=1
        elif op==2:
            instant=rng.choice([0,U64,rng.randint(0,200),rng.getrandbits(64)])
            candidates=[x for x in rec if x[1]<=instant]
            if not candidates:test(2,instant,0,o,-2);counts['missing']+=1
            else:
                r=min(candidates,key=lambda x:(x[2],x[1],x[4]));rec.remove(r);test(2,instant,0,o,0,R.pack(*r));counts['take']+=1
        else:
            ident=rng.choice([1,U64,rng.randint(1,90)]+[x[0] for x in rec])
            r=next((x for x in rec if x[0]==ident),None)
            if r is None:test(3,ident,0,0,-2);counts['missing']+=1
            else:rec.remove(r);test(3,ident);counts['cancel']+=1
    print('PASS 25,000 seeded operations + capacity, sequence, explicit ordering; counts',counts,flush=True)
    # Invalid tables: independent nonoverlap and no modification of state/output.
    valid=image_bytes([(1,0,7,0,1),(2,U64,0,0,2)],3)
    malformed=[]
    for off,val,fmt in [(0,0,'Q'),(8,31,'I'),(12,33,'I'),(16,0,'Q'),(24,1,'Q'),(32,0,'Q'),(48,8,'I'),(52,1,'I'),(56,0,'Q'),(64,1,'Q'),(88,1,'Q'),(88,3,'Q'),(96,1,'Q')]:
        b=bytearray(valid);struct.pack_into('<'+fmt,b,off,val);malformed.append(bytes(b))
    # all 960 inactive bytes, each individually nonzero
    for off in range(96,SZ):
        b=bytearray(valid);b[off]=1;malformed.append(bytes(b))
    for bad in malformed:
        for op,arg,n,dst in [(0,0,0,0),(1,d,24,0),(2,0,0,o),(3,1,0,0)]:
            C.memmove(s,bad,SZ);C.memmove(o,b'Q'*32,32)
            assert fn(s,SZ,op,arg,n,dst)==-22
            assert C.string_at(s,SZ)==bad and C.string_at(o,32)==b'Q'*32
    C.memmove(s,valid,SZ)
    C.memmove(d,D.pack(3,0,0,0),24)
    argbad=[(0,SZ,0,0,0,0),(s,SZ-1,0,0,0,0),(s,SZ+1,0,0,0,0),(U64-16,SZ,0,0,0,0),
            (s,SZ,4,0,0,0),(s,SZ,U64,0,0,0),(s,SZ,0,1,0,0),(s,SZ,0,0,1,0),(s,SZ,0,0,0,o),
            (s,SZ,1,0,24,0),(s,SZ,1,d,23,0),(s,SZ,1,d,25,0),(s,SZ,1,d,24,o),(s,SZ,1,U64-16,24,0),
            (s,SZ,2,1,0,0),(s,SZ,2,1,1,o),(s,SZ,2,1,0,U64-16),
            (s,SZ,3,0,0,0),(s,SZ,3,1,1,0),(s,SZ,3,1,0,o)]
    # overlaps include partial beginning/end. These are refused before accessing invalid span.
    for p in [s-23,s,s+1,s+SZ-1]:
        argbad.append((s,SZ,1,p,24,0))
    for p in [s-31,s,s+1,s+SZ-1]:
        argbad.append((s,SZ,2,U64,0,p))
    for args in argbad:
        C.memmove(o,b'Z'*32,32)
        assert fn(*args)==-22,(args,fn(*args))
        assert C.string_at(s,SZ)==valid and C.string_at(o,32)==b'Z'*32
    for desc in [(0,0,0,0),(3,0,8,0),(3,0,1,1),(3,0,0xffffffff,0)]:
        C.memmove(d,D.pack(*desc),24);assert fn(s,SZ,1,d,24,0)==-22 and C.string_at(s,SZ)==valid
    print('PASS',len(malformed)*4+len(argbad)+4,'malformed/overlap/bounds refusals, exact guard-page spans',flush=True)
    # Independent full state guard for read-only validate (not mutated).
    p=mmap.PAGESIZE; base=s+SZ-p
    assert lib.mprotect(base,p,mmap.PROT_READ)==0; assert fn(s,SZ,0,0,0,0)==0
    assert lib.mprotect(base,p,mmap.PROT_READ|mmap.PROT_WRITE)==0
    # Benchmark full queue validation and dispatch cycle, actual native calls through ctypes.
    rec=[(i,10,7,0,i) for i in range(1,33)];seq=33
    C.memmove(s,image_bytes(rec,seq),SZ)
    timings=[]
    for _ in range(9):
        t=time.perf_counter_ns()
        for i in range(10000): assert fn(s,SZ,0,0,0,0)==0
        timings.append((time.perf_counter_ns()-t)/10000)
    print('BENCH validate full 9x10000, median %.1f ns/call, min %.1f max %.1f'%(statistics.median(timings),min(timings),max(timings)),flush=True)
    C.memmove(s,image_bytes([],1),SZ); C.memmove(d,D.pack(5,10,0,0),24)
    timings=[]
    for _ in range(9):
        t=time.perf_counter_ns()
        for i in range(10000):
            assert fn(s,SZ,1,d,24,0)==0
            assert fn(s,SZ,2,10,0,o)==0
        timings.append((time.perf_counter_ns()-t)/10000)
    print('BENCH enqueue/take cycle 9x10000, median %.1f ns/cycle, min %.1f max %.1f'%(statistics.median(timings),min(timings),max(timings)),flush=True)
if __name__=='__main__':main()
