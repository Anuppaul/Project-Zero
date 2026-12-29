"""Independent BD16/N0 oracle and external final-level differential."""
import ctypes as C,mmap,struct,sys,json,random,gzip,itertools,subprocess,runpy
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
prev=runpy.run_path(str(R/'r30ct/test.py'));explicit=prev['explicit'];first_strong=prev['first_strong'];weak=prev['oracle']
from data import CLASSES,properties,lines
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(i,*args):
    b=(H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0;maps.append(m);return C.CFUNCTYPE(S,*args)(p)
PROPS=properties()
BR={}
for row in lines('BidiBrackets'):
    a,b,t=map(str.strip,row.split(';'));BR[int(a,16)]=(int(b,16),t)
def canon(c):return 0x3009 if c==0x232a else c
def strong(t):return 0 if t==0 else 1 if t in (1,3,6) else None
def oracle(cps,base):
    cl=[PROPS[c]&31 for c in cps];w=weak(explicit(cl,base),base);rr=[w[i:i+16] for i in range(0,len(w),16)]
    types=[r[12] for r in rr];pairs=[65535]*len(rr);flags=[0]*len(rr)
    for i,r in enumerate(rr):
        if not r[11]&2:continue
        seq=[i]
        while (n:=int.from_bytes(rr[seq[-1]][6:8],'little'))!=65535:seq.append(n)
        stack=[];matched=[];overflow=False
        for j in seq:
            if types[j]!=13 or cps[j] not in BR:continue
            other,kind=BR[cps[j]]
            if kind=='o':
                if len(stack)==63:overflow=True;break
                stack.append((canon(other),j))
            else:
                for k in range(len(stack)-1,-1,-1):
                    if stack[k][0]==canon(cps[j]):
                        matched.append((stack[k][1],j));del stack[k:];break
        if overflow:
            for j in seq:flags[j]=8
            continue
        embed=r[10]%2;sos=r[8];pos={j:k for k,j in enumerate(seq)}
        for a,b in sorted(matched):
            pairs[a]=b;pairs[b]=a;flags[a]|=1;flags[b]|=2
            x,y=pos[a],pos[b]
            directions={strong(types[j]) for j in seq[x+1:y]}
            if embed in directions:d=embed
            elif 1-embed in directions:d=next((strong(types[j]) for j in reversed(seq[:x]) if strong(types[j]) is not None),sos)
            else:continue
            types[a]=types[b]=d;flags[a]|=4;flags[b]|=4
            for at in (x,y):
                for j in seq[at+1:]:
                    if cl[j]!=8:break
                    types[j]=d;flags[j]|=16
    return b''.join(rr[i]+struct.pack('<IHBB',c,pairs[i],types[i],flags[i]) for i,c in enumerate(cps))
def final_levels(w,base):
    # External test-only N1/N2, I1/I2, L1; not part of shipped runtime.
    rr=[w[i:i+24] for i in range(0,len(w),24)]
    types=[r[22] for r in rr];lev=[r[2] for r in rr];active=[i for i,r in enumerate(rr) if r[2]!=255]
    for i,r in enumerate(rr):
        if not r[11]&2:continue
        seq=[i]
        while (n:=int.from_bytes(rr[seq[-1]][6:8],'little'))!=65535:seq.append(n)
        p=0
        while p<len(seq):
            if strong(types[seq[p]]) is not None:p+=1;continue
            q=p+1
            while q<len(seq) and strong(types[seq[q]]) is None:q+=1
            l=strong(types[seq[p-1]]) if p else r[8];right=strong(types[seq[q]]) if q<len(seq) else r[9]
            d=l if l==right else r[10]%2
            for j in seq[p:q]:types[j]=d
            p=q
    for i in active:
        v=types[i];l=lev[i]
        assert v in (0,1,3,6)
        lev[i]+= (0 if v==1 else 1) if l%2 else (0 if v==0 else 1 if v==1 else 2)
    ws={12,19,20,21,22}
    for p,i in enumerate(active):
        if rr[i][0] in (10,11):
            lev[i]=base
            for j in reversed(active[:p]):
                if rr[j][0] not in ws:break
                lev[j]=base
    for j in reversed(active):
        if rr[j][0] not in ws:break
        lev[j]=base
    return ['x' if x==255 else str(x) for x in lev]
def rows(name):return gzip.decompress((R/'r30cr/source'/name).read_bytes()).decode().splitlines()
def main():
    x=native(195,P,Q,P,Q,P,Q);t=native(196,P,Q,P,Q,P,Q)
    asset=(R/'r30cq/fixtures/186.bin').read_bytes()
    # Deterministic representatives for BidiTest classes, none paired brackets.
    reps=[None]*23
    for c,p in enumerate(PROPS):
        k=p&31
        if reps[k] is None and c not in BR and not 0xd800<=c<=0xdfff:reps[k]=c
        if all(v is not None for v in reps):break
    def check(cps,base):
        w=oracle(cps,base);n=len(cps);inp=struct.pack('<'+'I'*n,*cps);out=C.create_string_buffer(b'Z'*(n*24+2),n*24+2)
        got=x(inp,n,asset,base,C.byref(out,1) if n else None,n)
        assert got==n and out.raw==b'Z'+w+b'Z',(cps,base,got,[(i,list(out.raw[i*24+1:(i+1)*24+1]),list(w[i*24:(i+1)*24])) for i in range(n) if out.raw[i*24+1:(i+1)*24+1]!=w[i*24:(i+1)*24]][:8])
        return w
    def text_check(b,mode,cps,base):
        w=oracle(cps,base);n=len(cps);out=C.create_string_buffer(b'Z'*(len(w)+2),len(w)+2)
        got=t(b,len(b),asset,mode,C.byref(out,1) if n else None,n)
        assert got==n and out.raw==b'Z'+w+b'Z',(b,mode,got,list(out.raw),list(w))
        return w
    hand=[
      ('A(א)B',0,[(1,3,0),(3,1,0)]),
      ('א(א)B',0,[(1,3,1),(3,1,1)]),
      ('א(Aא)B',0,[(1,4,0),(4,1,0)]),
      ('A( )B',0,[(1,3,13),(3,1,13)]),
      ('A([א)B]',0,[(1,4,0),(4,1,0)]),
      ('A〈א〉B',0,[(1,3,0),(3,1,0)]),
      ('א〈א〉B',0,[(1,3,1),(3,1,1)]),
      ('א(\u0301א)\u0301B',0,[(1,4,1),(4,1,1)]),
      ('A(\u2067א\u2069)B',0,[(1,5,13),(5,1,13)]),
      ('\u202e(A)\u202c',0,[]),
      ('A(1)B',0,[(1,3,0),(3,1,0)]),
      ('א(1)A',0,[(1,3,1),(3,1,1)]),
      ('',1,[])]
    for s,b,expected in hand:
        w=check(list(map(ord,s)),b);got=[(i,int.from_bytes(w[i*24+20:i*24+22],'little'),w[i*24+22]) for i in range(len(s)) if w[i*24+23]&3];assert got==expected,(s,b,got,expected)
    w=check(list(map(ord,'א(\u0301א)\u0301B')),0);assert w[2*24+22]==w[5*24+22]==1 and w[2*24+23]&16 and w[5*24+23]&16
    for k in (62,63,64,65,125):
        w=check(list(map(ord,'(A)'+'('*k+'A'+')'*k)),0)
        assert bool(w[23]&8)==(k>63)
        assert bool(w[23]&1)==(k<=63)
    # All official bracket kinds, cross-canonical cases, both paragraph directions.
    pairs=0
    for a,(b,t0) in BR.items():
        if t0!='o':continue
        for base in (0,1):
            for context in ('A','א','1','١',' '):
                check([ord(context),a,ord(context),b],base);pairs+=1
    rng=random.Random(30196);random_cases=0
    pool=list(BR)+[ord(c) for c in 'Aאا12١+ $\u0301\u2066\u2067\u2068\u2069\u202a\u202b\u202c\u202d\u202e']
    for i in range(1800):
        s=rng.choices(pool,k=rng.randrange(0,300))
        for base in (0,1):check(s,base);random_cases+=1
    official=class_cases=0;cli=[]
    for row in rows('BidiCharacterTest.txt.gz'):
        cp,d,p,levels=row.split(';');cps=[int(k,16) for k in cp.split()];b=''.join(map(chr,cps)).encode();d,p=int(d),int(p)
        got=text_check(b,d,cps,p);ls=levels.split()
        assert [v==255 for v in got[22::24]]==[v=='x' for v in ls]
        fin=final_levels(got,p)
        if fin!=ls:raise AssertionError(('final',row,fin,list(got[22::24])))
        official+=1
        if official%997==0:cli.append((b,d,got))
    for row in rows('BidiTest.txt.gz'):
        if row.startswith('@Levels:'):ls=row.split(':')[1].split();continue
        s,flags=row.split(';');seq=[CLASSES.index(c) for c in s.split()];cps=[reps[c] for c in seq]
        for bit,base in ((1,first_strong(seq,False)),(2,0),(4,1)):
            if int(flags,16)&bit:
                got=check(cps,base)
                assert final_levels(got,base)==ls,(row,base,ls,final_levels(got,base))
                class_cases+=1
    out=C.create_string_buffer(b'Z'*24576,24576);bad=[b'\xff',b'A\xff',b'\xed\xa0\x80',b'\xc0\x80',b'a\nb',b'a'*1025]
    for b in bad:
        for mode in (0,1,2):assert t(b,len(b),asset,mode,out,1024)<0 and out.raw==b'Z'*24576
    for cp in (0xd800,0xdfff,0x110000,0xffffffff):
        assert x(struct.pack('<I',cp),1,asset,0,out,1024)==-22 and out.raw==b'Z'*24576
    raw=struct.pack('<4I',65,40,1488,41)
    for args,err in [((None,1,asset,0,out,1),-22),((raw,4,asset,2,out,1024),-22),((raw,4,asset,0,out,1),-28),((raw,4,None,0,out,1024),-22),((raw,1025,asset,0,out,1024),-22)]:
        assert x(*args)==err and out.raw==b'Z'*24576
    assert x(raw,4,asset,0,None,0)==4;assert t(b'',0,asset,2,None,0)==0
    cps=[40]*511+[65]+[41]*512;raw=struct.pack('<1024I',*cps);w=oracle(cps,0);buf=C.create_string_buffer(raw+bytes(20480),24576);assert x(buf,1024,asset,0,buf,1024)==1024 and buf.raw==w
    result=dict(hand_vectors=len(hand),overflow_boundary_cases=5,bracket_pair_contexts=pairs,randomized_bracket_cases=random_cases,official_character_inputs=official,official_class_mode_inputs=class_cases,external_final_level_character_cases=official,external_final_level_class_cases=class_cases,invalid_utf8_cases=len(bad)*3,invalid_scalar_cases=4,invalid_abi_cases=5,query_cases=2,capacity_alias_cases=1)
    exe=H/'fixtures/bidi-brackets'
    if exe.exists():
        for b,m,w in cli:
            p=subprocess.run([exe],input=bytes([m])+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(0,w,b''),(b,p)
        for b in bad:
            p=subprocess.run([exe],input=b'\x02'+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(2,b'',b'')
        result['actual_cli_cases']=len(cli)+len(bad)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
