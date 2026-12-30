"""Independent native physical allocator differential, guard, and timing tests."""
import ctypes as C
import hashlib
import mmap
import pathlib
import random
import statistics
import struct
import time
from phys import body

HERE=pathlib.Path(__file__).resolve().parent
RAW=(HERE/'phys.bin').read_bytes()
EXPECTED,LABELS=body()
assert RAW==EXPECTED
Q=C.c_uint64
S=1<<20
PAGE=4096
LOW=1<<20
CEIL=1<<32
MAX=(1<<64)-1
RT=1<<63
LIB=C.CDLL(None,use_errno=True)
LIB.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
LIB.mprotect.restype=C.c_int
DESC=struct.Struct('<IIQQQQ')
def paddr(buf):
    return C.addressof(C.c_char.from_buffer(buf))

def encode(rows,stride=48):
    return b''.join(DESC.pack(t,0,base,virt,pages,attr)+b'\xA7'*(stride-40)
                    for t,base,pages,attr,virt in rows)

def row(t,b,n,attr=0,virt=0):return(t,b,n,attr,virt)

def oracle(raw,stride,lo,hi):
    # Independent sort-and-adjacent-overlap validator and byte-slice mask oracle.
    if not(40<=stride<=4096 and stride%8==0 and 0<len(raw)<=65536
           and len(raw)%stride==0 and 0<len(raw)//stride<=1638
           and 0<=lo<hi<1<<64 and (lo|hi)%PAGE==0):
        return None
    intervals=[]
    for idx in range(0,len(raw),stride):
        t,_,b,_,n,attr=DESC.unpack_from(raw,idx)
        end=b+n*PAGE
        if b%PAGE or n==0 or n>=1<<52 or end>=1<<64:return None
        intervals.append((b,end,t,attr))
    ordered=sorted(intervals)
    if any(a[1]>b[0] for a,b in zip(ordered,ordered[1:])):return None
    model=bytearray(S)
    for b,e,t,attr in ordered:
        if t==7 and not (attr&RT):
            first=max(b,LOW)//PAGE;last=min(e,CEIL)//PAGE
            if first<last:model[first:last]=b'\1'*(last-first)
    first=lo//PAGE;last=min(hi,CEIL)//PAGE
    if first<last:model[first:last]=b'\0'*(last-first)
    assert len(model)==S
    return model

