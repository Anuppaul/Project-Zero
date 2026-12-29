"""Literal x86-64 UAX9 explicit-level and X9 stage; external fixups only."""
import hashlib,struct,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r24a'))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN='d70ebcea09bb67da0f90d6629d02f52afd5f7d6b850462b76dad4a4ef1d39c39'
SIZE=28384
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from('<8s4I',raw);assert (magic,v,n,res)==(b'PZCAT01\0',1,94,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from('<6I',raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b''.join(b for _,_,b,_,_ in tab)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(tab),len(data),0)+b''.join(struct.pack('<6I',k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def explicit():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);jae=lambda l:j('0f83',l);jbe=lambda l:j('0f86',l);go=lambda l:j('e9',l)
    def put(off,v):h('c74424'+f'{off:02x}'+imm(v))
    def load(off):h('8b4424'+f'{off:02x}')
    def store(off):h('894424'+f'{off:02x}')
    def cmp(off,v):h('837c24'+f'{off:02x}'+f'{v:02x}')
    def inc(off):h('ff4424'+f'{off:02x}')
    def dec(off):h('ff4c24'+f'{off:02x}')
    def top():load(0);h('8b848400010000')
    # class bytes,count,base level,out,capacity in records,reserved. 4 bytes per record.
    h('4881fe00040000');ja('early');h('4883fa01');ja('early');h('4d85c9');nz('early')
    h('4885f6');z('input.ok');h('4885ff');z('early');h('4889f8 4801f0');jb('early')
    L('input.ok');h('4981f800040000');ja('early');h('4d85c0');nz('out.present');h('4885c9');nz('early');go('valid')
    L('out.present');h('4885c9');z('early');h('4a8d048500000000 4801c8');jb('early');h('4939f0');jb('room.early')
    L('valid');h('53 4154 4155 4156 4157 4881ec00150000 4989fc 4989f5 4989ce 4d89c7 89d3')
    for off in (0,4,8,12,16):put(off,0)
    h('899c2400010000')
    L('loop');load(16);h('4439e8');jae('finish');h('410fb60404 83f816');ja('bad');store(20);store(28);put(32,0);put(40,0);put(44,0)
    top();h('83e07f');store(24)
    # Explicit format controls and BN are removed by X9; B is terminal.
    cmp(20,9);z('remove');cmp(20,10);z('b')
    cmp(20,14);jb('assign');cmp(20,18);jb('embedding');z('pdf');cmp(20,22);z('pdi')
    # Isolate initiator: preserve outer level / apply old override before push.
    j('e8','override');put(44,1)
    cmp(20,19);z('even');cmp(20,20);z('odd')
    # FSI scan: skip nested isolate contents; stop at matching PDI or end.
    load(16);h('8d4801 31d2')
    L('fsi.loop');h('4439e9');jae('even');h('410fb6040c 83f816');ja('bad')
    h('83f813');jb('fsi.strong');h('83f815');ja('fsi.pdi');h('ffc2');go('fsi.next')
    L('fsi.pdi');h('85d2');z('even');h('ffca');go('fsi.next')
    L('fsi.strong');h('85d2');nz('fsi.next');h('83f800');z('even');h('83f802');ja('fsi.next');put(32,2);go('odd')
    L('fsi.next');h('ffc1');go('fsi.loop')
    L('embedding');put(32,1)
    cmp(20,15);nz('emb.rlo');put(40,1);go('even')
    L('emb.rlo');cmp(20,17);nz('emb.rle');put(40,2);go('odd')
    L('emb.rle');cmp(20,16);z('odd');go('even')
    L('even');load(24);h('83c002 83e0fe');go('candidate')
    L('odd');load(24);h('ffc0 83c801')
    L('candidate');store(36);h('83f87d');ja('overflow');cmp(4,0);nz('overflow');cmp(8,0);nz('overflow')
    # Pack status stack entry: level, override byte, isolate flag.
    load(40);h('c1e008 0b442424');h('8b4c242c c1e110 09c8 8b0c24 ffc1 890c24 89848c00010000')
    cmp(44,0);z('remove');inc(12);go('record')
    L('overflow');cmp(44,0);z('overflow.emb');inc(4);go('record')
    L('overflow.emb');cmp(4,0);nz('remove');inc(8);go('remove')
    L('pdf');cmp(4,0);nz('remove');cmp(8,0);z('pdf.stack');dec(8);go('remove')
    L('pdf.stack');cmp(0,0);z('remove');top();h('a900000100');nz('remove');dec(0);go('remove')
    L('pdi');cmp(4,0);z('pdi.valid');dec(4);go('pdi.assign')
    L('pdi.valid');cmp(12,0);z('pdi.assign');put(8,0)
    L('pop');top();h('a900000100');nz('pop.iso');dec(0);go('pop')
    L('pop.iso');dec(0);dec(12)
    L('pdi.assign');top();h('83e07f');store(24)
    L('assign');j('e8','override');go('record')
    L('b');load(16);h('ffc0 4439e8');nz('bad');h('895c2418');go('record')
    L('remove');put(24,255);put(32,1)
    L('record');load(20);h('8b4c241c c1e108 09c8 8b4c2418 c1e110 09c8 8b4c2420 c1e118 09c8 8b4c2410 89848c00040000');inc(16);go('loop')
    L('finish');h('4d85ff');z('count');h('4c89f7 488db42400040000 4489e9 fc f3a5')
    L('count');h('4c89e8');go('done')
    L('bad');h('48c7c0eaffffff')
    L('done');h('4881c400150000 415f 415e 415d 415c 5b c3')
    # Called by main; return address shifts local offsets by eight.
    L('override');h('8b442408 8b848408010000') # [rsp+rax*4+0x108]
    h('c1e808 83e003 85c0');z('override.ret');h('ffc8 89442424')
    L('override.ret');h('c3')
    L('room.early');h('48c7c0e4ffffff c3')
    L('early');h('48c7c0eaffffff c3')
    return a.finish()
def text_stage():
    a=Image();h,L,j=a.h,a.label,a.rel
    nz=lambda l:j('0f85',l);z=lambda l:j('0f84',l);ja=lambda l:j('0f87',l);neg=lambda l:j('0f88',l);go=lambda l:j('e9',l)
    # text,len,asset (exact pinned 28384 readable bytes),mode,out,capacity
    h('4883f902');ja('early');h('53 4154 4155 4156 4157 4881ec20040000 4989fc 4989f5 4989d6 4d89c7 4c89cb')
    h('4989c8 4531c9 b9'+imm(SIZE));j('e8','paragraph');h('4885c0');neg('done');h('89442404 c7042400000000')
    L('loop');h('4d85ed');z('resolve');h('4c89e7 4c89ee');j('e8','decode');h('4885c0');neg('done')
    h('89c2 48c1e820 4901c4 4929c5 4c89f7 be'+imm(SIZE));j('e8','property');h('4885c0');neg('done')
    h('83e01f 8b0c24 88440c20 ff0424');go('loop')
    L('resolve');h('488d7c2420 8b3424 8b542404 4c89f9 4989d8 4531c9');j('e8','explicit')
    L('done');h('4881c420040000 415f 415e 415d 415c 5b c3')
    L('early');h('48c7c0eaffffff c3')
    for label,id in (('paragraph',188),('property',187)):
        L(label);a.b.extend((R/'r30cq/fixtures'/f'{id}.bin').read_bytes())
    L('decode');a.b.extend((R/'r30c/fixtures/123.bin').read_bytes())
    L('explicit');a.b.extend(explicit());return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((R/'r30cq/fixtures/bidi-paragraph.pzc').read_bytes())
    for i,b in ((189,explicit()),(190,text_stage())):
        (out/f'{i}.bin').write_bytes(b);(out/f'{i}.hex').write_text(b.hex()+'\n');tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/'bidi-explicit.pzc').write_bytes(raw);print('catalog',len(raw),sha(raw).hex())
if __name__=='__main__':build(Path(sys.argv[1]))
