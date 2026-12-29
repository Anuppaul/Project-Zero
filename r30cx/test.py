"""Independent UCD oracle and base-first display-map qualification."""
import ctypes as C,mmap,struct,sys,json,random,gzip,itertools,subprocess,runpy
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
prev=runpy.run_path(str(R/'r30cw/test.py'));reference=prev['reference'];first_strong=prev['first_strong'];PROPS=prev['PROPS'];BR=prev['BR'];CLASSES=prev['CLASSES'];rows=prev['rows'];reorder_rows=prev['reorder_rows'];packed=prev['packed']
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(i,*args):
    b=(H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0;maps.append(m);return C.CFUNCTYPE(S,*args)(p)
# Independent UnicodeData.txt category parser (not the build table source).
def unicode_data():
    p=bytearray(0x110000);mir=set();start=None
    for row in gzip.decompress((H/'source/UnicodeData.txt.gz').read_bytes()).decode().splitlines():
        f=row.split(';');cp=int(f[0],16);cat=f[2]
        if f[1].endswith(', First>'):start=cp;continue
        lo=start if f[1].endswith(', Last>') else cp;start=None
        v=1 if cat.startswith('M') else 2 if cat[0] in 'LNPS' else 0
        p[lo:cp+1]=bytes([v])*(cp-lo+1)
        if f[9]=='Y':mir.update(range(lo,cp+1))
    return p,mir
CAT,MIR=unicode_data()
MAPPING={}
for row in gzip.decompress((R/'r30cq/source/BidiMirroring.txt.gz').read_bytes()).decode().splitlines():
    if row.startswith('#'):continue
    a,b=map(str.strip,row.split(';'));MAPPING[int(a,16)]=int(b,16)
def decision(cp,lev):
    if lev==255:return cp,0
    flags=CAT[cp]
    if lev%2 and cp in MIR:
        if cp in MAPPING:return MAPPING[cp],flags|4
        return cp,flags|8
    return cp,flags
def expected(cps,ls,order,ends):
    # Independent reference: partition logical retained per-line into base+marks.
    # Reverse only a complete group whose odd-level visual order is consecutive
    # and reversed. No mutation of source logical order or glyph identity.
    output=order[:];old={v:i for i,v in enumerate(order)}
    for a,b in zip([0]+ends,ends):
        active=[i for i in range(a,b) if ls[i]!=255]
        k=0
        while k<len(active):
            j=active[k]
            if CAT[cps[j]]!=2 or ls[j]%2==0:k+=1;continue
            stop=k+1
            while stop<len(active):
                i=active[stop];p=active[stop-1]
                if CAT[cps[i]]!=1 or ls[i]!=ls[j] or old[i]!=old[p]-1:break
                stop+=1
            if stop>k+1:
                g=active[k:stop];output[old[g[-1]]:old[g[0]]+1]=g
            k=stop
    xy=packed(ls,output,ends)
    return b''.join(xy[8*i:8*i+7]+bytes([decision(cp,ls[i])[1]])+struct.pack('<II',cp,decision(cp,ls[i])[0]) for i,cp in enumerate(cps))
def main():
    d=native(201,P,Q,Q);x=native(202,P,Q,P,P,P,Q);t=native(203,P,Q,P,Q,P,Q);asset=(R/'r30cq/fixtures/186.bin').read_bytes()
    total=0
    for cp in range(0x110000):
        if 0xd800<=cp<=0xdfff:continue
        for lev in (0,1):
            c,f=decision(cp,lev);got=d(asset,cp,lev);assert got==c+(f<<32),(cp,lev,got,c,f);total+=1
    assert total==2224128
    parity=0
    for cp in sorted(MIR):
        for lev in range(127):
            c,f=decision(cp,lev);assert d(asset,cp,lev)==c+(f<<32);parity+=1
    reps=[None]*23
    for c,p in enumerate(PROPS):
        k=p&31
        if reps[k] is None and c not in BR and not 0xd800<=c<=0xdfff:reps[k]=c
        if all(v is not None for v in reps):break
    def descriptor(base,ends):
        e=(C.c_uint32*len(ends))(*ends);q=(Q*3)(base,C.addressof(e) if ends else 0,len(ends));return e,q
    def want(cps,base,ends):
        raw=reference(cps,base,ends);rr=list(struct.iter_unpack('<HHHBB',raw))
        return expected(cps,[r[3] for r in rr],[r[0] for r in rr if r[0]!=65535],ends)
    def check(cps,base,ends,w=None):
        n=len(cps);inp=struct.pack('<'+'I'*n,*cps);e,q=descriptor(base,ends)
        w=want(cps,base,ends) if w is None else w
        o=C.create_string_buffer(b'Z'*(n*16+2),n*16+2)
        got=x(inp,n,asset,q,C.byref(o,1) if n else None,n)
        assert got==n and o.raw==b'Z'+w+b'Z',(cps,base,ends,got,list(struct.iter_unpack('<HHHBBII',o.raw[1:-1])),list(struct.iter_unpack('<HHHBBII',w)))
        return w
    def textcheck(b,mode,w,n):
        o=C.create_string_buffer(b'Z'*(n*16+2),n*16+2)
        got=t(b,len(b),asset,mode,C.byref(o,1) if n else None,n)
        assert got==n and o.raw==b'Z'+w+b'Z',(b,mode,got,o.raw,w)
    # Hand-derived final visual indices; includes line break, X9, leading marks, parity.
    hand=[('',0,[],[]),('אְֱב',1,[4],[3,0,1,2]),('אְֱב',1,[2,4],[0,1,3,2]),('Á',0,[2],[0,1]),('א\u202cְ',1,[3],[0,2]),('ְֱא',1,[3],[2,1,0]),('א(ב)∱',1,[5],[4,3,2,1,0]),('א אְ',1,[4],[2,3,1,0]),('אְ\u2069ֱ',1,[4],[3,2,0,1]),('אְ ',1,[3],[2,0,1]),('אְ\u2069',1,[3],[2,0,1]),('אְ\t',1,[3],[2,0,1]),('אְ\u200f',1,[3],[2,0,1]),('אְA',1,[3],[2,0,1])]
    for s,b,ends,order in hand:
        cps=list(map(ord,s));w=check(cps,b,ends);assert [r[0] for r in struct.iter_unpack('<HHHBBII',w) if r[0]!=65535]==order,(s,order,list(struct.iter_unpack('<HHHBBII',w)))
    # Full official L1/L2 inputs; expected L3/L4 derived from official fields,
    # independent UCD categories/mapping and renderer policy, not official L3/L4 vectors.
    official=class_cases=0;cli=[]
    chars=rows('BidiCharacterTest.txt.gz');orders=reorder_rows('BidiCharacterTest');assert len(chars)==len(orders)==91707
    for row,order in zip(chars,orders):
        cp,m,b,lev=row.split(';');cps=[int(k,16) for k in cp.split()];n=len(cps);ls=[255 if k=='x' else int(k) for k in lev.split()]
        w=expected(cps,ls,list(map(int,order.split())),[n]);check(cps,int(b),[n],w)
        raw=''.join(map(chr,cps)).encode();textcheck(raw,int(m),w,n);official+=1
        if official%997==0:cli.append((raw,int(m),w))
    orders=iter(reorder_rows('BidiTest'))
    for row in rows('BidiTest.txt.gz'):
        if row.startswith('@Levels:'):ls=[255 if k=='x' else int(k) for k in row.split(':')[1].split()];continue
        s,flags=row.split(';');seq=[CLASSES.index(c) for c in s.split()];cps=[reps[c] for c in seq];n=len(cps)
        w=expected(cps,ls,list(map(int,next(orders).split())),[n])
        for bit,base in ((1,first_strong(seq,False)),(2,0),(4,1)):
            if int(flags,16)&bit:check(cps,base,[n],w);class_cases+=1
    assert next(orders,None) is None and class_cases==770241
    rng=random.Random(30201);deep=0
    marks=[i for i,c in enumerate(CAT) if c==1]
    pool=list(BR)+list(MIR)+marks+[ord(c) for c in 'Aאا12١+ $\u0301\u2066\u2067\u2068\u2069\u202a\u202b\u202c\u202d\u202e\t']
    pool=[c for c in pool if PROPS[c]&31!=10]
    for i in range(1200):
        cps=rng.choices(pool,k=rng.randrange(1,160));n=len(cps);ends=sorted(rng.sample(range(1,n),min(n-1,rng.randrange(0,12))))+[n]
        for b in (0,1):check(cps,b,ends);deep+=1
    # All M categories in both directions, with RLO to force odd embedding.
    mark_context=0
    for cp in marks:
        for b,seq in [(0,[65,cp,66]),(1,[0x202e,0x5d0,cp,0x5d1,0x202c])]:
            check(seq,b,[len(seq)]);mark_context+=1
    o=C.create_string_buffer(b'Z'*16384,16384);raw=struct.pack('<4I',65,40,1488,41);e,q=descriptor(0,[2,4]);invalid=0
    for cp,lev in [(0xd800,0),(0x110000,1),(0xffffffff,0),(65,127),(65,255),(65,2**64-1)]:
        assert d(asset,cp,lev)==-22;invalid+=1
    assert d(None,65,1)==-22;invalid+=1
    for b,ends in [(2,[4]),(0,[]),(0,[0,4]),(0,[2,2,4]),(0,[4,2]),(0,[5]),(0,[3])]:
        ee,qq=descriptor(b,ends);assert x(raw,4,asset,qq,o,1024)==-22 and o.raw==b'Z'*16384;invalid+=1
    for args,err in [((None,4,asset,q,o,1024),-22),((raw,4,None,q,o,1024),-22),((raw,4,asset,q,o,3),-28),((raw,1025,asset,q,o,1024),-22),((raw,4,asset,q,P(2**64-4),1024),-22),((raw,4,asset,q,None,4),-22),((raw,4,asset,q,o,0),-22)]:
        assert x(*args)==err and o.raw==b'Z'*16384;invalid+=1
    bad=[b'\xff',b'A\xff',b'\xed\xa0\x80',b'\xc0\x80',b'a\nb',b'a'*1025]
    for b in bad:
        for m in (0,1,2):assert t(b,len(b),asset,m,o,1024)<0 and o.raw==b'Z'*16384;invalid+=1
    assert x(raw,4,asset,q,None,0)==4 and t(b'',0,asset,2,None,0)==0
    cps=[0x5d0]+[0x5b0]*1023;raw=struct.pack('<1024I',*cps);e,q=descriptor(1,[1024]);w=want(cps,1,[1024]);buf=C.create_string_buffer(raw+bytes(12288),16384);assert x(buf,1024,asset,q,buf,1024)==1024 and buf.raw==w
    raw=struct.pack('<4I',65,40,1488,41);w=want(list(struct.unpack('<4I',raw)),0,[2,4]);buf=C.create_string_buffer(64);ee=(C.c_uint32*2).from_buffer(buf,24);ee[:]=[2,4];qq=(Q*3).from_buffer(buf);qq[:]=[0,C.addressof(ee),2]
    assert x(raw,4,asset,qq,buf,4)==4 and buf.raw==w
    exe=H/'fixtures/bidi-display'
    for b,m,w in cli:
        p=subprocess.run([exe],input=bytes([m])+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(0,w,b'')
    for b in bad:
        p=subprocess.run([exe],input=b'\x02'+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(2,b'',b'')
    result=dict(unicode_scalar_even_odd_decisions=total,mirrored_scalars=len(MIR),mapped_scalars=len(MAPPING),unmapped_mirror_scalars=len(MIR-set(MAPPING)),mirror_all_level_cases=parity,hand_vectors=len(hand),official_l2_character_inputs_with_display_oracle=official,official_l2_class_inputs_with_display_oracle=class_cases,multiline_random_cases=deep,mark_context_cases=mark_context,invalid_cases=invalid,query_cases=2,maximum_alias_cases=2,actual_cli_cases=len(cli)+len(bad))
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
