"""Literal x86-64 base-first mark policy and L4 glyph-selection records."""
import hashlib,struct,sys
from pathlib import Path
from data import table
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r24a'))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN='ad08134011943598ba10f68378edc18c8d6cf86bd0ba4c8b503db09dd258ea90'
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from('<8s4I',raw);assert (magic,v,n,res)==(b'PZCAT01\0',1,106,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from('<6I',raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b''.join(b for _,_,b,_,_ in tab)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(tab),len(data),0)+b''.join(struct.pack('<6I',k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def decision():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jae=lambda l:j('0f83',l);jb=lambda l:j('0f82',l);go=lambda l:j('e9',l);neg=lambda l:j('0f88',l)
    # asset,scalar,level. Result low u32 candidate; high u32 flags.
    h('4883fa7e');ja('early')
    h('53 4154 4155 4989f4 4989d5 4889f2 be'+imm(28384));j('e8','property');h('4885c0');neg('done');h('4889c3')
    # Binary search category-run starts. Last start <= scalar.
    j('4c8d15','table');h('31c9 ba'+imm(len(table())//8))
    L('search');h('39d1');jae('classified');h('8d0411 d1e8 453b24c2');jb('upper')
    h('8d4801');go('search')
    L('upper');h('89c2');go('search')
    L('classified');h('ffc9 458b44ca04 4489e0 41f6c501');z('pack')
    h('f6c320');z('pack');h('4889da 48c1ea1d 81e2ffff1f00');z('unmapped')
    h('8d42ff 4183c804');go('pack')
    L('unmapped');h('4183c808')
    L('pack');h('49c1e020 4c09c0')
    L('done');h('415d 415c 5b c3')
    L('early');h('48c7c0eaffffff c3')
    L('property');a.b.extend((R/'r30cq/fixtures/187.bin').read_bytes())
    L('table');a.b.extend(table());return a.finish()
def stage():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);jae=lambda l:j('0f83',l);jbe=lambda l:j('0f86',l);go=lambda l:j('e9',l);neg=lambda l:j('0f88',l)
    def put(off,v):h('c74424'+f'{off:02x}'+imm(v))
    # Same inputs as 199, output capacity in 16-byte records.
    h('4881fe00040000');ja('early');h('4981f900040000');ja('early')
    h('4d85c9');nz('out.present');h('4d85c0');nz('early');go('prologue')
    L('out.present');h('4d85c0');z('early');h('4c89c8 48c1e004 4c01c0');jb('early');h('4939f1');jb('room')
    L('prologue');h('53 4154 4155 4156 4157 4881ec00630000 4989fc 4989f5 4989d6 4d89c7')
    h('4c8d842400010000 41b900040000');j('e8','reorder');h('4885c0');neg('done')
    h('31db')
    L('populate');h('4439eb');jae('group.init')
    # Copy L2 record; flags byte (previous reserved) overwritten; preserve original scalar.
    h('4889d8 48c1e004 488b8cdc00010000 48898c0400210000 418b149c 89940408210000 8994040c210000')
    h('0fb68c0406210000 81f9ff000000');z('populate.next')
    h('4c89f7 89d6 89ca');j('e8','decision');h('4885c0');neg('done')
    h('4889d9 48c1e104 89840c0c210000 48c1e820 88840c07210000')
    L('populate.next');h('ffc3');go('populate')
    # logical scan, grouping only retained same-line/equal odd level,
    # adjacent in L2 reverse order. Keep old inverse until entire pass.
    L('group.init');h('4c8d942400210000 31c9');put(0,65535);put(4,65535);put(8,0)
    L('group');h('4439e9');jae('flush.final')
    h('89c8 c1e004 410fb7540202 81faffff0000');z('group.next')
    h('410fb6740207 418b440204 25ffffff00 8944240c') # line and level packed
    h('817c2400ffff0000')
    z('start')
    h('40f6c601');z('flush')
    h('3b442408');nz('flush');h('8d4201 3b442404');nz('flush')
    h('89542404');go('group.next')
    L('flush');j('e8','reverse');put(0,65535)
    # reverse helper preserves ecx, edx, esi; current fields stay.
    L('start');h('40f6c602');z('group.next');h('f744240c00000100');z('group.next')
    h('89542400 89542404 8b44240c 89442408')
    L('group.next');h('ffc1');go('group')
    L('flush.final');j('e8','reverse')
    # Recompute inverse map from final visual order; sentinel tail untouched.
    h('31c9')
    L('inverse');h('4439e9');jae('finish');h('89c8 c1e004 410fb70402 3dffff0000');z('finish')
    h('c1e004 6641894c0202 ffc1');go('inverse')
    L('finish');h('4d85ff');z('count');h('4c89ff 4c89d6 4c89e9 48d1e1 f348a5')
    L('count');h('4c89e8')
    L('done');h('4881c400630000 415f 415e 415d 415c 5b c3')
    # helper rsp+8 due to return address. reverse visual words only.
    L('reverse');h('448b44240c 448b4c2408 4181f9ffff0000');z('rev.ret')
    L('swap');h('4539c8');jae('rev.ret')
    h('4489c0 c1e004 4589cb 41c1e304 410fb73c02 430fb71c1a')
    h('6641891c02 6643893c1a 41ffc0 41ffc9');go('swap')
    L('rev.ret');h('c3')
    L('room');h('48c7c0e4ffffff c3')
    L('early');h('48c7c0eaffffff c3')
    L('reorder');a.b.extend((R/'r30cw/fixtures/199.bin').read_bytes())
    L('decision');a.b.extend(decision());return a.finish()
def text_stage():
    a=Image();h,L,j=a.h,a.label,a.rel
    ja=lambda l:j('0f87',l);z=lambda l:j('0f84',l);neg=lambda l:j('0f88',l);go=lambda l:j('e9',l)
    h('4883f902');ja('early');h('53 4154 4155 4156 4157 4881ec40100000 4989fc 4989f5 4989d6 4d89c7 4c89cb')
    h('4989c8 4531c9 b9'+imm(28384));j('e8','paragraph');h('4885c0');neg('done')
    h('4889442408 c7042400000000')
    L('loop');h('4d85ed');z('resolve');h('4c89e7 4c89ee');j('e8','decode');h('4885c0');neg('done')
    h('8b0c24 89448c40 ff0424 48c1e820 4901c4 4929c5');go('loop')
    L('resolve');h('488d442400 4889442410 31c0 833c2400 0f95c0 4889442418')
    h('488d7c2440 8b3424 4c89f2 488d4c2408 4d89f8 4989d9');j('e8','stage')
    L('done');h('4881c440100000 415f 415e 415d 415c 5b c3')
    L('early');h('48c7c0eaffffff c3')
    L('paragraph');a.b.extend((R/'r30cq/fixtures/188.bin').read_bytes())
    L('decode');a.b.extend((R/'r30c/fixtures/123.bin').read_bytes())
    L('stage');a.b.extend(stage());return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((R/'r30cw/fixtures/bidi-reorder.pzc').read_bytes())
    for i,b in ((201,decision()),(202,stage()),(203,text_stage())):
        (out/f'{i}.bin').write_bytes(b);(out/f'{i}.hex').write_text(b.hex()+'\n');tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/'bidi-display.pzc').write_bytes(raw);print('catalog',len(raw),sha(raw).hex())
if __name__=='__main__':build(Path(sys.argv[1]))
