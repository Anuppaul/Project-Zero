"""Literal x86-64 Bidi_Class and paragraph-level APIs; no compiler/assembler."""
import hashlib,struct,sys
from pathlib import Path
from data import asset
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r24a'))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN='14a3355e0391b26e2cf0ee056f770c272a6c792ef330eec923c6f4c567a5f33b'
SIZE=len(asset());COUNT=(SIZE-16)//16
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from('<8s4I',raw);assert (magic,v,n,res)==(b'PZCAT01\0',1,91,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from('<6I',raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b''.join(b for _,_,b,_,_ in tab)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(tab),len(data),0)+b''.join(struct.pack('<6I',k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def property_code():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);jbe=lambda l:j('0f86',l);jae=lambda l:j('0f83',l);go=lambda l:j('e9',l)
    h('4885ff');z('bad');h('4881fe'+imm(SIZE));nz('bad');h('4889f8 4801f0');jb('bad')
    h('48b8'+b'PZBD151\0'.hex()+' 483907');nz('bad');h('817f08'+imm(COUNT));nz('bad');h('837f0c00');nz('bad');h('837f1000');nz('bad')
    h('4881faffff1000');ja('bad');h('81fa00d80000');jb('valid');h('81faffdf0000');jbe('bad')
    L('valid');h('4531c0 41b9'+imm(COUNT))
    L('loop');h('4539c8');jae('finish');h('438d0408 d1e8 89c1 48c1e104 8b4c0f10 39d1');ja('upper')
    h('448d4001');go('loop');L('upper');h('4189c1');go('loop')
    L('finish');h('4585c0');z('bad');h('418d40ff 48c1e004 837c071400');nz('bad');h('488b440718 4889c1 48c1e933');nz('bad');h('89c1 83e11f 83f916');ja('bad');h('c3')
    L('bad');h('48c7c0eaffffff c3');return a.finish()
def paragraph():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);go=lambda l:j('e9',l);neg=lambda l:j('0f88',l)
    # text,bytes,asset,asset bytes,mode (0 LTR,1 RTL,2 auto),reserved zero.
    h('4881fe00040000');ja('early');h('4885f6');z('text.ok');h('4885ff');z('early');h('4889f8 4801f0');jb('early')
    L('text.ok');h('4881f9'+imm(SIZE));nz('early');h('4983f802');ja('early');h('4d85c9');nz('early')
    h('53 4154 4155 4156 4157 4883ec10 4989fc 4989f5 4989d6 4d89c7 c7042402000000 c744240400000000')
    h('4c89f7 be'+imm(SIZE)+' 31d2');j('e8','property');h('4885c0');neg('done')
    L('loop');h('4d85ed');z('finish');h('4c89e7 4c89ee');j('e8','decode');h('4885c0');neg('done')
    h('89c2 48c1e820 4901c4 4929c5 4c89f7 be'+imm(SIZE));j('e8','property');h('4885c0');neg('done');h('83e01f')
    # B ends the supplied single paragraph; reject any later byte.
    h('83f80a');nz('isolate');h('4d85ed');nz('bad');go('finish')
    L('isolate');h('83f813');jb('strong');h('83f815');ja('pdi');h('ff442404');go('loop')
    L('pdi');h('83f816');nz('strong');h('837c240400');z('loop');h('ff4c2404');go('loop')
    L('strong');h('837c240400');nz('loop');h('833c2402');nz('loop');h('83f800');z('ltr');h('83f802');ja('loop');h('c7042401000000');go('loop')
    L('ltr');h('c7042400000000');go('loop')
    L('finish');h('4c89f8 83f802');nz('done');h('8b0424 83f802');nz('done');h('31c0');go('done')
    L('bad');h('48c7c0eaffffff')
    L('done');h('4883c410 415f 415e 415d 415c 5b c3')
    L('early');h('48c7c0eaffffff c3')
    L('property');a.b.extend(property_code());L('decode');a.b.extend((R/'r30c/fixtures/123.bin').read_bytes())
    return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((R/'r30cp/fixtures/fallback-layout.pzc').read_bytes())
    for i,b,k in ((186,asset(),1),(187,property_code(),0),(188,paragraph(),0)):
        (out/f'{i}.bin').write_bytes(b);tab.append((i,1,b,16,k))
        if k==0:(out/f'{i}.hex').write_text(b.hex()+'\n')
        print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/'bidi-paragraph.pzc').write_bytes(raw);print('catalog',len(raw),sha(raw).hex())
if __name__=='__main__':build(Path(sys.argv[1]))
