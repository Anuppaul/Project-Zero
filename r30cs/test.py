"""Independent run-group oracle and official corpus inputs (X10 intermediate)."""
import ctypes as C,mmap,struct,sys,json,random,gzip,itertools,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r30cr'))
import runpy
prev=runpy.run_path(str(R/"r30cr/test.py"));explicit=prev["oracle"];first_strong=prev["first_strong"]
from data import CLASSES,properties
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(i,*args):
    b=(H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0;maps.append(m)
    return C.CFUNCTYPE(S,*args)(p)
def oracle(records,base):
    rr=list(struct.iter_unpack('<4B',records));active=[i for i,x in enumerate(rr) if x[2]!=255]
    # Construct maximal same-level runs as lists, not the native graph.
    runs=[]
    for _,g in itertools.groupby(active,key=lambda i:rr[i][2]):runs.append(list(g))
    match={};stack=[]
    for i in active:
        c=rr[i][0]
        if c in (19,20,21):stack.append(i)
        elif c==22 and stack:match[stack.pop()]=i
    heads={r[0]:k for k,r in enumerate(runs)}
    links={k:heads[match[r[-1]]] for k,r in enumerate(runs) if r[-1] in match}
    incoming=set(links.values());out=[(65535,65535,255,255,255,1)]*len(rr)
    pos={i:k for k,i in enumerate(active)};visited=set()
    for k,r in enumerate(runs):
        if k in incoming:continue
        seq=[]
        while True:
            assert k not in visited;visited.add(k);seq+=runs[k]
            if k not in links:break
            k=links[k]
        start,end=seq[0],seq[-1];lev=rr[start][2];assert all(rr[i][2]==lev for i in seq)
        before=rr[active[pos[start]-1]][2] if pos[start] else base
        after=rr[active[pos[end]+1]][2] if pos[end]+1<len(active) and rr[end][0] not in (19,20,21) else base
        sos=max(lev,before)%2;eos=max(lev,after)%2
        for j,i in enumerate(seq):
            out[i]=(start,seq[j+1] if j+1<len(seq) else 65535,sos,eos,lev,(2 if j==0 else 0)|(4 if j==len(seq)-1 else 0))
    assert len(visited)==len(runs)
    return b''.join(struct.pack('<HH4B',*r) for r in out)
def rows(name):
    return gzip.decompress((R/'r30cr/source'/name).read_bytes()).decode().splitlines()
def main():
    x=native(191,P,Q,Q,P,Q,Q);t=native(192,P,Q,P,Q,P,Q)
    asset=(R/'r30cq/fixtures/186.bin').read_bytes();props=properties()
    def check(seq,base,w=None):
        r=explicit(seq,base);expected=oracle(r,base)
        if w is not None:assert expected==w,(seq,expected,w)
        n=len(seq);out=C.create_string_buffer(b'Z'*(n*8+2),n*8+2)
        got=x(r,n,base,C.byref(out,1) if n else None,n,0)
        assert got==n and out.raw==b'Z'+expected+b'Z',(seq,base,got,list(struct.iter_unpack('<HH4B',out.raw[1:-1])),list(struct.iter_unpack('<HH4B',expected)))
        return expected
    def text_check(b,mode,seq,base):
        w=oracle(explicit(seq,base),base);n=len(seq);out=C.create_string_buffer(b'Z'*(len(w)+2),len(w)+2)
        got=t(b,len(b),asset,mode,C.byref(out,1) if n else None,n)
        assert got==n and out.raw==b'Z'+w+b'Z',(b,mode,got,list(out.raw),list(w))
        return w
    # Hand-derived graph and boundary cases, including unmatched initiator eos.
    F=65535;removed=(F,F,255,255,255,1)
    hand=[
      ([0,20,1,22,0],0,[(0,1,0,0,0,2),(0,3,0,0,0,0),(2,F,1,1,1,6),(0,4,0,0,0,0),(0,F,0,0,0,4)]),
      ([0,20,1],0,[(0,1,0,0,0,2),(0,F,0,0,0,4),(2,F,1,1,1,6)]),
      ([0,16,1,18,0],0,[(0,F,0,1,0,6),removed,(2,F,1,1,1,6),removed,(4,F,1,0,0,6)]),
      ([17,19,0,22,18,0],0,[removed,(1,3,1,1,1,2),(2,F,0,0,2,6),(1,F,1,1,1,4),removed,(5,F,1,0,0,6)]),
      ([20,22,0],0,[(0,1,0,0,0,2),(0,2,0,0,0,0),(0,F,0,0,0,4)]),
      ([9,14,18],1,[removed]*3),
      ([],0,[])]
    for s,b,r in hand:check(s,b,b''.join(struct.pack('<HH4B',*v) for v in r))
    n=0
    for k in range(4):
        for s in itertools.product(range(23),repeat=k):
            if 10 in s[:-1]:continue
            for base in (0,1):check(s,base);n+=1
    rng=random.Random(30192);deep=0
    for i in range(1500):
        s=rng.choices([0,1,2,9,*range(14,23)],k=rng.randrange(1,1025))
        for base in (0,1):check(s,base);deep+=1
    for init in (14,15,16,17,19,20,21):
        for k in (62,63,64,124,125,126,127,250):
            s=[init]*k+[0,1,9]+[18,22]*k+[2]
            for base in (0,1):check(s,base);deep+=1
    official=0;class_cases=0;cli=[]
    for row in rows('BidiCharacterTest.txt.gz'):
        cps,d,p,levels=row.split(';');seq=[props[int(k,16)]&31 for k in cps.split()];b=''.join(chr(int(k,16)) for k in cps.split()).encode();d,p=int(d),int(p)
        got=text_check(b,d,seq,p)
        assert [got[i+7]&1==1 for i in range(0,len(got),8)]==[v=='x' for v in levels.split()]
        official+=1
        if official%997==0:cli.append((b,d,got))
    for row in rows('BidiTest.txt.gz'):
        if row.startswith('@Levels:'):mask=[v=='x' for v in row.split(':')[1].split()];continue
        s,flags=row.split(';');seq=[CLASSES.index(c) for c in s.split()]
        for bit,base in ((1,first_strong(seq,False)),(2,0),(4,1)):
            if int(flags,16)&bit:
                got=check(seq,base);assert [got[i+7]&1==1 for i in range(0,len(got),8)]==mask
                class_cases+=1
    # Exact explicit revalidation, 8-bit mutation of every byte in a mixed fixture.
    s=[0,17,19,0,22,18,21,1,22,9,10];r=explicit(s,0);out=C.create_string_buffer(b'Z'*8192,8192);mutations=0;valid_changes=0
    for i in range(len(r)):
        for bit in range(8):
            m=bytearray(r);m[i]^=1<<bit
            classes=m[::4]
            # Original-class mutations can legitimately create different exact explicit records.
            legitimate=all(v<=22 for v in classes) and 10 not in classes[:-1] and bytes(m)==explicit(classes,0)
            got=x(bytes(m),len(s),0,out,1024,0)
            if legitimate:
                assert got==len(s) and out.raw[:len(s)*8]==oracle(m,0);valid_changes+=1
                C.memset(out,ord('Z'),8192)
            else:
                assert got<0 and out.raw==b'Z'*8192,(i,bit,got);mutations+=1
    # A valid alternative packet must be accepted, not confused with corruption.
    alt=explicit([1,0,20,2,22],0);assert x(alt,5,0,out,1024,0)==5 and out.raw[:40]==oracle(alt,0)
    C.memset(out,ord('Z'),8192)
    bad=[b'\xff' ,b'A\xff',b'\xed\xa0\x80',b'\xc0\x80',b'a\nb',b'a'*1025]
    for b in bad:
        for mode in (0,1,2):assert t(b,len(b),asset,mode,out,1024)<0 and out.raw==b'Z'*8192
    for args,err in [((None,1,0,out,1,0),-22),((r,len(s),2,out,1024,0),-22),((r,len(s),0,out,1,0),-28),((r,len(s),0,out,1024,1),-22),((r,1025,0,out,1024,0),-22)]:
        assert x(*args)==err and out.raw==b'Z'*8192
    assert x(r,len(s),0,None,0,0)==len(s)
    assert t(b'',0,asset,2,None,0)==0
    r=explicit([0]*1024,0);w=oracle(r,0);buf=C.create_string_buffer(r+bytes(4096),8192);assert x(buf,1024,0,buf,1024,0)==1024 and buf.raw==w
    result=dict(hand_vectors=len(hand),exhaustive_short_cases=n,deep_and_seeded_cases=deep,official_character_inputs=official,official_class_mode_inputs=class_cases,invalid_explicit_mutations=mutations,valid_explicit_mutations=valid_changes,valid_alternative_packets=1,invalid_utf8_cases=len(bad)*3,invalid_abi_cases=5,query_cases=2,capacity_alias_cases=1)
    exe=H/'fixtures/bidi-sequences'
    if exe.exists():
        for b,m,w in cli:
            p=subprocess.run([exe],input=bytes([m])+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(0,w,b''),(b,p)
        for b in bad:
            p=subprocess.run([exe],input=b'\x02'+b,capture_output=True,timeout=5);assert (p.returncode,p.stdout,p.stderr)==(2,b'',b'')
        result['actual_cli_cases']=len(cli)+len(bad)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
