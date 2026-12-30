"""Independent external pixel oracle for native composition rendering."""
from pathlib import Path
import ctypes as C,struct,sys,random,time,statistics,mmap
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30t'))
from test_display import state,expect
from test_text import setup,native,Mixed,P,Q
from display import body as projection
from render import body

def scale(n):return ((abs(n)*32+500)//1000)*(-1 if n<0 else 1)

def oracle(mask,view,desc):
    w,h,x,base,ink,bg,sel,und,caret,opacity,lineheight,res=desc[:12]
    n,c,a,ps,pe,count,_,_=struct.unpack_from('<8I',view)
    rows=list(struct.iter_unpack('<IiiiIIII',view[32:]))
    assert count==len(rows)
    dst=[bg]*(w*h)
    def rect(x0,x1,y0,y1,color):
        assert 0<=x0<=x1<=w and 0<=y0<=y1<=h
        for y in range(y0,y1):dst[y*w+x0:y*w+x1]=[color]*(x1-x0)
    def draw(line,base):
        pen=0
        for gid,adv,dx,dy,lo,hi,flags,res in line:
            off,gw,gh,bx,by,size=struct.unpack_from('<IHHhhI',mask,16+16*gid)
            assert off and off+size<=len(mask)
            xx=x+scale(pen+dx)+bx;yy=base-scale(dy)+by
            assert 0<=xx<=w-gw and 0<=yy<=h-gh
            for j,v in enumerate(mask[off:off+size]):
                row,col=divmod(j,gw)
                k=(yy+row)*w+xx+col
                alpha=((v+(v>>7))*opacity)>>8
                dst[k]=sum((((dst[k]>>b&255)*(256-alpha)+(ink>>b&255)*alpha)>>8)<<b for b in (0,8,16,24))
            pen+=adv
    groups=[]
    for row in rows:
        if groups and groups[-1][0][4:6]==row[4:6]:groups[-1].append(row)
        else:groups.append([row])
    line=[];pen=0;lines=1;cursor=None
    for group in groups:
        gid,_,_,_,lo,hi,flags,_=group[0]
        px=x+scale(pen)
        pend=pen+sum(g[1] for g in group)
        q=x+scale(pend) if gid!=0xffffffff else px+2
        assert 0<=px<=q<=w
        if lo<=c<hi:cursor=(px+(q-px)*(c-lo)//(hi-lo),base)
        if flags==2:rect(px,q,base-32,base+8,sel)
        elif flags==1:rect(px,q,base+4,base+6,und)
        if gid==0xffffffff:
            draw(line,base);line=[];pen=0;base+=lineheight;lines+=1
            assert base+8<=h
        else:
            line.extend(group);pen=pend
    draw(line,base)
    if cursor is None:cursor=(x+scale(pen),base)
    rect(cursor[0],cursor[0]+2,cursor[1]-32,cursor[1]+8,caret)
    return struct.pack('<%dI'%len(dst),*dst),lines

def main():
    entries,shape,_,doc,ink=setup(ROOT/'r30s/expanded.pzc')
    editor=native(entries[288]);raw293=(ROOT/'r30t/293.bin').read_bytes();assert raw293==projection()
    model=native(raw293);f=native(body())
    cb=(Q*4)(C.cast(editor,P).value,C.cast(doc,P).value,C.addressof(shape),32)
    atlas=C.create_string_buffer(entries[291])
    o=Mixed()
    def desc(w=768,h=192,opacity=256,baseline=42,lineheight=50):
        return (w,h,20,baseline,0x1d3b42,0xfbf6ed,0xabb8ff,0x1547ad,0xa20000,opacity,lineheight,0,C.cast(ink,P).value,C.addressof(atlas),len(entries[291]),0)
    def project(source):
        n=model(source,2068,cb,32,None,0);assert n>0
        buf=C.create_string_buffer(n);assert model(source,2068,cb,32,buf,n)==n
        return buf.raw
    def render(source,d=None):
        view=project(source);assert view==expect(o,source)
        if d is None:d=desc()
        packed=struct.pack('<12I4Q',*d)
        want,lines=oracle(entries[291],view,d)
        buf=C.create_string_buffer(b'Q'*(len(want)+32),len(want)+32)
        got=f(view,len(view),packed,len(packed),C.byref(buf,16),len(want)//4)
        assert got==lines,(source[:20].hex(),got,lines)
        if buf.raw!=b'Q'*16+want+b'Q'*16:
            offset=next(i for i,(a,b) in enumerate(zip(buf.raw[16:-16],want)) if a!=b)
            raise AssertionError((source[:20].hex(),offset//4%d[0],offset//4//d[0],buf.raw[offset+16:offset+20].hex(),want[offset:offset+4].hex()))
        return len(want)
    data=[state('',0,0),state('A',0,0),state('AV',1,0),state('AV',1,2),state('প্রিয়',0,0),state('অ্যাপ',6,6),state('অ্যাপ',6,0),state('অ্যাপ',6,15),state('বাংলা',0,len('বাংলা'.encode()),'কর্ম',3),state('A\nV',1,3),state('A\nV',2,0),state('A\n',2,2),state('\n\n',1,2),state('AV',1,1,'কর্ম\nA',len('কর্ম\n'.encode()))]
    total=sum(render(s) for s in data);tests=len(data)
    rng=random.Random(30294)
    words=['A','V','বাংলা','অ্যাপ','কিংবা','কর্ম','সূর্য','র্ক্যী','দৌড়','হ্যাঁ','Hello','é',' ']
    for i in range(400):
        tokens=rng.choices(words,k=rng.randrange(1,9))
        if i%4==0:tokens.insert(rng.randrange(len(tokens)+1),'\n')
        c=' '.join(tokens)
        offsets=[len(' '.join(tokens[:j]).encode())+(1 if j else 0) for j in range(len(tokens))]+[len(c.encode())]
        p=rng.choice(['','কর্ম','অ্যাপ','A','র্ক্যী','সূর্য','\n'])
        s=state(c,rng.choice(offsets),rng.choice(offsets),p,rng.choice([0,len(p.encode())]))
        total+=render(s,desc(1024,192,rng.randrange(257)));tests+=1
    # Largest viewport; non-ASCII shaping group caret, several lines.
    total+=render(state('কিংবা\nবাংলা\nঅ্যাপ',9,9),desc(1024,256));tests+=1
    print(f'PASS {tests} projected and rendered views, {total:,} exact oracle bytes')
    # Transactional refusal for malformed record spans/group metadata, header,
    # descriptor, pointer/extent wrap, output overlap, viewport overflow and LF.
    source=state('A AV\nবাংলা',1,0,'কর্ম',0)
    view=project(source);d=desc();raw=struct.pack('<12I4Q',*d)
    num=d[0]*d[1]
    sentinel=b'Q'*(num*4+32)
    output=C.create_string_buffer(sentinel,len(sentinel))
    ptr=C.byref(output,16)
    ref=0
    def refusal(v=view,descriptor=raw,viewlen=None,desclen=80,count=num,out=ptr,expected=None):
        nonlocal ref
        result=f(v,len(v) if viewlen is None else viewlen,descriptor,desclen,out,count)
        assert (result<0 if expected is None else result==expected),(result,expected)
        assert output.raw==sentinel
        ref+=1
    for off,val in [(0,2049),(4,2049),(8,2049),(12,0xffffffff),(16,0),(20,6145),(24,1),(28,1),
                    (32,955),(32,0xffffffff),(36,0x7fffffff),(48,1),(52,0),(56,3),(60,1),
                    (32+32+16,0),(32+32+20,9999)]:
        bad=bytearray(view);struct.pack_into('<I',bad,off,val)
        refusal(bytes(bad))
    for ix,val in [(0,0),(0,1025),(1,257),(2,2048),(3,31),(4,0x1000000),(5,0x1000000),(6,0x1000000),
                   (7,0x1000000),(8,0x1000000),(9,257),(10,39),(11,1),(12,0),(13,0),(14,447072),(15,1)]:
        bad=list(d);bad[ix]=val
        refusal(descriptor=struct.pack('<12I4Q',*bad))
    for n in [0,31,len(view)-1,len(view)+1,196641,2**64-1]:refusal(viewlen=n)
    for n in [0,79,81,2**64-1]:refusal(desclen=n)
    for n in [0,num-1,num+1,2**64-1]:refusal(count=n)
    for p in [None,2**64-1]:refusal(out=p)
    refusal(None,viewlen=len(view));refusal(2**64-1,viewlen=len(view));refusal(descriptor=None);refusal(descriptor=2**64-1)
    vbuf=C.create_string_buffer(view);dbuf=C.create_string_buffer(raw)
    for ptr2 in (vbuf,dbuf,atlas):refusal(v=vbuf,viewlen=len(view),descriptor=dbuf,out=ptr2)
    assert vbuf.raw[:len(view)]==view and dbuf.raw[:len(raw)]==raw and atlas.raw[:len(entries[291])]==entries[291]
    # Valid state cannot fit; neither prior lines nor background are published.
    for s in [state('W'*1024,0,0),state('AV\n'*12,0,0),state('A\n'+'W'*100,0,0)]:
        refusal(v=project(s),expected=-28)
    # A read-only guarded view and guarded exact canvas capacity.
    page=mmap.PAGESIZE
    good=state('বাংলা A',0,len('বাংলা A'.encode()),'কর্ম',0);v=project(good)
    d2=desc(512,96);r2=struct.pack('<12I4Q',*d2)
    want,lines=oracle(entries[291],v,d2);assert len(want)%page==0
    libc=C.CDLL(None);libc.mprotect.argtypes=[P,C.c_size_t,C.c_int]
    maps=[]
    def guarded(length):
        span=(length+page-1)//page*page
        m=mmap.mmap(-1,span+2*page,prot=3)
        base=C.addressof(C.c_char.from_buffer(m));p=base+page+span-length
        maps.append((m,base,span))
        assert libc.mprotect(base,page,0)==0 and libc.mprotect(base+page+span,page,0)==0
        return p
    src=guarded(len(v));dst=guarded(len(want))
    C.memmove(src,v,len(v));m,base,span=maps[0]
    assert libc.mprotect(base+page,span,1)==0
    try:
        assert f(src,len(v),r2,80,dst,len(want)//4)==lines and C.string_at(dst,len(want))==want
        assert C.string_at(src,len(v))==v
        assert f(src,len(v),r2,80,dst,len(want)//4-1)==-22 and C.string_at(dst,len(want))==want
    finally:
        for m,base,span in maps:
            assert libc.mprotect(base,span+2*page,3)==0;m.close()
    print(f'PASS {ref+1} atomic refusals and guard-page / read-only exact output')
    # Native execution + ctypes dispatch; complete render, 512x96 canvas.
    dest=C.create_string_buffer(len(want));samples=[]
    for _ in range(9):
        begin=time.perf_counter_ns()
        for i in range(1000):
            if f(v,len(v),r2,80,dest,len(want)//4)!=lines:raise RuntimeError('benchmark')
        samples.append((time.perf_counter_ns()-begin)/1000)
    assert dest.raw==want
    print(f'BENCH 9 x 1000 calls median {statistics.median(samples):.0f} ns/call, min {min(samples):.0f}, max {max(samples):.0f}, {len(want)} bytes per canvas')
    o.close()
if __name__=='__main__':main()
