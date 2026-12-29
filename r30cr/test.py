"""Independent explicit-stack oracle, official X9 masks and paragraph cross-checks."""
import ctypes as C,mmap,struct,sys,json,random,gzip,subprocess,itertools
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r30cq'))
from data import CLASSES,properties
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(i,*args):
    b=(H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0;maps.append(m)
    return C.CFUNCTYPE(S,*args)(p)
REM={9,14,15,16,17,18}
ISO={19,20,21}
def first_strong(seq, stop_at_pdi=True):
    depth=0
    for c in seq:
        if c in ISO:depth+=1
        elif c==22:
            if depth==0:
                if stop_at_pdi:break
                continue
            depth-=1
        elif depth==0 and c in (0,1,2):return int(c!=0)
    return 0
def oracle(seq,base):
    # Entries as named semantic tuples, not native packed words.
    stack=[(base,None,False)];bad_iso=bad_emb=valid_iso=0;records=[]
    for i,c in enumerate(seq):
        level,override,isolate=stack[-1];typ=c;flags=0
        if c in (14,15,16,17) or c in ISO:
            is_iso=c in ISO
            right=c in (16,17,20) or (c==21 and first_strong(seq[i+1:])==1)
            if c==21 and right:flags=2
            if is_iso and override is not None:typ=override
            new=next(x for x in (level+1,level+2) if x%2==right)
            if new<=125 and not bad_iso and not bad_emb:
                stack.append((new,{15:0,17:1}.get(c),is_iso));valid_iso+=is_iso
            elif is_iso:bad_iso+=1
            elif not bad_iso:bad_emb+=1
        elif c==18:
            if not bad_iso:
                if bad_emb:bad_emb-=1
                elif len(stack)>1 and not isolate:stack.pop()
        elif c==22:
            if bad_iso:bad_iso-=1
            elif valid_iso:
                bad_emb=0
                while not stack[-1][2]:stack.pop()
                stack.pop();valid_iso-=1
            level,override,_=stack[-1];typ=c if override is None else override
        elif c==10:level=base
        elif override is not None and c!=9:typ=override
        if c in REM:level=255;flags=1
        records.extend((c,typ,level,flags))
    return bytes(records)
def rows(name):
    return gzip.decompress((H/'source'/name).read_bytes()).decode().splitlines()
def main():
    x=native(189,P,Q,Q,P,Q,Q);t=native(190,P,Q,P,Q,P,Q)
    asset=(R/'r30cq/fixtures/186.bin').read_bytes();props=properties()
    def check(seq,base,expected=None):
        b=bytes(seq);w=oracle(b,base) if expected is None else expected
        out=C.create_string_buffer(b'Z'*(len(b)*4+2),len(b)*4+2)
        got=x(b,len(b),base,C.byref(out,1) if b else None,len(b),0)
        assert got==len(b) and out.raw==b'Z'+w+b'Z',(list(b),base,got,list(out.raw[1:-1]),list(w))
        return w
    def check_text(b,mode,seq,base):
        w=oracle(seq,base);out=C.create_string_buffer(b'Z'*(len(w)+2),len(w)+2)
        got=t(b,len(b),asset,mode,C.byref(out,1) if w else None,len(seq))
        assert got==len(seq) and out.raw==b'Z'+w+b'Z',(b,mode,got,list(out.raw),list(w))
        return w
    # Hand-calculated cases exercise override on isolate/PDI, controls, FSI and B.
    hand=[
        ([16,0,18,1],0,[(16,16,255,1),(0,0,1,0),(18,18,255,1),(1,1,0,0)]),
        ([17,19,0,22,0,18,0],0,[(17,17,255,1),(19,1,1,0),(0,0,2,0),(22,1,1,0),(0,1,1,0),(18,18,255,1),(0,0,0,0)]),
        ([21,19,0,22,2,22],0,[(21,21,0,2),(19,19,1,0),(0,0,2,0),(22,22,1,0),(2,2,1,0),(22,22,0,0)]),
        ([15,1,10],1,[(15,15,255,1),(1,0,2,0),(10,10,1,0)]),
        ([22,18,9,0],1,[(22,22,1,0),(18,18,255,1),(9,9,255,1),(0,0,1,0)])]
    for seq,base,records in hand:
        w=bytes(v for r in records for v in r);assert oracle(seq,base)==w;check(seq,base,w)
    # 63 RLEs reach 125; the next overflows; PDF consumes overflow first.
    s=[16]*64+[0,18,0,18,0]
    w=check(s,0)
    assert [w[i*4+2] for i in (64,66,68)]==[125,125,123]
    # 63 RLIs reach 125; a further RLI overflows; PDI consumes overflow.
    s=[20]*64+[0,22,0,22,0]
    w=check(s,0)
    assert [w[i*4+2] for i in (64,65,66,67,68)]==[125,125,125,123,123]
    # Full capacity output, unaligned and alias-safe after staged computation.
    inp=C.create_string_buffer(bytes([0])*1024+bytes(3072),4096)
    assert x(inp,1024,0,inp,1024,0)==1024 and inp.raw==bytes(4096)
    n=0
    for k in range(4):
        for s in itertools.product(range(23),repeat=k):
            if 10 in s[:-1]:continue
            for base in (0,1):check(s,base);n+=1
    rng=random.Random(30190);deep=0
    for i in range(3000):
        s=rng.choices([0,1,2,9,*range(14,23)],k=rng.randrange(1,1025))
        for base in (0,1):check(s,base);deep+=1
    for init in (14,15,16,17,19,20,21):
        for k in (62,63,64,124,125,126,127,250):
            s=[init]*k+[0,1,9]+[18,22]*k+[2]
            for base in (0,1):check(s,base);deep+=1
    official=0;class_cases=0;cli=[]
    for row in rows('BidiCharacterTest.txt.gz'):
        cps,d,p,levels=row.split(';');seq=[props[int(k,16)]&31 for k in cps.split()];b=''.join(chr(int(k,16)) for k in cps.split()).encode();d,p=int(d),int(p)
        got=check_text(b,d,seq,p);assert [got[i+2]==255 for i in range(0,len(got),4)]==[v=='x' for v in levels.split()]
        official+=1
        if official%997==0:cli.append((b,d,got))
    for row in rows('BidiTest.txt.gz'):
        if row.startswith('@Levels:'):mask=[v=='x' for v in row.split(':')[1].split()];continue
        s,flags=row.split(';');seq=[CLASSES.index(c) for c in s.split()]
        for bit,base in ((1,first_strong(seq,False)),(2,0),(4,1)):
            if int(flags,16)&bit:
                got=check(seq,base);assert [got[i+2]==255 for i in range(0,len(got),4)]==mask
                class_cases+=1
    invalid=[b'\xff',b'a\xff',b'\xed\xa0\x80',b'\xc0\x80',b'a\nb',b'a'*1025]
    out=C.create_string_buffer(b'Z'*4096,4096)
    for b in invalid:
        for m in (0,1,2):assert t(b,len(b),asset,m,out,1024)<0 and out.raw==b'Z'*4096
    for b,l,base,cap,res,err in [(b'\x17',1,0,1,0,-22),(b'\x00\x0a\x00',3,0,3,0,-22),(b'\x00',1,2,1,0,-22),(b'\x00',1,0,1,1,-22),(b'\x00'*1025,1025,0,1024,0,-22),(b'\x00\x00',2,0,1,0,-28),(None,1,0,1,0,-22)]:
        assert x(b,l,base,out,cap,res)==err and out.raw==b'Z'*4096
    assert x(b'\0',1,0,None,0,0)==1
    assert x(b'\x17',1,0,None,0,0)==-22
    result=dict(hand_vectors=len(hand)+2,full_capacity_alias_cases=1,exhaustive_short_class_cases=n,deep_and_seeded_cases=deep,official_character_x9_and_paragraph_cases=official,official_class_x9_cases=class_cases,invalid_utf8_cases=len(invalid)*3,invalid_abi_cases=7,query_cases=2)
    exe=H/'fixtures/bidi-explicit'
    if exe.exists():
        for b,m,w in cli:
            p=subprocess.run([exe],input=bytes([m])+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(0,w,b''),(b,p)
        for b in invalid:
            p=subprocess.run([exe],input=b'\x02'+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(2,b'',b'')
        result['actual_cli_cases']=len(cli)+len(invalid)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