def main():
    code=mmap.mmap(-1,mmap.PAGESIZE,prot=3)
    base=paddr(code);code.write(RAW)
    assert LIB.mprotect(base,len(code),5)==0
    init=C.CFUNCTYPE(C.c_int64,*([Q]*6))(base+LABELS['init'])
    alloc=C.CFUNCTYPE(Q,Q)(base+LABELS['alloc'])
    free=C.CFUNCTYPE(C.c_int64,Q,Q)(base+LABELS['free'])
    good=bad=operations=guard=0
    dst=C.create_string_buffer(S+32);dest=C.addressof(dst)+16
    def checked(raw,stride,lo,hi,**over):
        nonlocal good,bad
        buf=C.create_string_buffer(raw or b'X',len(raw) or 1)
        C.memset(C.addressof(dst),0xA5,S+32)
        snapshot=buf.raw
        expected=oracle(raw,stride,lo,hi) if not over else None
        result=init(over.get('d',dest),over.get('s',C.addressof(buf)),
                    over.get('n',len(raw)),stride,lo,hi)
        assert buf.raw==snapshot
        if expected is None:
            assert result==-22 and dst.raw==b'\xA5'*(S+32),(result,len(raw),stride,lo,hi,over)
            bad+=1
        else:
            assert result==0 and dst.raw==b'\xA5'*16+bytes(expected)+b'\xA5'*16,(result,len(raw),stride,lo,hi)
            good+=1
    # Boundary eligibility, clipping above4GiB, unknown and runtime attributes.
    fixture=[row(7,0,256),row(7,LOW,40),row(2,LOW+40*PAGE,3),row(7,LOW+43*PAGE,8,RT),
             row(7,CEIL-2*PAGE,9),row(7,CEIL+16*PAGE,4),row(0x80000001,0x300000,7)]
    for stride in (40,48,64,128,4096):
        for lo,hi in ((LOW,LOW+PAGE),(LOW+2*PAGE,LOW+25*PAGE),(CEIL-PAGE,CEIL+3*PAGE),(0,PAGE),(CEIL+PAGE,CEIL+2*PAGE)):
            checked(encode(fixture,stride),stride,lo,hi)
    checked(encode([row(7,0,1)],40),40,LOW,LOW+PAGE)
    checked(encode([row(7,0,1<<20)],48),48,LOW+PAGE,LOW+2*PAGE)
    checked(encode([row(7,CEIL-PAGE,1)],40),40,LOW,LOW+PAGE)
    checked(encode([row(7,0,1,RT)],40),40,LOW,LOW+PAGE)
    checked(encode([row(i%15,i*PAGE*2,1) for i in range(1638)],40),40,LOW,LOW+PAGE)
    rng=random.Random(31003)
    for _ in range(250):
        rows=[];p=rng.randrange(0,1024)*PAGE
        for i in range(rng.randrange(1,45)):
            n=rng.randrange(1,100000)
            t=rng.choice([1,2,3,4,5,6,7,7,7,7,9,10,11,12,14,0x80000000])
            rows.append(row(t,p,n,rng.choice([0,1,8,RT,RT|1]),rng.choice([0,0x5000])))
            p+=(n+rng.randrange(0,100))*PAGE
        rng.shuffle(rows)
        stride=rng.choice([40,48,64,128])
        lo=rng.randrange(0,(p//PAGE)+1)*PAGE
        checked(encode(rows,stride),stride,lo,lo+rng.randrange(1,4096)*PAGE)
    sample=encode([row(7,LOW,12),row(1,LOW+12*PAGE,15)])
    for stride in (0,39,41,4104,MAX):
        checked(sample,stride,LOW,LOW+PAGE)
    for raw in (b'',sample[:-1],sample+b'X',b'A'*65537):
        checked(raw,48,LOW,LOW+PAGE)
    for rows in ([row(7,LOW+1,2)],[row(7,LOW,0)],[row(7,0,1<<52)],[row(7,MAX-PAGE+1,1)],
          [row(7,LOW,2),row(1,LOW+PAGE,1)],[row(7,LOW,1),row(7,LOW,1)],
          [row(7,LOW+PAGE,2),row(1,LOW,2)]):
        checked(encode(rows),48,LOW,LOW+PAGE)
    for lo,hi in ((0,0),(LOW,LOW),(LOW+PAGE,LOW),(LOW+1,LOW+PAGE),(LOW,LOW+PAGE+1)):
        checked(sample,48,lo,hi)
    for changes in (dict(d=0),dict(s=0),dict(d=MAX-20),dict(s=MAX-20),dict(n=0),dict(n=65537),dict(n=MAX)):
        checked(sample,48,LOW,LOW+PAGE,**changes)
    # Real overlap (including map bytes at state end); preserve entire arena.
    for off in (0,1,S-48):
        buf=C.create_string_buffer(b'\xA5'*S,S)
        b=C.addressof(buf);src=encode([row(7,LOW,1)])
        C.memmove(b+off,src,len(src));snapshot=buf.raw
        assert init(b,b+off,len(src),48,LOW,LOW+PAGE)==-22 and buf.raw==snapshot
        bad+=1
    # Native exact guard span: no writing bytes adjacent to state and no read
    # past descriptor's exact extent; source mapped read-only with guard pages.
    assert mmap.PAGESIZE==PAGE
    with mmap.mmap(-1,S+2*PAGE,prot=3) as state, mmap.mmap(-1,3*PAGE,prot=3) as source:
        sb=paddr(state);db=paddr(source);st=sb+PAGE
        src=encode([row(7,LOW,2),row(7,CEIL-PAGE,1)])
        d=db+2*PAGE-len(src);C.memmove(d,src,len(src))
        for p,n,prot in ((sb,PAGE,0),(sb+PAGE+S,PAGE,0),(db,PAGE,0),
                         (db+PAGE,PAGE,1),(db+2*PAGE,PAGE,0)):
            assert LIB.mprotect(p,n,prot)==0
        want=oracle(src,48,LOW,LOW+PAGE)
        assert init(st,d,len(src),48,LOW,LOW+PAGE)==0 and C.string_at(st,S)==want
        guard+=1
        for expected in (LOW+PAGE,CEIL-PAGE,0):
            assert alloc(st)==expected
            if expected:want[expected//PAGE]=2
            assert C.string_at(st,S)==want
            guard+=1
        assert free(st,CEIL-PAGE)==0
        want[(CEIL-PAGE)//PAGE]=1
        assert C.string_at(st,S)==want
        guard+=1
        assert alloc(st)==CEIL-PAGE;want[(CEIL-PAGE)//PAGE]=2
        assert free(st,CEIL-PAGE+1)==-22 and C.string_at(st,S)==want
        guard+=2
        assert init(st,d,len(src)-1,48,LOW,LOW+PAGE)==-22 and C.string_at(st,S)==want
        guard+=1
        assert C.string_at(d,len(src))==src
    # State-machine randomized transition differential on trusted state bytes.
    # Sparse fixture includes low reserved/mapped/unknown bytes and last frame.
    st=C.create_string_buffer(S);ptr=C.addressof(st);want=bytearray(S)
    for i in [0,1,255]:want[i]=1  # allocator must not grant below1MiB
    indices=sorted(set([256,257,S-1]+[rng.randrange(256,S) for _ in range(140)]))
    for i in indices:want[i]=rng.choice([1,1,1,2,3,4,255])
    want[-1]=1
    C.memmove(ptr,bytes(want),S)
    for i in range(700):
        if rng.randrange(3):
            found=want.find(1,256);result=alloc(ptr)
            assert result==(found*PAGE if found>=0 else 0)
            if found>=0:want[found]=2
        else:
            q=rng.choice(indices)*PAGE if rng.randrange(3) else rng.choice([0,1,LOW-1,CEIL,MAX,LOW+1])
            permitted=LOW<=q<CEIL and q%PAGE==0 and want[q//PAGE]==2
            assert free(ptr,q)==(0 if permitted else -22)
            if permitted:want[q//PAGE]=1
        assert st.raw==bytes(want)
        operations+=1
    while True:
        f=want.find(1,256);v=alloc(ptr)
        assert v==(f*PAGE if f>=0 else 0)
        operations+=1
        if f<0:break
        want[f]=2
        assert st.raw==bytes(want)
    for addr in (0,LOW-1,LOW+1,CEIL,MAX):
        assert free(ptr,addr)==-22 and st.raw==bytes(want);operations+=1
    assert alloc(0)==0 and alloc(MAX-20)==0
    assert free(0,LOW)==-22 and free(MAX-20,LOW)==-22
    operations+=4
    print('PASS',good,'native exact frame-state initializations,',bad,'atomic refusals incl alias/overflow and malformed map,',guard,'guard-page state/init/alloc/free cases')
    print('PASS',operations,'native independent allocator state transitions including exhaustion, runtime/reserved/mapped/unknown and boundary refusal')
    # Measure FFI-inclusive calls; no claim of privileged OS latency.
    for n in (1,16,64):
        data=encode([row(7,LOW+i*PAGE*2,1) for i in range(n)])
        b=C.create_string_buffer(data,len(data));times=[]
        for _ in range(7):
            t=time.perf_counter_ns()
            for i in range(100):assert init(ptr,C.addressof(b),len(data),48,LOW+PAGE,LOW+2*PAGE)==0
            times.append((time.perf_counter_ns()-t)/100)
        print('BENCH',n,'descriptors, native init via ctypes median',round(statistics.median(times)),'ns/call')
    print('SHA256',hashlib.sha256(RAW).hexdigest(),'bytes',len(RAW),'offsets',{k:LABELS[k] for k in ('init','alloc','free')})

if __name__=='__main__':main()
