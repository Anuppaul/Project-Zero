"""Independent native differential verification of 301–303."""
from pathlib import Path
import ctypes as C,struct,sys,random,mmap,time,statistics
ROOT=Path(__file__).resolve().parents[1];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'r30t'),str(ROOT/'r30v')]
from test_display import state,expect
from test_text import setup,native,Mixed,P,Q
from test_viewport import oracle as pixel_oracle
from oracle_default import flags,vectors,asset
from layout_oracle import oracle as layout_oracle

def main():
    entries,shape,_,_,_=setup(ROOT/'r30s/expanded.pzc')
    m,lay,paint=(native((HERE/f'{k}.bin').read_bytes()) for k in (301,302,303))
    older=native((ROOT/'r30v/295.bin').read_bytes())
    oldmap=native(__import__('build').records((ROOT/'r30v/expanded.pzc').read_bytes())[167][2])
    table=C.create_string_buffer(asset,len(asset));guard=b'Q'*16
    def mapcheck(s):
        raw=s.encode();ref=flags(s);n=len(ref)
        assert m(raw,len(raw),table,len(asset),None,0)==n
        dst=C.create_string_buffer(guard+b'Q'*n+guard,n+32)
        assert m(raw,len(raw),table,len(asset),C.byref(dst,16),n)==n and dst.raw==guard+ref+guard
        if n>1:assert m(raw,len(raw),table,len(asset),C.byref(dst,16),n-1)==-28 and dst.raw==guard+ref+guard
        if len(raw)<=1024:
            olddst=C.create_string_buffer(n)
            assert oldmap(raw,len(raw),table,len(asset),olddst,n)==n and olddst.raw==ref
        return ref
    count=diff=0
    for s,tail in vectors():
        ref=mapcheck(s);count+=1;diff+=tail!=ref
    assert count==10274 and diff==34
    print('PASS',count,'official Unicode 15.1 inputs vs independent default-policy oracle; 34 tailoring-specific differences; all old/new ID167 bytes equal')
    long=['A'*2048,' '*2048,'\n'*2048,'('+' '*2046+')','A'+' '*2046+'B','A'*1023+' '+')'+'A'*1023,
          'A'*1023+'-'+'1'+'A'*1023,'A'*1023+'\r\n'+'A'*1023,'\U0001f1e6'*512,'1'*2048]
    rng=random.Random(30301)
    for _ in range(100):long.append(''.join(rng.choices(['A',' ','(',')',',','-','1','\n','\r','•','é','ক','\u0301'],k=700)))
    for s in long:mapcheck(s)
    print('PASS',len(long),'extended-context maps including 2048 bytes')
    for raw in [b'\xff',b'\xed\xa0\x80',b'A'*2049]:
        b=C.create_string_buffer(b'Q'*2049,2049)
        assert m(raw,len(raw),table,len(asset),b,len(b))<0 and b.raw==b'Q'*2049
    doc=native((ROOT/'r30v/298.bin').read_bytes());editor=native(entries[288]);model=native((ROOT/'r30t/293.bin').read_bytes())
    cb=(Q*4)(C.cast(editor,P).value,C.cast(doc,P).value,C.addressof(shape),32)
    mixed=Mixed();mixed.cp.add(0x2022);mixed.namespace[526]=955
    ra=native((ROOT/'r30v/300.bin').read_bytes());am=(ROOT/'r30v/299.bin').read_bytes();atlas=C.create_string_buffer(am)
    oldra=native(entries[292]);oldam=entries[291];oldatlas=C.create_string_buffer(oldam)
    def project(st):
        n,c,a,np,pc,src,p=struct.unpack('<5I1024s1024s',st)
        displayed=src[:c]+p[:np]+src[c:n]
        v=expect(mixed,st);size=model(st,2068,cb,32,None,0);assert size==len(v),(size,st[:20],displayed)
        b=C.create_string_buffer(size);assert model(st,2068,cb,32,b,size)==size and b.raw==v
        source=C.create_string_buffer(displayed,max(1,len(displayed)))
        bd=(Q*5)(C.addressof(source),len(displayed),C.cast(m,P).value,C.addressof(table),len(asset))
        return v,displayed,source,bd
    successes=bad=bytes_checked=changes=0
    def verify_layout(st,w):
        nonlocal successes,bad,bytes_checked,changes
        v,s,source,bd=project(st);ptr=C.addressof(bd)
        want=layout_oracle(v,w,s);n=lay(v,len(v),w,ptr,None,0)
        if want is None:
            assert n==-28,(n,w,s)
            out=C.create_string_buffer(guard*4,64)
            assert lay(v,len(v),w,ptr,out,64)==-28 and out.raw==guard*4
            bad+=1;return
        assert n==len(want),(n,len(want),w,s)
        out=C.create_string_buffer(guard+b'Q'*n+guard,n+32)
        assert lay(v,len(v),w,ptr,C.byref(out,16),n)==n and out.raw==guard+want+guard,(w,s)
        assert lay(v,len(v),w,ptr,C.byref(out,16),n-1)==-28 and out.raw==guard+want+guard
        prev=older(v,len(v),w,0,None,0)
        if prev>0:
            b=C.create_string_buffer(prev);assert older(v,len(v),w,0,b,prev)==prev
            changes+=b.raw!=want
        successes+=1;bytes_checked+=n
    cases=['','A','AV','A-B C','before-after next','A/B C','( A B ) C','A\u00a0B C','বাংলা। বাংলা','A•B C','Project Zero   •   বাংলা লেখা','é','কর্ম\nবাংলা','\n','\n\n','A—B C','A $12.34 B','A (3)$ B']
    for s in cases:
        for w in [2,30,50,70,100,180,1024]:verify_layout(state(s,0,len(s.encode())),w)
    for i in range(500):
        tokens=rng.choices(['A','AV','A-B','A/B','বাংলা','প্রিয়','কর্ম','A\u00a0B','A—B','A•B','(','B)','\n','।'],k=rng.randrange(1,20))
        s=' '.join(tokens);ix=rng.randrange(len(tokens)+1);cur=len(' '.join(tokens[:ix]).encode())
        p=rng.choice(['','বাংলা','•','A-B','\n','A B'])
        verify_layout(state(s,cur,0,p,len(p.encode())),rng.choice([50,70,90,100,140,300,1024]))
    verify_layout(state('\n'*1024,0,0,'\n'*1024,1024),2)
    verify_layout(state('A'*1024,1024,0,'B'*1024,1024),1024)
    assert changes>0
    print('PASS',successes,'exact integrated layouts / query-write-short capacity;',bad,'narrow refusals;',bytes_checked,'compared layout bytes;',changes,'intentional changes from ID295 space-only policy')
    nview=pbytes=clips=0
    for i in range(120):
        s=rng.choice(cases) if i<20 else ' '.join(rng.choices(['A-B','AV','A/B','বাংলা','কর্ম','A—B','Hello','\n','।'],k=rng.randrange(1,20)))
        p=rng.choice(['','A-B','কর্ম','•']);st=state(s,0,len(s.encode()),p,len(p.encode()))
        v,text,source,bd=project(st);ptr=C.addressof(bd);ww=rng.choice([180,256,560]);hh=192
        n=lay(v,len(v),ww-26,ptr,None,0);assert n>0
        l=C.create_string_buffer(n);assert lay(v,len(v),ww-26,ptr,l,n)==n and l.raw==layout_oracle(v,ww-26,text)
        _,_,lines,cl,cx,*_=struct.unpack_from('<8I',l);scroll=rng.choice([0,lines-1])
        for mask,a,r in [(am,atlas,ra)]+([(oldam,oldatlas,oldra)] if '•'.encode() not in text else []):
            d=(ww,hh,12,42,0x15362a,0xf1f8f4,0xbcdde5,0x116c60,0x18362d,rng.randrange(257),48,0,C.cast(r,P).value,C.addressof(a),len(mask),0)
            packed=struct.pack('<12I4Q2Q2IQ2IQ',*d,C.addressof(l),n,scroll,0,C.cast(lay,P).value,cl,cx,ptr)
            assert len(packed)==128
            wanted=pixel_oracle(mask,v,l.raw,d,scroll,cl,cx)
            output=C.create_string_buffer(guard+b'Q'*(ww*hh*4)+guard,ww*hh*4+32)
            got=paint(v,len(v),packed,128,C.byref(output,16),ww*hh)
            if wanted is None:
                assert got<0 and output.raw==guard+b'Q'*(ww*hh*4)+guard;clips+=1
            else:
                assert got==wanted[1] and output.raw==guard+wanted[0]+guard,(got,wanted[1],text)
                nview+=1;pbytes+=len(wanted[0])
    print('PASS',nview,'native viewport cases,',pbytes,'pixel bytes,',clips,'atomic clipping refusals')
    pg=mmap.PAGESIZE;lib=C.CDLL(None);lib.mprotect.argtypes=[P,C.c_size_t,C.c_int];keep=[]
    def guarded(b,ro):
        ext=(len(b)+pg-1)//pg*pg;mm=mmap.mmap(-1,ext+2*pg,prot=3);base=C.addressof(C.c_char.from_buffer(mm));ptr=base+pg+ext-len(b);C.memmove(ptr,b,len(b))
        assert lib.mprotect(base,pg,0)==0 and lib.mprotect(base+pg+ext,pg,0)==0
        if ro:assert lib.mprotect(base+pg,ext,1)==0
        keep.append(mm);return ptr
    gr=guarded(b'A'*2048,True);ga=guarded(asset,True);gm=guarded(b'Q'*2049,False)
    assert m(gr,2048,ga,len(asset),gm,2049)==2049 and C.string_at(gm,2049)==flags('A'*2048)
    assert m(gr,2048,ga,len(asset),gm,2048)==-28 and C.string_at(gm,2049)==flags('A'*2048)
    v,text,source,bd=project(state('A-B বাংলা। A/B',0,0));want=layout_oracle(v,120,text)
    gv=guarded(v,True);gs=guarded(text,True);gd=guarded(struct.pack('<5Q',gs,len(text),C.cast(m,P).value,ga,len(asset)),True);go=guarded(b'Q'*len(want),False)
    assert lay(gv,len(v),120,gd,go,len(want))==len(want) and C.string_at(go,len(want))==want
    assert lay(gv,len(v),120,gd,go,len(want)-1)==-28 and C.string_at(go,len(want))==want
    out=C.create_string_buffer(b'Q'*8192,8192);refs=0
    for ix,val in [(0,0),(0,2**64-2),(1,len(text)+1),(2,0),(3,0),(3,2**64-2),(4,len(asset)-1)]:
        b=(Q*5)(*bd);b[ix]=val
        assert lay(v,len(v),120,C.addressof(b),out,len(out))<0 and out.raw==b'Q'*8192;refs+=1
    for addr in [C.addressof(bd),C.addressof(source),C.addressof(table)]:
        assert lay(v,len(v),120,C.addressof(bd),addr,len(want))<0;refs+=1
    for ptr in (0,2**64-2):
        assert lay(v,len(v),120,ptr,out,len(out))<0 and out.raw==b'Q'*8192;refs+=1
    for raw in [b'\xff'+text[1:],b'\n'+text[1:]]:
        s=C.create_string_buffer(raw);dd=(Q*5)(C.addressof(s),len(raw),C.cast(m,P).value,C.addressof(table),len(asset))
        assert lay(v,len(v),120,C.addressof(dd),out,len(out))<0 and out.raw==b'Q'*8192;refs+=1
    print('PASS',refs,'descriptor/source/alias refusals and exact read-only guard-page map/layout transaction tests')
    samples=[]
    for _ in range(9):
        t=time.perf_counter_ns()
        for i in range(1000):assert lay(gv,len(v),120,gd,go,len(want))==len(want)
        samples.append((time.perf_counter_ns()-t)/1000)
    print('BENCH layout 9×1000 calls median',round(statistics.median(samples)),'ns/call')
    # Native ID303 preflight/stale-data/guard contract and paint measurement.
    ww,hh=180,192;v,text,source,bd=project(state('A-B বাংলা। A/B',0,0))
    ptr=C.addressof(bd);n=lay(v,len(v),ww-26,ptr,None,0);l=C.create_string_buffer(n)
    assert lay(v,len(v),ww-26,ptr,l,n)==n
    _,_,_,cl,cx,*_=struct.unpack_from('<8I',l)
    d=(ww,hh,12,42,0x15362a,0xf1f8f4,0xbcdde5,0x116c60,0x18362d,256,48,0,C.cast(ra,P).value,C.addressof(atlas),len(am),0)
    packed=struct.pack('<12I4Q2Q2IQ2IQ',*d,C.addressof(l),n,0,0,C.cast(lay,P).value,cl,cx,ptr)
    canv=C.create_string_buffer(b'Q'*(ww*hh*4),ww*hh*4);badcount=0
    def refusal(desc=packed,extent=128,dest=canv):
        nonlocal badcount
        assert paint(v,len(v),desc,extent,dest,ww*hh)<0 and canv.raw==b'Q'*len(canv)
        badcount+=1
    for length in [120,127,129]:refusal(extent=length)
    for addr in [0,2**64-2]:
        broken=bytearray(packed);struct.pack_into('<Q',broken,120,addr)
        refusal(bytes(broken))
    for dest in [C.addressof(bd),C.addressof(source),C.addressof(table),C.addressof(l)]:
        refusal(dest=dest)
    for offset in [0,4,8,12,16,20,24,28,32,n-4]:
        saved=l[offset];l[offset]=bytes([saved[0]^1]);refusal();l[offset]=saved
    gv2=guarded(v,True);gs2=guarded(text,True);gl2=guarded(l.raw,True)
    gb2=guarded(struct.pack('<5Q',gs2,len(text),C.cast(m,P).value,ga,len(asset)),True)
    gd2=bytearray(packed);struct.pack_into('<Q',gd2,80,gl2);struct.pack_into('<Q',gd2,120,gb2)
    gdp=guarded(bytes(gd2),True);gc=guarded(canv.raw,False)
    wanted=pixel_oracle(am,v,l.raw,d,0,cl,cx);assert wanted is not None
    assert paint(gv2,len(v),gdp,128,gc,ww*hh)==wanted[1] and C.string_at(gc,len(canv))==wanted[0]
    print('PASS',badcount,'ID303 malformed/alias/stale layout refusals and exact read-only guarded inputs/writable output')
    samples=[]
    for i in range(120):
        t=time.perf_counter_ns();assert paint(gv2,len(v),gdp,128,gc,ww*hh)==wanted[1];samples.append(time.perf_counter_ns()-t)
    print('BENCH viewport 120 calls median',round(statistics.median(samples)),'ns; p95',sorted(samples)[113],'ns')

if __name__=='__main__':main()
