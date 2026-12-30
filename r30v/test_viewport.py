"""External verification of native ID297 against independent pixel oracle."""
from pathlib import Path
import ctypes as C, struct, sys, random, time, statistics, mmap
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30t'))
from test_display import state,expect
from test_text import setup,native,Mixed,P,Q
from render import body

def scale(n):return ((abs(n)*32+500)//1000)*(-1 if n<0 else 1)
def oracle(mask,view,layout,d,scroll,cl,cx):
    w,h,x,base,ink,bg,sel,und,caret,opacity,pitch,_=d[:12]
    n,gcount,lcount,*_=struct.unpack_from('<8I',layout)
    lines=[struct.unpack_from('<8I',layout,32+i*32) for i in range(lcount)]
    groups=[struct.unpack_from('<8I',layout,32+32*lcount+i*32) for i in range(gcount)]
    rows=list(struct.iter_unpack('<IiiiIIII',view[32:]))
    dst=[bg]*(w*h)
    def rect(x0,x1,y0,y1,color):
        assert 0<=x0<=x1<=w and 0<=y0<=y1<=h
        for y in range(y0,y1):dst[y*w+x0:y*w+x1]=[color]*(x1-x0)
    drawn=0
    for line in lines[scroll:]:
        b=base+drawn*pitch
        if b+8>h:break
        fg,ng,fr,nr,*_=line
        for group in groups[fg:fg+ng]:
            *_,gx0,gx1,flags=group
            if flags&2:rect(x+gx0,x+gx1,b-32,b+8,sel)
            elif flags&1:rect(x+gx0,x+gx1,b+4,b+6,und)
        pen=0
        for gid,adv,dx,dy,lo,hi,flags,res in rows[fr:fr+nr]:
            if gid==0xffffffff:continue
            off,gw,gh,bx,by,size=struct.unpack_from('<IHHhhI',mask,16+16*gid)
            assert off and off+size<=len(mask)
            xx=x+scale(pen+dx)+bx;yy=b-scale(dy)+by
            if not (0<=xx<=w-gw and 0<=yy<=h-gh):return None
            for j,v in enumerate(mask[off:off+size]):
                row,col=divmod(j,gw);k=(yy+row)*w+xx+col
                alpha=((v+(v>>7))*opacity)>>8
                dst[k]=sum((((dst[k]>>bit&255)*(256-alpha)+(ink>>bit&255)*alpha)>>8)<<bit for bit in (0,8,16,24))
            pen+=adv
        drawn+=1
    if scroll<=cl<scroll+drawn:
        b=base+(cl-scroll)*pitch;rect(x+cx,x+cx+2,b-32,b+8,caret)
    return struct.pack('<%dI'%len(dst),*dst),drawn

def main():
    entries,shape,_,doc,raster=setup(ROOT/'r30s/expanded.pzc')
    layoutnative=native((Path(__file__).with_name('295.bin')).read_bytes())
    raw=(Path(__file__).with_name('297.bin')).read_bytes();assert raw==body()
    renderer=native(raw);atlas=C.create_string_buffer(entries[291]);mixed=Mixed()
    def make(view,w=256,h=192,scroll=0,opacity=256,alternate=False):
        d=(w,h,12,42,0x15362a,0xf1f8f4,0xbcdde5,0x116c60,0x18362d,opacity,48,0,
            C.cast(raster,P).value,C.addressof(atlas),len(entries[291]),0)
        width=w-26
        n=layoutnative(view,len(view),width,0,None,0)
        assert n>0,n
        layout=C.create_string_buffer(n);assert layoutnative(view,len(view),width,0,layout,n)==n
        header=struct.unpack_from('<8I',layout);cl,cx=header[3:5]
        if alternate:
            prev=struct.unpack_from('<8I',layout,32+32*(cl-1))
            assert cl>0 and cx==0 and prev[-1]==1
            cl,cx=cl-1,prev[-2]
        offset=scroll if scroll>=0 else header[2]-1
        packed=struct.pack('<12I4Q2Q2IQ2I',*d,C.addressof(layout),n,offset,0,C.cast(layoutnative,P).value,cl,cx)
        return d,layout,packed,offset,cl,cx
    overflow=0
    def verify(s,w=256,h=192,scroll=0,opacity=256,alternate=False):
        v=expect(mixed,s);d,l,desc,offset,cl,cx=make(v,w,h,scroll,opacity,alternate)
        want=oracle(entries[291],v,l.raw,d,offset,cl,cx)
        output=C.create_string_buffer(b'Q'*(w*h*4+32),w*h*4+32)
        got=renderer(v,len(v),desc,len(desc),C.byref(output,16),w*h)
        if want is None:
            nonlocal overflow
            overflow+=1
            assert got<0 and output.raw==b'Q'*(w*h*4+32)
            return 0
        else:
            pixels,rows=want
            assert got==rows,(got,rows,struct.unpack_from('<8I',l))
            if output.raw!=b'Q'*16+pixels+b'Q'*16:
                off=next(i for i,(a,b) in enumerate(zip(output.raw[16:-16],pixels)) if a!=b)
                raise AssertionError((off//4%w,off//4//w,output.raw[16+off:20+off].hex(),pixels[off:off+4].hex()))
        return w*h*4
    cases=[('',0,0,'',0),('Hello world',3,7,'',0),('বাংলা Hello',0,18,'',0),('English\nবাংলা\nকর্ম\nHello\nworld',0,0,'',0),('A\nV',1,3,'',0),('\n\n',1,2,'',0),('বাংলা',0,0,'কর্ম',3)]
    total=0;count=0
    for s,c,a,pre,pc in cases:
        # UTF-8-safe supplied source offsets
        v=state(s,c,a,pre,pc)
        for offset in (0,-1):
            total+=verify(v,scroll=offset);count+=1
    long='English words repeated repeatedly over the line with বাংলা text'
    s=state(long,0,len(long.encode()))
    for offset in (0,1,-1):
        total+=verify(s,w=180,scroll=offset);count+=1
    # Force a genuine soft line boundary; test both canonical and upstream caret.
    view=expect(mixed,s);d,l,raw,_,_,_=make(view,w=180)
    first=struct.unpack_from('<8I',l,32);assert first[-1]==1
    for alt in (False,True):
        total+=verify(state(long,first[5],first[5]),w=180,alternate=alt);count+=1
    rng=random.Random(30297)
    for _ in range(100):
        s=' '.join(rng.choices(['A','AV','English','বাংলা','প্রিয়','Hello','world','কর্ম','\n'],k=rng.randrange(1,22)))
        src=state(s,0,len(s.encode()))
        total+=verify(src,w=rng.choice([180,256,560]),scroll=rng.choice([0,-1]),opacity=rng.randrange(257));count+=1
    print('PASS',count-overflow,'native viewport/oracle pixel groups;',overflow,'atomic clipping refusals;',total,'compared pixel bytes')
    v=expect(mixed,state(long,0,0));d,l,desc,_,_,_=make(v,w=180)
    output=C.create_string_buffer(b'Q'*(d[0]*d[1]*4),d[0]*d[1]*4)
    def refuse(descriptor=desc,view=v,viewlen=None,desclen=None,count=None,out=output):
        got=renderer(view,len(view) if viewlen is None else viewlen,descriptor,len(descriptor) if desclen is None else desclen,out,d[0]*d[1] if count is None else count)
        assert got<0,got
        assert output.raw==b'Q'*len(output)
    for off,val in [(0,0),(4,257),(8,1000),(12,31),(16,0x1000000),(36,257),(40,39),(44,1),(96,0xffffffff),(100,1),(112,0xffffffff),(116,9999)]:
        bad=bytearray(desc);struct.pack_into('<I',bad,off,val);refuse(bytes(bad))
    for off,val in [(48,0),(56,0),(64,0),(72,1),(80,0),(88,0),(104,0)]:
        bad=bytearray(desc);struct.pack_into('<Q',bad,off,val);refuse(bytes(bad))
    for off in (0,4,8,12,16,20,24,28,32,60,len(l)-4):
        old=l[off];l[off]=bytes((old[0]^1,));refuse();l[off]=old
    for n in (0,31,len(v)-1,len(v)+1,196641):refuse(viewlen=n)
    for n in (0,112,119,121):refuse(desclen=n)
    refuse(count=0);refuse(count=d[0]*d[1]-1)
    refuse(out=l)
    print('PASS malformed/stale layout, affinity, oversized and alias refusals remain atomic')
    # Actual exact extents adjacent to inaccessible guard pages; view and
    # layout readable but not writable, canvas remains exact-size writable.
    page=mmap.PAGESIZE;maps=[]
    libc=C.CDLL(None);libc.mprotect.argtypes=[P,C.c_size_t,C.c_int]
    def guarded(data,readonly):
        extent=(len(data)+page-1)//page*page
        m=mmap.mmap(-1,extent+2*page,prot=3)
        start=C.addressof(C.c_char.from_buffer(m));addr=start+page+extent-len(data)
        C.memmove(addr,data,len(data))
        assert libc.mprotect(start,page,0)==0
        assert libc.mprotect(start+page+extent,page,0)==0
        if readonly:assert libc.mprotect(start+page,extent,1)==0
        maps.append(m);return addr
    gv=guarded(v,True);gl=guarded(l.raw,True);gc=guarded(b'Q'*len(output),False)
    gd=bytearray(desc);struct.pack_into('<Q',gd,80,gl);gp=guarded(bytes(gd),True)
    wanted=oracle(entries[291],v,l.raw,d,0,0,0);assert wanted is not None
    assert renderer(gv,len(v),gp,len(desc),gc,d[0]*d[1])==wanted[1]
    assert C.string_at(gc,len(output))==wanted[0]
    assert C.string_at(gv,len(v))==v and C.string_at(gl,len(l))==l.raw
    assert C.string_at(gp,len(desc))==gd
    print('PASS guarded exact canvas and read-only guarded view/layout/descriptor')
    samples=[]
    for _ in range(120):
        t=time.perf_counter_ns();got=renderer(v,len(v),desc,len(desc),output,d[0]*d[1]);samples.append(time.perf_counter_ns()-t);assert got>0
    print('Benchmark 120 calls:',round(statistics.median(samples)/1e3,2),'us median;',round(sorted(samples)[113]/1e3,2),'us p95')
if __name__=='__main__':main()
