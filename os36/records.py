"""Read the hash-pinned native SDK once. All code is PIC with no host imports."""
import struct,hashlib
from pathlib import Path
from registry_abi import VA,U,d,q
ROOT=Path(__file__).resolve().parents[1]
SIDE=0x41c000
FROZEN=0x420000
PT=0x424000
MAPPED=0x427000
END=MAPPED+0x2b0000
VIEW2=VA+0x5000
SDK=VA+0x200000
STACK=VA+0x600000
WORK=STACK+4096
CANVAS=WORK+0x56000
def load():
    raw=(ROOT/'r30w/expanded.pzc').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='ce8c9ebfff8b1e89d1d2f74dae8dfc00691c14ebd0492d7fdd8a03f46eb9b672'
    pos=24+184*56;out={}
    for i in range(184):
        k,v,n,align,mode,z,digest=struct.unpack_from('<6I32s',raw,24+i*56)
        data=raw[pos:pos+n];pos+=n
        if k in (135,288,293,298,300,301,302,303,133,161,177,299):
            assert mode==int(k in (133,161,177,299)) and hashlib.sha256(data).digest()==digest
            out[k]=data
    assert len(out)==12 and pos==len(raw)
    return out
DATA=load()
def pack(ids):
    raw=bytearray()
    for k in ids:
        OFF[k]=len(raw)
        raw+=DATA[k];raw+=bytes(-len(raw)%16)
    return bytes(raw)+bytes(-len(raw)%4096)
OFF={}
CODE=pack([135,288,293,298,300,301,302,303])
RO=pack([133,161,177,299])
ADDR={k:SDK+OFF[k]+(0x40000 if k in (133,161,177,299) else 0x1000) for k in OFF}
assert len(CODE)<0x3f000 and len(RO)<0x1c0000
def mappings(a):
    # R12 is the pinned worker's root. Three additional user PTs.
    h,L,j=a.h,a.l,a.r
    for i in range(3):
        h('498d87'+d(PT+4096*i)+'4883c807 49898424'+d(0x2008+8*i))
    def pages(name,off,where,n,flags):
        if isinstance(off,str):j('488d05',off)
        else:h('498d87'+d(off))
        h('48ba'+q(flags)+'4809d0')
        h(('498dbc24'+d(0x3000+8*(where//4096))) if where<0x200000 else '498dbf'+d(PT+8*((where-0x200000)//4096)))
        h('b9'+d(n));L('gui_map_'+name);h('48ab 480500100000 ffc9');j('0f85','gui_map_'+name)
    nx=1<<63
    pages('snapshot',FROZEN,0x5000,4,nx|5)
    pages('control','sdk_controls',0x200000,1,5)
    pages('code','sdk_pic',0x201000,len(CODE)//4096,5)
    pages('assets','sdk_ro',0x240000,len(RO)//4096,nx|5)
    pages('stack',MAPPED,0x400000,512,nx|7)
    pages('workspace',MAPPED+0x200000,0x601000,176,nx|7)
