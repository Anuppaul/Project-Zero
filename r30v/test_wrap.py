"""Independent HarfBuzz-projected view and line/group geometry oracle."""
from pathlib import Path
import ctypes as C
import itertools,random,struct,sys,time,statistics,mmap
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30t'))
from test_display import state,expect
from test_text import setup,native,Mixed,P,Q
from layout import body

def pixel(u):return (u*32+500)//1000

def oracle(view, width):
    n,c,a,ps,pe,row_count,_,_=struct.unpack_from('<8I',view)
    rows=list(struct.iter_unpack('<IiiiIIII',view[32:]));assert row_count==len(rows)
    groups=[];first=0
    for key,chunk in itertools.groupby(rows,lambda r:r[4:6]):
        block=list(chunk);gid,_,_,_,lo,hi,flags,_=block[0]
        hard=gid==0xffffffff
        preferred=len(block)==1 and hi-lo==1 and gid in (0,3)
        groups.append((first,len(block),lo,hi,sum(r[1] for r in block),flags,hard,preferred))
        first+=len(block)
    line_table=[];group_table=[];cursor={};start=0
    while True:
        pen=0;last_break=None;k=start;kind=0
        while k<len(groups):
            g=groups[k];units=g[4];hard,preferred=g[6:]
            if pixel(pen+units)+(2 if hard else 0)>width:
                if k==start:return None
                k=last_break if last_break is not None else k;kind=1;break
            k+=1;pen+=units
            if hard:kind=2;break
            if preferred:last_break=k
        # Replay from line origin so moved groups receive exact 32px rounding.
        pen=0;xend=0;line_i=len(line_table)
        for g in groups[start:k]:
            first,count,lo,hi,units,flags,hard,_=g
            x0=pixel(pen);pen+=units;xend=pixel(pen)+(2 if hard else 0)
            for b in (c,a):
                if lo<=b<hi:cursor[b]=(line_i,x0+(xend-x0)*(b-lo)//(hi-lo))
            group_table.append((first,count,lo,hi,line_i,x0,xend,flags+(4 if hard else 0)))
        if start==k:
            first=row_count;end=row_count;lo=hi=n
        else:
            first=groups[start][0];last=groups[k-1];end=last[0]+last[1]
            lo=groups[start][2];hi=last[3]
        line_table.append((start,k-start,first,end-first,lo,hi,xend,kind))
        if kind==0:
            for b in (c,a):
                if b==n:cursor[b]=(line_i,xend)
            break
        start=k
    return struct.pack('<8I',n,len(groups),len(line_table),*cursor[c],*cursor[a],0)+b''.join(struct.pack('<8I',*r) for r in line_table+group_table)

def main():
    entries,shape,_,doc,_=setup(ROOT/'r30s/expanded.pzc')
    editor=native(entries[288]);model=native((ROOT/'r30t/293.bin').read_bytes())
    cb=(Q*4)(C.cast(editor,P).value,C.cast(doc,P).value,C.addressof(shape),32)
    f=native(body());o=Mixed()
    def project(source):
        n=model(source,2068,cb,32,None,0);assert n>0,(n,source[:40].hex())
        out=C.create_string_buffer(n);assert model(source,2068,cb,32,out,n)==n
        view=out.raw;assert view==expect(o,source)
        return view
    count=0;checks=0;bytes_checked=0;wraps=0;hard=0;overflow=0
    def check_view(view,width):
        nonlocal count,checks,bytes_checked,wraps,hard,overflow
        reference=oracle(view,width)
        n=f(view,len(view),width,0,None,0)
        if reference is None:
            assert n==-28,(width,n,view[:32].hex())
            b=C.create_string_buffer(b'Q'*512,512)
            assert f(view,len(view),width,0,b,512)==-28 and b.raw==b'Q'*512
            overflow+=1;return
        assert n==len(reference),(n,len(reference),width,view[:32].hex())
        data=C.create_string_buffer(b'Q'*(n+32),n+32)
        result=f(view,len(view),width,0,C.byref(data,16),n)
        assert result==n
        if data.raw!=b'Q'*16+reference+b'Q'*16:
            found=next(i for i,(a,b) in enumerate(zip(data.raw[16:-16],reference)) if a!=b)
            raise AssertionError((width,view[:32].hex(),found,data.raw[16+found:16+found+32].hex(),reference[found:found+32].hex()))
        assert f(view,len(view),width,0,C.byref(data,16),n-1)==-28
        assert data.raw==b'Q'*16+reference+b'Q'*16
        h=struct.unpack_from('<8I',reference)
        lines=list(struct.iter_unpack('<8I',reference[32:32+32*h[2]]))
        wraps+=sum(v[-1]==1 for v in lines);hard+=sum(v[-1]==2 for v in lines)
        count+=1;checks+=3;bytes_checked+=n
    special=['','A','AV','AV Z','\n','\n\n','A\nV','A\n','\nA','অ্যাপ','বাংলা ভাষা','দৌড়\nHello','A\u00a0A']
    for s in special:
        k=len(s.encode());v=project(state(s,k,0))
        for w in (2,15,20,50,100,512,1024):check_view(v,w)
    for w in (48,100,1024):check_view(project(state('অ্যাপ',6,6)),w)
    rng=random.Random(30295)
    words=['A','V','বাংলা','অ্যাপ','কিংবা','কর্ম','সূর্য','র্ক্যী','দৌড়','হ্যাঁ','Hello','é',' ','\n']
    for i in range(500):
        tokens=rng.choices(words,k=rng.randrange(1,25))
        sep=rng.choice([' ','',' ']);s=sep.join(tokens)
        offsets=[0]
        for k,t in enumerate(tokens):
            offsets.append(offsets[-1]+len(t.encode())+(len(sep) if k+1<len(tokens) else 0))
        # Token boundaries remain valid unless a contextual join joins them;
        # use spaces or whole-string endpoints when joining without separator.
        if not sep:offsets=[0,len(s.encode())]
        pending=rng.choice(['','বাংলা','A','\n','A B','সূর্য'])
        source=state(s,rng.choice(offsets),rng.choice(offsets),pending,rng.choice([0,len(pending.encode())]))
        check_view(project(source),rng.choice([50,70,90,100,160,300,1024]))
    # Maximum 2048 source bytes and 2049 lines (2048 hard LF breaks).
    for s in (state('\n'*1024,0,0,'\n'*1024,1024),state('A'*1024,1024,0,'B'*1024,1024)):
        v=project(s)
        check_view(v,1024 if s[20:21]==b'A' else 2)
    print(f'PASS {count} positive layouts, {checks} query/write/short-capacity checks, {bytes_checked:,} exact output bytes, {wraps} soft and {hard} hard line breaks; {overflow} narrow-view refusals')
    # Malformed lengths, extents, reserved bits, inconsistent spans/styles,
    # output overlap, null and capacity contracts. Output stays unchanged.
    view=project(state('A বাংলা\nV',0,0,'কর্ম',0));width=150
    out=C.create_string_buffer(b'Q'*8192,8192);refs=0
    def refuse(v=view,n=None,w=width,z=0,dest=out,cap=8192):
        nonlocal refs
        got=f(v,len(v) if n is None else n,w,z,dest,cap)
        assert got==-22,(got,n,w,z,cap)
        assert out.raw==b'Q'*8192;refs+=1
    for n in (0,31,len(view)-1,len(view)+1,2**64-1):refuse(n=n)
    for w in (0,1,1025,2**64-1):refuse(w=w)
    refuse(z=1);refuse(dest=None);refuse(cap=0);refuse(cap=131137)
    refuse(v=None,n=len(view))
    refuse(v=2**64-16,n=len(view));refuse(dest=2**64-16)
    for off,val in [(0,2049),(4,2049),(8,2049),(12,2049),(16,2049),(20,6145),(24,1),(28,1),(32,956),(36,4097),(48,1),(52,0),(56,3),(60,1)]:
        b=bytearray(view);struct.pack_into('<I',b,off,val);refuse(bytes(b))
    # Force duplicate group after LF; exact original input unchanged.
    vb=C.create_string_buffer(view,len(view));refuse(v=vb,dest=vb,cap=len(view));assert vb.raw==view
    # Guard boundaries: read-only source and exact end-adjacent output.
    page=mmap.PAGESIZE;libc=C.CDLL(None);n=f(view,len(view),width,0,None,0)
    def guarded(size):
        rounded=(size+page-1)//page*page
        mm=mmap.mmap(-1,rounded+2*page,prot=3)
        base=C.addressof(C.c_char.from_buffer(mm))
        assert libc.mprotect(P(base),Q(page),0)==0
        assert libc.mprotect(P(base+page+rounded),Q(page),0)==0
        return mm,base,rounded,base+page+rounded-size
    a,base,rounded,src=guarded(len(view));C.memmove(src,view,len(view))
    assert libc.mprotect(P(base+page),Q(rounded),1)==0
    b,_,_,dst=guarded(n)
    assert f(src,len(view),width,0,dst,n)==n and C.string_at(dst,n)==oracle(view,width)
    assert f(src,len(view),width,0,dst,n-1)==-28 and C.string_at(dst,n)==oracle(view,width)
    print(f'PASS {refs} malformed transactional refusals and exact guard-page / read-only input')
    # Timed actual query+write native calls on one mixed projected paragraph.
    v=project(state(' '.join(['বাংলা language পরীক্ষা']*8),0,0));w=160
    n=f(v,len(v),w,0,None,0);dest=C.create_string_buffer(n);timings=[]
    for _ in range(9):
        start=time.perf_counter_ns()
        for i in range(1000):assert f(v,len(v),w,0,dest,n)==n
        timings.append((time.perf_counter_ns()-start)//1000)
    print(f'BENCH 9 x 1000 calls median {statistics.median(timings):.0f} ns/call, min {min(timings)}, max {max(timings)}, {n} output bytes')

if __name__=='__main__':main()
