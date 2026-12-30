"""Independent composition display projection and HarfBuzz verification."""
from pathlib import Path
import ctypes as C, sys,struct,random,mmap,time,statistics
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30s'))
from test_text import setup,native,oracle,Mixed,P,Q
from display import body
def state(c,cur,anchor,p='',pc=0):
    a=c.encode();b=p.encode()
    return struct.pack('<5I1024s1024s',len(a),cur,anchor,len(b),pc,a,b)
def expect(o,st):
    n,c,a,m,pc,b,p=struct.unpack('<5I1024s1024s',st)
    b=b[:n];p=p[:m]
    if m:
        parts=[(b[:c],0,0,False),(p,c,0,True),(b[c:],c+m,c,False)]
        lead,end=c,c+m
        caret=c+pc;anchor=a if a<c else a+m if a>c else caret
    else:
        parts=[(b,0,0,False)]
        lead=end=0xffffffff;caret=c;anchor=a
    rows=[]
    lo,hi=sorted((a,c))
    for text,shift,base,pending in parts:
        for gid,adv,x,y,s,e in struct.iter_unpack('<IiiiII',oracle(o,text.decode())):
            flags=1 if pending else 2 if lo<hi and s+base<hi and e+base>lo else 0
            rows.append(struct.pack('<IiiiIIII',gid,adv,x,y,s+shift,e+shift,flags,0))
    return struct.pack('<8I',n+m,caret,anchor,lead,end,len(rows),0,0)+b''.join(rows)

