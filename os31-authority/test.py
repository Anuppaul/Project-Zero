#!/usr/bin/env python3
"""External verification only: independent record oracle, native mmap calls and timing."""
import ctypes as C
import hashlib
import mmap
import pathlib
import random
import statistics
import struct
import sys
import time
from build import body, Image

HERE = pathlib.Path(__file__).resolve().parent
CODE = (HERE / 'authority.bin').read_bytes()
assert CODE == body()
PAGES = mmap.PAGESIZE
MAX = (1 << 64)-1
LIB = C.CDLL(None, use_errno=True)
LIB.mprotect.argtypes = [C.c_void_p, C.c_size_t, C.c_int]
LIB.mprotect.restype = C.c_int
LIB.munmap.argtypes = [C.c_void_p, C.c_size_t]
U = C.c_uint64
ABI = C.CFUNCTYPE(C.c_int64, C.c_void_p, U, U, U, U, U)
LOOPABI = C.CFUNCTYPE(C.c_int64, C.c_void_p, U, U, U, U, U, U)
HEADER = struct.Struct('<8sIIQQ')
RECORD = struct.Struct('<QQIIQ')
ALLOW, DENY, MALFORMED, STALE = 0, -13, -22, -116

def native(code, abi):
    m = mmap.mmap(-1, max(PAGES, ((len(code)+PAGES-1)//PAGES)*PAGES), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    p = C.addressof(C.c_byte.from_buffer(m))
    m.write(code)
    assert LIB.mprotect(p, len(m), mmap.PROT_READ | mmap.PROT_EXEC) == 0, C.get_errno()
    return m, abi(p)

def table(rows, generation=1):
    return HEADER.pack(b'PZAUTH01', 1, len(rows), generation, 0) + b''.join(
        RECORD.pack(s, r, m, 0, 0) for s, r, m in rows)

def model(data, subject, resource, mask, generation):
    # Independent reference policy. Unlike the native loop, parse records first,
    # reject duplicates globally, then use dictionary lookup and set inclusion.
    if len(data)<32 or len(data)>2080:
        return MALFORMED
    magic, version, count, epoch, reserved = HEADER.unpack_from(data)
    if (magic != b'PZAUTH01' or version!=1 or count>64 or epoch==0 or reserved!=0
        or len(data) != 32*(1+count)):
        return MALFORMED
    if not (1 <= subject <= MAX and 1 <= resource <= MAX and 1 <= mask <= 63 and 1 <= generation <= MAX):
        return MALFORMED
    records = list(RECORD.iter_unpack(data[32:]))
    if any(not s or not r or not (1 <= rights <= 63) or flags or padding for s,r,rights,flags,padding in records):
        return MALFORMED
    keys = [(s,r) for s,r,*_ in records]
    if len(set(keys))!=len(keys) or sorted(keys)!=keys:
        return MALFORMED
    if epoch != generation:
        return STALE
    lookup={(s,r):{bit for bit in range(6) if rights & (1<<bit)} for s,r,rights,_,_ in records}
    request={bit for bit in range(6) if mask & (1<<bit)}
    return ALLOW if request <= lookup.get((subject, resource), set()) else DENY

def runner():
    backing, check=native(CODE, ABI)
    totals={ALLOW:0,DENY:0,MALFORMED:0,STALE:0}
    def verify(data,s,r,m,g):
        buf=C.create_string_buffer(data or b'\0', len(data) or 1)
        before=bytes(buf.raw)
        actual=check(C.addressof(buf), len(data), s,r,m,g)
        expected=model(data,s,r,m,g)
        assert actual==expected,(data.hex(),s,r,m,g,actual,expected)
        assert buf.raw==before, 'input changed'
        totals[actual]+=1
    fixture=table([(1,2,63),(1,3,1),(2,1,7),(MAX,MAX,32)], MAX)
    for s,r in ((1,2),(1,3),(2,1),(MAX,MAX),(1,4),(3,1),(MAX,1)):
        for rights in range(64):
            for g in (0,1,MAX):
                verify(fixture,s,r,rights,g)
    # All 3,969 valid nonempty grant/request combinations.
    for grant in range(1,64):
        row=table([(1,1,grant)])
        for request in range(1,64):verify(row,1,1,request,1)
    print('PASS exhaustive masks, same/different subjects/resources, stale requests and unsigned extremes',sum(totals.values()))
    # Complete snapshot byte individual bit mutation corpus, including invalid tail.
    start=sum(totals.values())
    for offset in range(len(fixture)):
        for bit in range(8):
            mutated=bytearray(fixture);mutated[offset]^=1<<bit
            verify(bytes(mutated),1,2,1,MAX)
    full=table([(1,r,63) for r in range(1,65)],1)
    for n in range(len(full)+1):
        verify(full[:n],1,1,1,1)
    for value in (0,64,128,1<<32,(1<<63),MAX):
        verify(fixture,1,2,value,MAX)
    for s,r in ((0,2),(1,0),(0,0)):
        verify(fixture,s,r,1,MAX)
    # Duplicate and unsorted, zero rights, invalid flags/reserved, generation/reserved.
    invalid_rows=[[(1,1,1),(1,1,2)],[(2,1,1),(1,9,1)],[(1,9,1),(1,1,1)],
                  [(1,1,63),(2,1,0)],[(1,1,63),(0,2,1)],[(1,1,63),(2,0,1)]]
    for rows in invalid_rows:
        for generation in (1,2):verify(table(rows),1,1,1,generation)
    for n in (1,63,64):
        pristine=table([(2,r,1) for r in range(1,n+1)])
        for off in (20,24):
            mutated=bytearray(pristine); mutated[32+(n-1)*32+off]=1
            for epoch in (1,2): verify(bytes(mutated),2,1,1,epoch)
    for ptr,n in ((0,32),(MAX-15,32),(MAX-208,2080),(0,0)):
        assert check(ptr,n,1,1,1,1)==MALFORMED
        totals[MALFORMED]+=1
    print('PASS mutations, truncated/oversized extents, unsorted/duplicate records and wrap/null refusals',sum(totals.values())-start)
    rng=random.Random(31001)
    start=sum(totals.values())
    for i in range(3000):
        count=rng.randrange(65)
        keys=set()
        while len(keys)<count: keys.add((rng.randrange(1,10),rng.randrange(1,80)))
        grants=[(s,r,rng.randrange(1,64)) for s,r in sorted(keys)]
        epoch=rng.randrange(1,MAX)
        snapshot=table(grants,epoch)
        for _ in range(5):
            if grants and rng.randrange(2):
                s,r,m=rng.choice(grants)
                request=m if rng.randrange(2) else rng.randrange(1,64)
            else:s,r,request=rng.randrange(1,20),rng.randrange(1,160),rng.randrange(1,64)
            g=epoch if rng.randrange(4) else (epoch+1) & MAX
            verify(snapshot,s,r,request,g)
        if grants:
            # Revocation / renewal: current snapshot forgets one grant and
            # observes generation bump; old full table remains immutable.
            s,r,m=rng.choice(grants)
            revoked=table([k for k in grants if k[:2] != (s,r)],epoch+1)
            verify(revoked,s,r,m,epoch)
            verify(revoked,s,r,m,epoch+1)
            verify(snapshot,s,r,m,epoch)
    print('PASS deterministic seeded snapshots, exact matching, stale/current publication semantics',sum(totals.values())-start)
    # Exact table spanning one readable page, start- and end-adjacent PROT_NONE.
    # Put header exactly at first/last readable bytes depending on case.
    guard_count=0
    for rows in ([],[(MAX,MAX,63)],[(1,r,63) for r in range(1,65)]):
        data=table(rows,17)
        for at_end in (False,True):
            memory=mmap.mmap(-1,PAGES*3,prot=mmap.PROT_READ|mmap.PROT_WRITE)
            p=C.addressof(C.c_byte.from_buffer(memory))
            loc=p+PAGES+ (PAGES-len(data) if at_end else 0)
            C.memmove(loc,data,len(data))
            assert LIB.mprotect(p,PAGES,0)==0
            assert LIB.mprotect(p+PAGES,PAGES,mmap.PROT_READ)==0
            assert LIB.mprotect(p+2*PAGES,PAGES,0)==0
            for s,r,m,g in ((1,1,1,17),(MAX,MAX,63,17),(1,1,1,18),(0,1,1,17)):
                want=model(data,s,r,m,g)
                assert check(loc,len(data),s,r,m,g)==want
                totals[want]+=1;guard_count+=1
            for n in (0,1,31,len(data)-1,len(data)+1):
                assert check(loc,n,1,1,1,17)==MALFORMED
                totals[MALFORMED]+=1;guard_count+=1
            assert C.string_at(loc,len(data))==data
            memory.close()
    print('PASS read-only exact spans and adjacent unmapped guards',guard_count)
    print('PASS total native oracle/refusal decisions',sum(totals.values()),'by status',totals)
    # Native amortized outer loop; preserves six request registers in private stack.
    a=Image();h,L,j=a.h,a.label,a.rel
    h('4157 4c8b7c2410 4d85ff');j('0f84','zero')
    h('57 56 52 51 4150 4151')
    L('repeat')
    h('488b7c2428 488b742420 488b542418 488b4c2410 4c8b442408 4c8b0c24')
    j('e8','authority')
    h('4885c0');j('0f85','exit')
    h('49ffcf');j('0f85','repeat')
    L('exit');h('4883c430 415f c3')
    L('zero');h('31c0 415f c3')
    L('authority');a.b.extend(CODE)
    bench_mem,bench=native(a.finish(),LOOPABI)
    for count in (1,16,64):
        data=table([(1,i+1,63) for i in range(count)],1)
        buf=C.create_string_buffer(data,len(data))
        ptr=C.addressof(buf)
        runs=[];reps=100000
        assert bench(ptr,len(data),1,count,63,1,0)==0
        assert bench(ptr,len(data),1,count,63,1,1000)==0
        for _ in range(9):
            t=time.perf_counter_ns()
            assert bench(ptr,len(data),1,count,63,1,reps)==0
            runs.append((time.perf_counter_ns()-t)/reps)
        print(f'BENCH native batch authority full-scan {count:2} records: {statistics.median(runs):.2f} ns/query median, min {min(runs):.2f} ns/query, 9x{reps} calls')
    print('SHA256',hashlib.sha256(CODE).hexdigest(),'bytes',len(CODE))

if __name__=='__main__':
    runner()
