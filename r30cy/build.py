"""Literal x86-64 joining, contextual glyph lookup and mark-base anchors."""
import hashlib,struct,sys
from pathlib import Path
from data import joining,font_tables,anchors
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r24a'))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN='f5a42c7ff41d560fc19199e6ff7dc1d3e67042039a83b7a5a3d1c55a83669b54'
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from('<8s4I',raw);assert (magic,v,n,res)==(b'PZCAT01\0',1,109,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from('<6I',raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b''.join(b for _,_,b,_,_ in tab)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(tab),len(data),0)+b''.join(struct.pack('<6I',k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def scalar_guard(a):
    h,j=a.h,a.rel
    h('4881ffffff1000')
    j('0f87','bad');h('81ff00d80000');j('0f82','valid');h('81ffffdf0000');j('0f86','bad');a.label('valid')
def jt():
    a=Image();h,L,j=a.h,a.label,a.rel;data=joining()
    scalar_guard(a);j('4c8d15','table');h('31c9 ba'+imm(len(data)//8))
    L('loop');h('39d1');j('0f83','finish');h('8d0411 d1e8 413b3cc2');j('0f82','upper')
    h('8d4801');j('e9','loop');L('upper');h('89c2');j('e9','loop')
    L('finish');h('ffc9 418b44ca04 c3')
    L('bad');h('48c7c0eaffffff c3');L('table');a.b.extend(data);return a.finish()
def glyph():
    a=Image();h,L,j=a.h,a.label,a.rel;tab,adv=font_tables()
    h('4883fe03');j('0f87','bad');scalar_guard(a)
    j('4c8d15','table');h('31c9 ba'+imm(len(tab)//12))
    L('loop');h('39d1');j('0f83','missing');h('8d0411 d1e8 448d0440 41c1e002 433b3c02');j('0f84','found');j('0f82','upper')
    h('8d4801');j('e9','loop');L('upper');h('89c2');j('e9','loop')
    L('found');h('4d01c2 410fb7447204');j('4c8d15','advance');h('410fb70c42 c1e110 09c8 c3')
    L('missing');h('48c7c0feffffff c3');L('bad');h('48c7c0eaffffff c3')
    L('table');a.b.extend(tab);L('advance');a.b.extend(adv);return a.finish()
def shape():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);jae=lambda l:j('0f83',l);go=lambda l:j('e9',l);neg=lambda l:j('0f88',l)
    def put(off,v):h('c74424'+f'{off:02x}'+imm(v))
    # scalars,count,run_endpoints,run_count,out,capacity. 16-byte records.
    h('4881fe00040000');ja('early');h('4881f900040000');ja('early');h('4839f1');ja('early')
    h('4981f900040000');ja('early');h('4d85c9');nz('out.present');h('4d85c0');nz('early');go('inputs')
    L('out.present');h('4d85c0');z('early');h('4c89c8 48c1e004 4c01c0');jb('early');h('4939f1');jb('room')
    L('inputs');h('4885f6');nz('nonempty');h('4885c9');nz('early');go('prologue')
    L('nonempty');h('4885ff');z('early');h('4885d2');z('early');h('4885c9');z('early')
    h('488d04b500000000 4801f8');jb('early');h('488d048d00000000 4801d0');jb('early')
    h('31c0 4531d2')
    L('validate');h('4939ca');jae('last');h('423b0492');jae('early');h('428b0492 4839f0');ja('early');h('41ffc2');go('validate')
    L('last');h('4839f0');nz('early')
    L('prologue');h('53 4154 4155 4156 4157 4881ec00420000 4989fc 4989f5 4989d6 4989cf 4c89442420')
    h('31db')
    L('populate');h('4439eb');jae('runs.init');h('418b3c9c');j('e8','jt');h('4885c0');neg('done')
    h('89d9 c1e104 418b149c 89940c00010000 c7840c04010000ffff0000 c7840c0801000000000000 c7840c0c01000000000000 88840c0a010000 ffc3');go('populate')
    # line scan: skip T, U is an explicit connection barrier. C participates
    # but has no contextual substitution. State: prev logical index local8;
    # current logical index ecx, run ordinal local0, exclusive end local4.
    L('runs.init');h('31c9');put(0,0)
    L('run');h('8b442400 4439f8');jae('glyph.init');h('418b0486 89442404');put(8,0xffffffff)
    L('scan');h('3b4c2404');jae('next.run')
    h('89c8 c1e004 8b542400 6689940408010000 0fb694040a010000 83fa05');z('next')
    h('83fa01');z('right');h('83fa03');z('right');h('83fa04');nz('remember')
    L('right');h('8b442408 83f8ff');z('remember');h('c1e004 0fb694040a010000 83fa02');z('connect');h('83fa03');z('connect');h('83fa04');nz('remember')
    L('connect');h('808c040b01000002 89c8 c1e004 808c040b01000001')
    L('remember');h('894c2408')
    L('next');h('ffc1');go('scan')
    L('next.run');h('ff442400');go('run')
    L('glyph.init');h('31db')
    L('glyph.loop');h('4439eb');jae('finish')
    h('89d9 c1e104 8bbc0c00010000 0fb6840c0a010000 31f6 83f801');jb('glyph.select');h('83f803');ja('glyph.select')
    h('0fb6b40c0b010000')
    L('glyph.select');h('4088b40c0c010000 81ff0c200000');z('hidden');h('81ff0d200000');z('hidden');j('e8','glyph')
    h('4883f8fe');z('absent');h('4885c0');neg('done');h('89d9 c1e104 89840c04010000');go('glyph.next')
    L('hidden');h('c6840c0d01000002');go('glyph.next')
    L('absent');h('89d9 c1e104 c6840c0d01000001')
    L('glyph.next');h('ffc3');go('glyph.loop')
    L('finish');h('488b7c2420 4885ff');z('count');h('488db42400010000 4c89e9 48d1e1 f348a5')
    L('count');h('4c89e8')
    L('done');h('4881c400420000 415f 415e 415d 415c 5b c3')
    L('room');h('48c7c0e4ffffff c3');L('early');h('48c7c0eaffffff c3')
    L('jt');a.b.extend(jt());L('glyph');a.b.extend(glyph());return a.finish()
def anchor():
    a=Image();h,L,j=a.h,a.label,a.rel;marks,bases=anchors();n=len(marks)//8
    h('4881ff'+imm(n-1));j('0f87','bad');h('4881fe'+imm(n-1));j('0f87','bad')
    j('4c8d15','marks');h('410fb704f2 83f805');j('0f83','missing')
    # base offset = gid*20+class*4; mark record offset uses rsi.
    h('6bff14 8d3c87');j('4c8d1d','bases')
    h('410fbf043b 3d0080ffff');j('0f84','missing')
    h('410fbf4c3b02 410fbf54f202 29d0 410fbf54f204 29d1')
    # Check both signed deltas, pack low32 and return as nonnegative u64.
    h('3dff7f0000');j('0f8f','bad');h('3d0080ffff');j('0f8c','bad')
    h('81f9ff7f0000');j('0f8f','bad');h('81f90080ffff');j('0f8c','bad')
    h('25ffff0000 c1e110 09c8 c3')
    L('missing');h('48c7c0feffffff c3');L('bad');h('48c7c0eaffffff c3')
    L('marks');a.b.extend(marks);L('bases');a.b.extend(bases);return a.finish()
def text_stage():
    a=Image();h,L,j=a.h,a.label,a.rel
    # utf8,byte_count,output,capacity; strict decode before shape; single run.
    h('4881fe00040000');j('0f87','bad');h('4885f6');j('0f84','prologue');h('4885ff');j('0f84','bad');h('4889f8 4801f0');j('0f82','bad')
    L('prologue');h('53 4154 4155 4156 4157 4881ec20100000 4989fc 4989f5 4989d6 4989cf 31db')
    L('loop');h('4d85ed');j('0f84','shape');h('4c89e7 4c89ee');j('e8','decode');h('4885c0');j('0f88','done')
    h('89449c20 ffc3 48c1e820 4901c4 4929c5');j('e9','loop')
    L('shape');h('891c24 488d7c2420 89de 488d1424 31c9 85db 0f95c1 4d89f0 4d89f9');j('e8','run')
    L('done');h('4881c420100000 415f 415e 415d 415c 5b c3')
    L('bad');h('48c7c0eaffffff c3');L('decode');a.b.extend((R/'r30c/fixtures/123.bin').read_bytes());L('run');a.b.extend(shape());return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((R/'r30cx/fixtures/bidi-display.pzc').read_bytes())
    for i,b in ((204,jt()),(205,glyph()),(206,shape()),(207,anchor()),(208,text_stage())):
        (out/f'{i}.bin').write_bytes(b);(out/f'{i}.hex').write_text(b.hex()+'\n');tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/'arabic-shape.pzc').write_bytes(raw);print('catalog',len(raw),sha(raw).hex())
if __name__=='__main__':build(Path(sys.argv[1]))
