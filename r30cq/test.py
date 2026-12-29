"""Exhaustive scalar and official paragraph-field evidence; external test only."""
import ctypes as C,mmap,struct,sys,json,random,subprocess
from pathlib import Path
from data import properties,lines
H=Path(__file__).resolve().parent
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(i,*args):
    b=(H/'fixtures'/f'{i}.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0
    maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def main():
    a=(H/'fixtures/186.bin').read_bytes();t=C.create_string_buffer(a);n=len(a);p=properties()
    prop=native(187,P,Q,Q);para=native(188,P,Q,P,Q,Q,Q)
    def level(b,m=2):return para(b,len(b),t,n,m,0)
    checked=0
    for cp,v in enumerate(p):
        got=prop(t,n,cp)
        assert got==(-22 if 0xd800<=cp<=0xdfff else v),(hex(cp),got,v)
        checked+=not 0xd800<=cp<=0xdfff
    cases=0;maxbytes=0;cli=[]
    for row in lines('BidiCharacterTest'):
        cps,d,w=row.split(';');b=''.join(chr(int(x,16)) for x in cps.split()).encode();d,w=int(d),int(w)
        got=level(b,d);assert got==w,(row,got)
        maxbytes=max(maxbytes,len(b));cases+=1
        if cases%997==0:cli.append((b,d,w))
    rng=random.Random(30188)
    def oracle(cps,mode):
        stack=0;ans=0;found=False
        for i,x in enumerate(cps):
            if p[x]&31==10:
                if i!=len(cps)-1:return -22
                break
            c=p[x]&31
            if c in (19,20,21):stack+=1
            elif c==22:stack=max(0,stack-1)
            elif not stack and not found and c<=2:ans=int(c!=0);found=True
        return ans if mode==2 else mode
    pool=[0x61,0x5d0,0x627,0x30,0x20,0x2066,0x2067,0x2068,0x2069,0x202a,0x202e,0x202c,0x0a,0x2029,0x1f600,0x590,0x860,0x10ffff]
    for i in range(10000):
        cps=rng.choices(pool,k=rng.randrange(0,100));b=''.join(map(chr,cps)).encode()
        for mode in range(3):
            w=oracle(cps,mode);got=level(b,mode);assert got==w,(cps,mode,w,got)
    boundaries=[(b'',2,0),(b'a'*1024,2,0),('א'.encode()*512,2,1),('\u2067א\u2069A'.encode(),2,0),('\u2067א'.encode(),2,0),('\u2069א'.encode(),2,1),(b'a\n',2,0),(b'\nA',2,-22),(b'a\n\n',2,-22),(b'a'*1025,2,-22)]
    for b,m,w in boundaries:assert level(b,m)==w,(b,m,w,level(b,m))
    invalid=[b'\xff',b'\xc0\x80',b'\xe0\x80\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\x80',b'\xf0\x9f',b'A\xff',b'\n\xff']
    for b in invalid:
        for m in range(3):assert level(b,m)<0
    bad=[prop(t,n,0x110000),prop(t,n,1<<32),prop(t,n,2**64-1),prop(None,n,0),prop(t,n-1,0),para(None,1,t,n,2,0),para(b'a',1,t,n,3,0),para(b'a',1,t,n,2,1),para(b'a',1,t,n-1,2,0),para(b'a',1,None,n,2,0)]
    for off in (0,8,12,16):
        corrupt=bytearray(a);corrupt[off]^=1;bad.append(prop(bytes(corrupt),n,0))
    assert all(x==-22 for x in bad),bad
    result=dict(valid_scalar_properties=checked,surrogates_rejected=2048,official_paragraph_fields=cases,max_official_utf8_bytes=maxbytes,seeded_direction_cases=30000,boundary_cases=len(boundaries),invalid_utf8_cases=len(invalid)*3,invalid_abi_and_asset_headers=len(bad))
    executable=H/'fixtures/bidi-paragraph'
    if executable.exists():
        for b,m,w in cli+boundaries+[(v,2,-1) for v in invalid]:
            out=subprocess.run([executable],input=bytes([m])+b,capture_output=True,timeout=5)
            assert (out.returncode,out.stdout,out.stderr)==((0,bytes([w]),b'') if w>=0 else (2,b'',b'')),(b,m,w,out)
        result['linked_cli_cases']=len(cli)+len(boundaries)+len(invalid)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
