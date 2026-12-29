"""Independent N1/N2, I1/I2 and L1 oracle; official native final levels."""
import ctypes as C,mmap,struct,sys,json,random,gzip,itertools,subprocess,runpy
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
prev=runpy.run_path(str(R/'r30cu/test.py'));n0=prev['oracle'];first_strong=prev['first_strong'];external_final=prev['final_levels'];PROPS=prev['PROPS'];BR=prev['BR']
from data import CLASSES
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(i,*args):
    b=(H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0;maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def strong(t):return 0 if t==0 else 1 if t in (1,3,6) else None
def oracle(cps,base):
    w=n0(cps,base);rr=[w[i:i+24] for i in range(0,len(w),24)]
    types=[r[22] for r in rr];lev=[r[2] for r in rr]
    # Independent sequence-list snapshot, group maximal neutral spans.
    for i,r in enumerate(rr):
        if not r[11]&2:continue
        seq=[i]
        while (n:=int.from_bytes(rr[seq[-1]][6:8],'little'))!=65535:seq.append(n)
        original=[strong(types[j]) for j in seq];p=0
        for neutral,g in itertools.groupby(original,key=lambda v:v is None):
            length=len(list(g))
            if neutral:
                left=original[p-1] if p else r[8]
                right=original[p+length] if p+length<len(seq) else r[9]
                d=left if left==right else r[10]%2
                for j in seq[p:p+length]:types[j]=d
            p+=length
    # Explicit independent lookup matrix (type order L,R,EN,AN).
    for i,t in enumerate(types):
        if t==255:continue
        lev[i]+={0:{0:0,1:1,3:2,6:2},1:{0:1,1:0,3:1,6:1}}[lev[i]%2][t]
    # Previous independently verified external L1 applies forward resets.
    final=[255 if v=='x' else int(v) for v in external_final(w,base)]
    return b''.join(r+bytes([types[i],lev[i],final[i],0,0,0,0,0]) for i,r in enumerate(rr))
def rows(name):return gzip.decompress((R/'r30cr/source'/name).read_bytes()).decode().splitlines()
def main():
    x=native(197,P,Q,P,Q,P,Q);t=native(198,P,Q,P,Q,P,Q)
    asset=(R/'r30cq/fixtures/186.bin').read_bytes()
    reps=[None]*23
    for c,p in enumerate(PROPS):
        k=p&31
        if reps[k] is None and c not in BR and not 0xd800<=c<=0xdfff:reps[k]=c
        if all(v is not None for v in reps):break
    def check(cps,base):
        w=oracle(cps,base);n=len(cps);inp=struct.pack('<'+'I'*n,*cps);out=C.create_string_buffer(b'Z'*(n*32+2),n*32+2)
        got=x(inp,n,asset,base,C.byref(out,1) if n else None,n)
        assert got==n and out.raw==b'Z'+w+b'Z',(cps,base,got,[(i,list(out.raw[i*32+1:(i+1)*32+1]),list(w[i*32:(i+1)*32])) for i in range(n) if out.raw[i*32+1:(i+1)*32+1]!=w[i*32:(i+1)*32]][:8])
        return out.raw[1:-1]
    def text_check(b,mode,cps,base):
        w=oracle(cps,base);n=len(cps);out=C.create_string_buffer(b'Z'*(len(w)+2),len(w)+2)
        got=t(b,len(b),asset,mode,C.byref(out,1) if n else None,n)
        assert got==n and out.raw==b'Z'+w+b'Z',(b,mode,got,list(out.raw),list(w))
        return out.raw[1:-1]
    # Hand-derived resolved type, pre-L1 and final level for every scalar.
    F=255
    hand=[
      ('A א',0,[(0,0,0),(0,0,0),(1,1,1)]),
      ('א A',1,[(1,1,1),(1,1,1),(0,2,2)]),
      ('א 1 א',0,[(1,1,1),(1,1,1),(3,2,2),(1,1,1),(1,1,1)]),
      ('A ١ A',0,[(0,0,0),(0,0,0),(6,2,2),(0,0,0),(0,0,0)]),
      ('א(A)א',0,[(1,1,1),(0,0,0),(0,0,0),(0,0,0),(1,1,1)]),
      ('\u202bא  \u202c',0,[(F,F,F),(1,1,1),(1,1,0),(1,1,0),(F,F,F)]),
      ('\u202bא \tA\u202c',0,[(F,F,F),(1,1,1),(1,1,0),(1,1,0),(0,2,2),(F,F,F)]),
      ('\u202bא \u202c\n',0,[(F,F,F),(1,1,1),(1,1,0),(F,F,F),(0,0,0)]),
      ('A\u2067א\u2069B',0,[(0,0,0),(0,0,0),(1,1,1),(0,0,0),(0,0,0)]),
      ('\u2067א\u2069',0,[(0,0,0),(1,1,1),(0,0,0)]),
      ('',0,[])]
    for s,b,want in hand:
        w=check(list(map(ord,s)),b);got=[tuple(w[i+24:i+27]) for i in range(0,len(w),32)];assert got==want,(s,b,got,want)
    # All 23 Bidi classes, all three-scalar sequences and both base directions.
    short=0
    for k in range(4):
        for seq in itertools.product(range(23),repeat=k):
            if 10 in seq[:-1]:continue
            for b in (0,1):check([reps[v] for v in seq],b);short+=1
    rng=random.Random(30198);deep=0
    pool=list(BR)+[ord(c) for c in 'Aאا12١+ $\u0301\u2066\u2067\u2068\u2069\u202a\u202b\u202c\u202d\u202e\t']
    for i in range(1000):
        cps=rng.choices(pool,k=rng.randrange(0,400))
        for b in (0,1):check(cps,b);deep+=1
    for k in (62,63,64,125,126,127,250,511):
        for initiator in (0x202b,0x202a,0x2067,0x2066):
            cps=[initiator]*k+[0x61]+[0x202c if initiator in (0x202b,0x202a) else 0x2069]*k
            for b in (0,1):check(cps,b);deep+=1
    official=class_cases=0;cli=[]
    for row in rows('BidiCharacterTest.txt.gz'):
        cp,d,p,levels=row.split(';');cps=[int(k,16) for k in cp.split()];b=''.join(map(chr,cps)).encode();d,p=int(d),int(p)
        got=text_check(b,d,cps,p);ls=levels.split()
        assert ['x' if v==255 else str(v) for v in got[26::32]]==ls,(row,list(got[26::32]))
        official+=1
        if official%997==0:cli.append((b,d,got))
    for row in rows('BidiTest.txt.gz'):
        if row.startswith('@Levels:'):ls=row.split(':')[1].split();continue
        s,flags=row.split(';');seq=[CLASSES.index(c) for c in s.split()];cps=[reps[c] for c in seq]
        for bit,base in ((1,first_strong(seq,False)),(2,0),(4,1)):
            if int(flags,16)&bit:
                got=check(cps,base);assert ['x' if v==255 else str(v) for v in got[26::32]]==ls,(row,base,ls,list(got[26::32]))
                class_cases+=1
    out=C.create_string_buffer(b'Z'*32768,32768);bad=[b'\xff',b'A\xff',b'\xed\xa0\x80',b'\xc0\x80',b'a\nb',b'a'*1025]
    for b in bad:
        for mode in (0,1,2):assert t(b,len(b),asset,mode,out,1024)<0 and out.raw==b'Z'*32768
    for cp in (0xd800,0xdfff,0x110000,0xffffffff):
        assert x(struct.pack('<I',cp),1,asset,0,out,1024)==-22 and out.raw==b'Z'*32768
    raw=struct.pack('<4I',65,40,1488,41)
    for args,err in [((None,1,asset,0,out,1),-22),((raw,4,asset,2,out,1024),-22),((raw,4,asset,0,out,1),-28),((raw,4,None,0,out,1024),-22),((raw,1025,asset,0,out,1024),-22)]:
        assert x(*args)==err and out.raw==b'Z'*32768
    assert x(raw,4,asset,0,None,0)==4;assert t(b'',0,asset,2,None,0)==0
    cps=[0x202b]+[0x61]*1023;raw=struct.pack('<1024I',*cps);w=oracle(cps,0);buf=C.create_string_buffer(raw+bytes(28672),32768);assert x(buf,1024,asset,0,buf,1024)==1024 and buf.raw==w
    result=dict(hand_vectors=len(hand),exhaustive_short_cases=short,deep_seeded_cases=deep,official_native_final_level_character_cases=official,official_native_final_level_class_cases=class_cases,invalid_utf8_cases=len(bad)*3,invalid_scalar_cases=4,invalid_abi_cases=5,query_cases=2,capacity_alias_cases=1)
    exe=H/'fixtures/bidi-levels'
    if exe.exists():
        for b,m,w in cli:
            p=subprocess.run([exe],input=bytes([m])+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(0,w,b''),(b,p)
        for b in bad:
            p=subprocess.run([exe],input=b'\x02'+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(2,b'',b'')
        result['actual_cli_cases']=len(cli)+len(bad)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
