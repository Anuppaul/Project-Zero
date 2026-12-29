"""Independent W-rule list oracle and official eligible final-level subset."""
import ctypes as C,mmap,struct,sys,json,random,gzip,itertools,subprocess,runpy
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
prev=runpy.run_path(str(R/'r30cs/test.py'));explicit=prev['explicit'];first_strong=prev['first_strong'];graph=prev['oracle']
from data import CLASSES,properties
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(i,*args):
    b=(H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0;maps.append(m)
    return C.CFUNCTYPE(S,*args)(p)
def resolve(types,sos):
    # Separate semantic passes. W2/W7 search backwards, W4 snapshots,
    # W5 operates on maximal group ranges (different from native passes).
    t=list(types)
    for i,v in enumerate(t):
        if v==8:
            p=t[i-1] if i else sos
            t[i]=13 if p in (19,20,21,22) else p
    for i,v in enumerate(t):
        if v==3 and next((x for x in reversed(t[:i]) if x in (0,1,2)),sos)==2:t[i]=6
    t=[1 if v==2 else v for v in t]
    before=t.copy()
    for i in range(1,len(t)-1):
        l,c,r=before[i-1:i+2]
        if l==r and ((c==4 and l==3) or (c==7 and l in (3,6))):t[i]=l
    k=0
    for v,g in itertools.groupby(t.copy()):
        n=len(list(g))
        if v==5 and ((k>0 and t[k-1]==3) or (k+n<len(t) and t[k+n]==3)):t[k:k+n]=[3]*n
        k+=n
    t=[13 if v in (4,5,7) else v for v in t]
    before=t.copy()
    for i,v in enumerate(before):
        if v==3 and next((x for x in reversed(before[:i]) if x in (0,1)),sos)==0:t[i]=0
    return t
def oracle(r,base):
    g=graph(r,base);rr=list(struct.iter_unpack('<4B',r));gg=list(struct.iter_unpack('<HH4B',g))
    types=[255]*len(rr)
    for i,(_,_,sos,eos,lev,flags) in enumerate(gg):
        if not flags&2:continue
        seq=[i]
        while gg[seq[-1]][1]!=65535:seq.append(gg[seq[-1]][1])
        for j,t in zip(seq,resolve([rr[j][1] for j in seq],sos)):types[j]=t
    return b''.join(r[i*4:i*4+4]+g[i*8:i*8+8]+bytes([v,0,0,0]) for i,v in enumerate(types))
def rows(name):return gzip.decompress((R/'r30cr/source'/name).read_bytes()).decode().splitlines()
def final_subset(w,levels):
    # In fully strong/number-only intermediate paragraphs there is no
    # neutral/bracket resolution left, and exclude original L1-sensitive
    # whitespace/isolate types. The small external I1/I2 check is NOT runtime.
    rr=[w[i:i+16] for i in range(0,len(w),16)]
    if any(x[12]!=255 and (x[12] not in (0,1,3,6) or x[0] in (10,11,12,19,20,21,22)) for x in rr):return False
    want=[]
    for x in rr:
        if x[12]==255:want.append('x');continue
        lev,v=x[2],x[12]
        delta=(0 if v==1 else 1) if lev%2 else (0 if v==0 else 1 if v==1 else 2)
        want.append(str(lev+delta))
    assert want==levels,(list(rr),want,levels)
    return True
def main():
    x=native(193,P,Q,Q,P,Q,Q);t=native(194,P,Q,P,Q,P,Q)
    asset=(R/'r30cq/fixtures/186.bin').read_bytes();props=properties()
    def check(seq,base,expected=None):
        r=explicit(seq,base);w=oracle(r,base);n=len(seq);out=C.create_string_buffer(b'Z'*(n*16+2),n*16+2)
        if expected is not None:assert list(w[12::16])==expected,(seq,base,list(w[12::16]),expected)
        got=x(r,n,base,C.byref(out,1) if n else None,n,0)
        assert got==n and out.raw==b'Z'+w+b'Z',(seq,base,got,list(out.raw[13:-1:16]),list(w[12::16]))
        return w
    def text_check(b,mode,seq,base):
        w=oracle(explicit(seq,base),base);n=len(seq);out=C.create_string_buffer(b'Z'*(len(w)+2),len(w)+2)
        got=t(b,len(b),asset,mode,C.byref(out,1) if n else None,n)
        assert got==n and out.raw==b'Z'+w+b'Z',(b,mode,got,list(out.raw[13:-1:16]),list(w[12::16]))
        return w
    hand=[
      ([8,8,3],1,[1,1,3]),([2,13,3],0,[1,13,6]),([2,8,3],0,[1,1,6]),
      ([3,4,3],1,[3,3,3]),([6,7,6],0,[6,6,6]),([6,4,6],0,[6,13,6]),
      ([3,7,6],1,[3,13,6]),([5,5,3,5,5],1,[3,3,3,3,3]),
      ([6,5,5,6],1,[6,13,13,6]),([0,13,3,5],1,[0,13,0,0]),
      ([3,4,4,3],1,[3,13,13,3]),([3,9,4,9,3],1,[3,255,3,255,3]),
      ([1,20,2,22,3],1,[1,20,1,22,3]),
      ([20,22,8,8],0,[20,22,13,13]),
      ([0,20,2,22,3],0,[0,20,1,22,0]),
      ([17,3,5,18,3],0,[255,1,1,255,3]),
      ([2,19,0,22,3],0,[1,19,0,22,6]),([3,5,9,5,3],1,[3,3,255,3,3]),([],0,[])]
    for seq,b,e in hand:check(seq,b,e)
    # An overflow isolate does not raise the level; NSM follows it in
    # the same isolating sequence and W1 must change it to ON.
    w=check([20]*64+[8],0);assert w[-4]==13 and w[-14]==125
    n=0
    for k in range(4):
        for s in itertools.product(range(23),repeat=k):
            if 10 in s[:-1]:continue
            for base in (0,1):check(s,base);n+=1
    rng=random.Random(30194);deep=0
    for i in range(1000):
        s=rng.choices([0,1,2,3,4,5,6,7,8,9,13,*range(14,23)],k=rng.randrange(1,1025))
        for base in (0,1):check(s,base);deep+=1
    for typ in (5,8,20,21):
        for k in (63,125,250,511):
            s=([typ]*k+[3]+[typ]*k)
            for base in (0,1):check(s,base);deep+=1
    official=class_cases=char_subset=class_subset=0;cli=[]
    for row in rows('BidiCharacterTest.txt.gz'):
        cps,d,p,levels=row.split(';');seq=[props[int(k,16)]&31 for k in cps.split()];b=''.join(chr(int(k,16)) for k in cps.split()).encode();d,p=int(d),int(p)
        got=text_check(b,d,seq,p);ls=levels.split();assert [v==255 for v in got[12::16]]==[v=='x' for v in ls]
        char_subset+=final_subset(got,ls);official+=1
        if official%997==0:cli.append((b,d,got))
    for row in rows('BidiTest.txt.gz'):
        if row.startswith('@Levels:'):ls=row.split(':')[1].split();mask=[v=='x' for v in ls];continue
        s,flags=row.split(';');seq=[CLASSES.index(c) for c in s.split()]
        for bit,base in ((1,first_strong(seq,False)),(2,0),(4,1)):
            if int(flags,16)&bit:
                got=check(seq,base);assert [v==255 for v in got[12::16]]==mask
                class_subset+=final_subset(got,ls);class_cases+=1
    s=[0,17,19,0,22,18,21,1,22,9,10];r=explicit(s,0);out=C.create_string_buffer(b'Z'*16384,16384);mut=0
    for i in range(len(r)):
        for bit in range(8):
            m=bytearray(r);m[i]^=1<<bit
            assert x(bytes(m),len(s),0,out,1024,0)<0 and out.raw==b'Z'*16384;mut+=1
    bad=[b'\xff',b'A\xff',b'\xed\xa0\x80',b'\xc0\x80',b'a\nb',b'a'*1025]
    for b in bad:
        for mode in (0,1,2):assert t(b,len(b),asset,mode,out,1024)<0 and out.raw==b'Z'*16384
    for args,err in [((None,1,0,out,1,0),-22),((r,len(s),2,out,1024,0),-22),((r,len(s),0,out,1,0),-28),((r,len(s),0,out,1024,1),-22),((r,1025,0,out,1024,0),-22)]:
        assert x(*args)==err and out.raw==b'Z'*16384
    assert x(r,len(s),0,None,0,0)==len(s);assert t(b'',0,asset,2,None,0)==0
    r=explicit([3]*1024,1);w=oracle(r,1);buf=C.create_string_buffer(r+bytes(12288),16384);assert x(buf,1024,1,buf,1024,0)==1024 and buf.raw==w
    result=dict(hand_vectors=len(hand)+1,exhaustive_short_cases=n,deep_and_seeded_cases=deep,official_character_inputs=official,official_class_mode_inputs=class_cases,official_character_final_level_subset=char_subset,official_class_final_level_subset=class_subset,invalid_explicit_mutations=mut,invalid_utf8_cases=len(bad)*3,invalid_abi_cases=5,query_cases=2,capacity_alias_cases=1)
    exe=H/'fixtures/bidi-weak'
    if exe.exists():
        for b,m,w in cli:
            p=subprocess.run([exe],input=bytes([m])+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(0,w,b''),(b,p)
        for b in bad:
            p=subprocess.run([exe],input=b'\x02'+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(2,b'',b'')
        result['actual_cli_cases']=len(cli)+len(bad)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