def main():
    entries,desc,_,doc,_=setup(ROOT/'r30s/expanded.pzc')
    editor=native(entries[288])
    f=native(body()); d=(Q*4)(C.cast(editor,P).value,C.cast(doc,P).value,C.addressof(desc),32)
    o=Mixed()
    count=0; refuses=0; total_bytes=0
    def check(st):
        nonlocal count,total_bytes,refuses
        want=expect(o,st); n=len(want)
        buf=C.create_string_buffer(b'Q'*(n+16),n+16)
        src=C.create_string_buffer(st)
        assert f(src,2068,d,32,None,0)==n,(st[:20].hex(),n)
        got=f(src,2068,d,32,C.byref(buf,8),n)
        assert got==n and buf.raw==b'Q'*8+want+b'Q'*8,(st[:20].hex(),got,n,buf.raw[8:100].hex(),want[:92].hex())
        assert src.raw[:2068]==st
        before=buf.raw
        assert f(src,2068,d,32,C.byref(buf,8),n-1)==-28
        assert buf.raw==before
        assert f(src,2068,d,32,src,n)==-22 and src.raw[:2068]==st
        count+=2;refuses+=2;total_bytes+=n
    words=['A','V','বাংলা','অ্যাপ','কিংবা','কর্ম','সূর্য','র্ক্যী','দৌড়','হ্যাঁ','Hello','\n','é',' ']
    pre=['','কর্ম','English','র্ক্যী','কি','A','\n','সূর্য','বাড়ি','হ্যাঁ','অ্যাপ']
    rng=random.Random(303930)
    check(state('',0,0))
    check(state('A'*1024,512,1024,'V'*1024,1024))
    check(state('A'*1024,0,0,'V'*1024,0))
    check(state('A'*1024,1024,0,'V'*1024,512))
    for i in range(2500):
        tokens=rng.choices(words,k=rng.randrange(1,19))
        c=' '.join(tokens)
        bs=[len(' '.join(tokens[:i]).encode())+(1 if i else 0) for i in range(len(tokens))]
        bs.append(len(c.encode()))
        p=rng.choice(pre)
        pc=rng.choice([0,len(p.encode())])
        check(state(c,rng.choice(bs),rng.choice(bs),p,pc))
    invalid=[state('A',2,0),state('A',0,2),state('কি',3,0),state('x',1,1,'কি',3),
             state('x',1,1,'',1),state('😀',4,4),state('A',0,0,'😀',0),
             struct.pack('<I',1025)+bytes(2064),bytes(12)+struct.pack('<I',1025)+bytes(2052),
             struct.pack('<5I1024s1024s',1,0,0,0,0,b'\xff',b''),
             struct.pack('<5I1024s1024s',0,0,0,1,0,b'',b'\xc0')]
    for st in invalid:
        src=C.create_string_buffer(st)
        buf=C.create_string_buffer(b'Z'*4096)
        status=f(src,2068,d,32,buf,4096)
        assert status<0 and buf.raw[:4096]==b'Z'*4096 and src.raw[:2068]==st,status
        refuses+=1
    st=C.create_string_buffer(state('কিংবা',0,0))
    buf=C.create_string_buffer(b'Z'*4096)
    args=[C.addressof(st),2068,C.addressof(d),32,C.addressof(buf),4096]
    for ix,value in [(0,0),(0,2**64-1),(1,2067),(2,0),(2,2**64-1),(3,31),(4,0),(4,2**64-1),(5,0),(5,2**64-1)]:
        vals=args.copy();vals[ix]=value
        assert f(*vals)==-22,(ix,value)
        assert buf.raw[:4096]==b'Z'*4096
        refuses+=1
    for destination in (C.addressof(d),C.addressof(desc)):
        assert f(st,2068,d,32,destination,32)==-22
        refuses+=1
    for i in range(4):
        d2=(Q*4)(*d);d2[i]=0
        assert f(st,2068,d2,32,buf,4096)==-22
        assert buf.raw[:4096]==b'Z'*4096;refuses+=1
    # Exact readable state, protected input, exact writable output, and
    # inaccessible adjacent pages. No writes are allowed on short output.
    libc=C.CDLL(None,use_errno=True)
    libc.mprotect.argtypes=[P,C.c_size_t,C.c_int]
    page=mmap.PAGESIZE
    data=state('বাংলা A',0,len('বাংলা A'.encode()),'কর্ম',len('কর্ম'.encode()))
    want=expect(o,data)
    assert len(want)<page
    srcmap=mmap.mmap(-1,page*3,prot=mmap.PROT_READ|mmap.PROT_WRITE)
    outmap=mmap.mmap(-1,page*3,prot=mmap.PROT_READ|mmap.PROT_WRITE)
    sbase=C.addressof(C.c_char.from_buffer(srcmap))
    obase=C.addressof(C.c_char.from_buffer(outmap))
    source=sbase+2*page-len(data);out=obase+2*page-len(want)
    C.memmove(source,data,len(data))
    C.memset(out,0xA5,len(want))
    for base in (sbase,obase):
        assert libc.mprotect(base,page,0)==0
        assert libc.mprotect(base+2*page,page,0)==0
    assert libc.mprotect(sbase+page,page,mmap.PROT_READ)==0
    try:
        assert f(source,2068,d,32,out,len(want)-1)==-28
        assert C.string_at(out,len(want))==bytes([0xA5])*len(want)
        assert f(source,2068,d,32,out,len(want))==len(want)
        assert C.string_at(out,len(want))==want
        assert C.string_at(source,len(data))==data
        count+=1;refuses+=1;total_bytes+=len(want)
    finally:
        for base in (sbase,obase):
            assert libc.mprotect(base,page*3,mmap.PROT_READ|mmap.PROT_WRITE)==0
        srcmap.close();outmap.close()
    # Actual native execution including ctypes dispatch and validation.
    samples=[]
    src=C.create_string_buffer(data)
    dest=C.create_string_buffer(len(want))
    for group in range(9):
        started=time.perf_counter_ns()
        for _ in range(1000):
            if f(src,2068,d,32,dest,len(want))!=len(want):raise RuntimeError('benchmark failed')
        samples.append((time.perf_counter_ns()-started)/1000)
    assert dest.raw==want
    print(f'BENCH 9 x 1000 calls median {statistics.median(samples):.0f} ns/call, min {min(samples):.0f}, max {max(samples):.0f}, output {len(want)} bytes')
    o.close()
    print(f'PASS {count:,} native display calls, {refuses:,} atomic refusals, {total_bytes:,} oracle bytes, 2048-byte combined input')
if __name__=='__main__':main()
