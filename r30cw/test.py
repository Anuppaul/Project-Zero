"""Independent multiline oracle and native official L1/L2 conformance."""
import ctypes as C,mmap,struct,sys,json,random,gzip,itertools,subprocess,runpy
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
prev=runpy.run_path(str(R/'r30cv/test.py'))
oracle=prev['oracle'];first_strong=prev['first_strong'];PROPS=prev['PROPS'];BR=prev['BR'];CLASSES=prev['CLASSES'];rows=prev['rows']
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(i,*args):
    b=(H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0;maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def packed(levels,order,ends):
    n=len(levels);inverse={i:v for v,i in enumerate(order)}
    line=[j for j,(a,b) in enumerate(zip([0]+ends,ends)) for _ in range(a,b)]
    return b''.join(struct.pack('<HHHBB',order[i] if i<len(order) else 65535,inverse.get(i,65535),line[i],levels[i],0) for i in range(n))
def reference(cps,base,ends):
    raw=oracle(cps,base);types=list(raw[::32]);levels=list(raw[25::32]);order=[]
    for a,b in zip([0]+ends,ends):
        active=[i for i in range(a,b) if levels[i]!=255]
        # Forward reset runs ending in B/S, or at line end.
        space=[]
        for i in active:
            if types[i] in (12,19,20,21,22):space.append(i);continue
            if types[i] in (10,11):
                for j in space+[i]:levels[j]=base
            space=[]
        for i in space:levels[i]=base
        odd=[levels[i] for i in active if levels[i]%2]
        if odd:
            for k in range(max(levels[i] for i in active),min(odd)-1,-1):
                active=[i for flip,g in itertools.groupby(active,key=lambda i:levels[i]>=k) for i in (list(g)[::-1] if flip else list(g))]
        order+=active
    return packed(levels,order,ends)
def reorder_rows(name):
    return gzip.decompress((H/'source'/f'{name}-reorder.txt.gz').read_bytes()).decode().splitlines()
def main():
    x=native(199,P,Q,P,P,P,Q);t=native(200,P,Q,P,Q,P,Q);asset=(R/'r30cq/fixtures/186.bin').read_bytes()
    reps=[None]*23
    for c,p in enumerate(PROPS):
        k=p&31
        if reps[k] is None and c not in BR and not 0xd800<=c<=0xdfff:reps[k]=c
        if all(v is not None for v in reps):break
    def descriptor(base,ends):
        e=(C.c_uint32*len(ends))(*ends);d=(Q*3)(base,C.addressof(e) if ends else 0,len(ends));return e,d
    def check(cps,base,ends,want=None):
        n=len(cps);inp=struct.pack('<'+'I'*n,*cps);e,d=descriptor(base,ends)
        w=reference(cps,base,ends) if want is None else want
        o=C.create_string_buffer(b'Z'*(n*8+2),n*8+2)
        got=x(inp,n,asset,d,C.byref(o,1) if n else None,n)
        assert got==n and o.raw==b'Z'+w+b'Z',(cps,base,ends,got,list(struct.iter_unpack('<HHHBB',o.raw[1:-1])),list(struct.iter_unpack('<HHHBB',w)))
        return w
    def textcheck(b,mode,w,n):
        o=C.create_string_buffer(b'Z'*(n*8+2),n*8+2)
        got=t(b,len(b),asset,mode,C.byref(o,1) if n else None,n)
        assert got==n and o.raw==b'Z'+w+b'Z',(b,mode,got,o.raw,w)
    hand=[
        ('',0,[],[],[]),
        ('ABC',0,[3],[0,0,0],[0,1,2]),
        ('אבג',1,[3],[1,1,1],[2,1,0]),
        ('Aאבג',0,[2,4],[0,1,1,1],[0,1,3,2]),
        ('א A',1,[3],[1,1,2],[2,1,0]),
        ('\u202bא A\u202c',0,[3,5],[255,1,0,2,255],[1,2,3]),
        ('\u202bא \tA\u202c',0,[6],[255,1,0,0,2,255],[1,2,3,4]),
        ('\u202c\u202c',0,[1,2],[255,255],[]),
        ('א1ב2',1,[4],[1,2,1,2],[3,2,1,0]),
    ]
    for s,base,ends,ls,order in hand:
        cps=list(map(ord,s));w=packed(ls,order,ends);assert reference(cps,base,ends)==w,(s,reference(cps,base,ends),w);check(cps,base,ends,w)
    short=0
    for k in range(4):
        for seq in itertools.product(range(23),repeat=k):
            if 10 in seq[:-1]:continue
            cps=[reps[v] for v in seq]
            for mask in range(1<<max(0,k-1)):
                ends=[i for i in range(1,k) if mask&(1<<(i-1))]+([k] if k else [])
                for b in (0,1):check(cps,b,ends);short+=1
    rng=random.Random(30199);deep=0
    pool=list(BR)+[ord(c) for c in 'Aאا12١+ $\u0301\u2066\u2067\u2068\u2069\u202a\u202b\u202c\u202d\u202e\t']
    for i in range(1000):
        cps=rng.choices(pool,k=rng.randrange(1,400));n=len(cps);ends=sorted(rng.sample(range(1,n),min(n-1,rng.randrange(0,20))))+[n]
        for b in (0,1):check(cps,b,ends);deep+=1
    for k in (62,63,64,125,126,127,250,511):
        for initiator in (0x202b,0x202a,0x2067,0x2066):
            cps=[initiator]*k+[0x61]+[0x202c if initiator in (0x202b,0x202a) else 0x2069]*k;n=len(cps)
            for b in (0,1):check(cps,b,[k,k+1,n]);deep+=1
    official=class_cases=0;cli=[]
    chars=rows('BidiCharacterTest.txt.gz');orders=reorder_rows('BidiCharacterTest');assert len(chars)==len(orders)==91707
    for row,order in zip(chars,orders):
        cp,d,p,levels=row.split(';');cps=[int(k,16) for k in cp.split()];b=''.join(map(chr,cps)).encode();d,p=int(d),int(p);n=len(cps)
        ls=[255 if k=='x' else int(k) for k in levels.split()];w=packed(ls,list(map(int,order.split())),[n])
        check(cps,p,[n],w);textcheck(b,d,w,n);official+=1
        if official%997==0:cli.append((b,d,w))
    orders=iter(reorder_rows('BidiTest'))
    for row in rows('BidiTest.txt.gz'):
        if row.startswith('@Levels:'):ls=[255 if k=='x' else int(k) for k in row.split(':')[1].split()];continue
        s,flags=row.split(';');seq=[CLASSES.index(c) for c in s.split()];cps=[reps[c] for c in seq];n=len(cps)
        w=packed(ls,list(map(int,next(orders).split())),[n])
        for bit,base in ((1,first_strong(seq,False)),(2,0),(4,1)):
            if int(flags,16)&bit:check(cps,base,[n],w);class_cases+=1
    assert next(orders,None) is None and class_cases==770241
    o=C.create_string_buffer(b'Z'*8192,8192);raw=struct.pack('<4I',65,40,1488,41);e,d=descriptor(0,[2,4])
    bad=[b'\xff',b'A\xff',b'\xed\xa0\x80',b'\xc0\x80',b'a\nb',b'a'*1025]
    for b in bad:
        for mode in (0,1,2):assert t(b,len(b),asset,mode,o,1024)<0 and o.raw==b'Z'*8192
    invalid=0
    for base,ends in [(2,[4]),(0,[]),(0,[0,4]),(0,[2,2,4]),(0,[4,2]),(0,[5]),(0,[3]),(0,[1,2,3,4,5])]:
        ee,dd=descriptor(base,ends);assert x(raw,4,asset,dd,o,1024)==-22 and o.raw==b'Z'*8192;invalid+=1
    for dd in (None,(Q*3)(0,0,1),(Q*3)(0,2**64-3,1),P(2**64-7)):
        assert x(raw,4,asset,dd,o,1024)==-22 and o.raw==b'Z'*8192;invalid+=1
    for args,err in [((None,4,asset,d,o,1024),-22),((raw,4,None,d,o,1024),-22),((raw,4,asset,d,o,3),-28),((raw,1025,asset,d,o,1024),-22),((raw,4,asset,d,P(2**64-4),1024),-22),((raw,4,asset,d,None,4),-22),((raw,4,asset,d,o,0),-22)]:
        assert x(*args)==err and o.raw==b'Z'*8192;invalid+=1
    for cp in (0xd800,0xdfff,0x110000,0xffffffff):
        ee,dd=descriptor(0,[1]);assert x(struct.pack('<I',cp),1,asset,dd,o,1024)==-22 and o.raw==b'Z'*8192;invalid+=1
    assert x(raw,4,asset,d,None,0)==4 and t(b'',0,asset,2,None,0)==0
    cps=[0x202b]+[0x61]*1023;raw=struct.pack('<1024I',*cps);ends=list(range(1,1025));e,d=descriptor(0,ends);w=reference(cps,0,ends)
    buf=C.create_string_buffer(raw+bytes(4096),8192);assert x(buf,1024,asset,d,buf,1024)==1024 and buf.raw==w
    # Endpoint/descriptor overlap with output; no output until all consumed.
    raw=struct.pack('<4I',65,40,1488,41);w=reference(list(struct.unpack('<4I',raw)),0,[2,4])
    buf=C.create_string_buffer(32);ee=(C.c_uint32*2).from_buffer(buf,24);ee[:]=[2,4];dd=(Q*3).from_buffer(buf);dd[:]=[0,C.addressof(ee),2]
    assert x(raw,4,asset,dd,buf,4)==4 and buf.raw==w
    exe=H/'fixtures/bidi-reorder'
    for b,m,w in cli:
        p=subprocess.run([exe],input=bytes([m])+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(0,w,b'')
    for b in bad:
        p=subprocess.run([exe],input=b'\x02'+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(2,b'',b'')
    result=dict(hand_vectors=len(hand),exhaustive_multiline_cases=short,deep_seeded_cases=deep,official_character_cases_scalar_and_utf8=official,official_class_cases=class_cases,invalid_utf8_cases=len(bad)*3,invalid_scalar_descriptor_abi_cases=invalid,query_cases=2,maximum_and_alias_cases=2,actual_cli_cases=len(cli)+len(bad))
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
