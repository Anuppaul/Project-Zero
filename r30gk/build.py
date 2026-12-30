"""Append the five milestone groups to the verified R30-F catalog."""
import sys,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from r30db.build import prior,link,Image,imm,sha
PIN='2c3e4c4df975161f782852e4e8fd43fe6853b25172c385bc62d569023d0252ee'
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from('<8s4I',raw);assert (magic,v,n,res)==(b'PZCAT01\0',1,130,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from('<6I',raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out

def package(out):
    out.mkdir(parents=True,exist_ok=True)
    base=(ROOT/'r30f/fixtures/responsive.pzc').read_bytes()
    t=entries(base)
    assert prior.catalog(t)==base and len(t)==130
    import motion,paint,library,files,net
    groups=[motion,paint,library,files,net]
    for group in groups:
        for n,b in group.records(t):
            assert n==t[-1][0]+1
            (out/f'{n}.bin').write_bytes(b)
            (out/f'{n}.hex').write_text(b.hex()+'\n')
            t.append((n,1,b,16,int(n==230)))
    c=prior.catalog(t)
    (out/'extended.pzc').write_bytes(c)
    print('catalog',len(t),len(c),sha(c).hex())
    for group in groups:
        link(out,t,c,group.code,group.name)
if __name__=='__main__':package(Path(sys.argv[1]))
