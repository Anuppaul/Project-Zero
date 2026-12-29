"""Literal x86-64 multiline L1/L2 maps; host packing/fixups only."""
import hashlib,struct,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r24a'))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN='2e35a14fa12db79b0176a70aae1b9a6ea9a907e9ab31dca8c011eca8958bb7da'
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from('<8s4I',raw);assert (magic,v,n,res)==(b'PZCAT01\0',1,104,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from('<6I',raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b''.join(b for _,_,b,_,_ in tab)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(tab),len(data),0)+b''.join(struct.pack('<6I',k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def reorder():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);jae=lambda l:j('0f83',l);jbe=lambda l:j('0f86',l);go=lambda l:j('e9',l);neg=lambda l:j('0f88',l)
    def put(off,v):h('c74424'+f'{off:02x}'+imm(v))
    def load(off):h('8b4424'+f'{off:02x}')
    def store(off):h('894424'+f'{off:02x}')
    def inc(off):h('ff4424'+f'{off:02x}')
    # scalars, count, asset, {base:u64, ends:*u32, lines:u64}, out, capacity.
    # native prior validates scalars; descriptor and endpoints checked before call.
    h('4881fe00040000');ja('early');h('4981f900040000');ja('early')
    h('4885c9');z('early');h('4889c8 4883c018');jb('early')
    h('4d85c9');nz('out.present');h('4d85c0');nz('early');go('desc')
    L('out.present');h('4d85c0');z('early');h('4a8d04cd00000000 4c01c0');jb('early');h('4939f1');jb('room')
    L('desc');h('48833901');ja('early');h('4c8b5108 4c8b5910 4939f3');ja('early')
    h('4885f6');nz('nonempty');h('4d85db');nz('early');go('prologue')
    L('nonempty');h('4d85db');z('early');h('4d85d2');z('early');h('4a8d049d00000000 4c01d0');jb('early')
    # Endpoints strictly increasing and last equals count.
    h('31c0 4531c9'); # eax previous; r9d index temporarily (capacity already validated)
    L('check.ends');h('4539d9');jae('end.check');h('433b048a')
    jae('early');h('438b048a 4839f0');ja('early');h('41ffc1');go('check.ends')
    L('end.check');h('4839f0');nz('early')
    # r9 capacity overwritten for nonempty; recover query using out pointer only.
    L('prologue');h('53 4154 4155 4156 4157 4881ec00b00000 4989f4 4d89c5 4989ce')
    h('4c89542420 4c895c2428 488b09 894c2430')
    h('4c8d842400010000 41b900040000');j('e8','levels');h('4885c0');neg('done')
    # all maps initially sentinel; line and level assigned even X9.
    h('4c8d9c2400010000 4c8d942400810000 31c9')
    L('init');h('4439e1');jae('line.init');h('41c704caffffffff 41c744ca040000ff00 ffc1');go('init')
    L('line.init');put(0,0);put(8,0);put(16,0)
    L('line');load(8);h('3b442428');jae('inverse.init')
    h('488b542420 8b0482');store(4);load(16);store(12)
    # backward L1 from implicit levels; reset flag edx.
    load(4);h('89c1 ba01000000')
    L('l1');h('3b4c2400');jbe('collect.init');h('ffc9 89c8 c1e005 410fb6740319 8b442408 66418944ca04 418874ca06 81feff000000');z('l1')
    h('89c8 c1e005 410fb60403 83f80a');z('sep');h('83f80b');z('sep');h('83f80c');z('space');h('83f813');jb('nonspace');h('83f816');jbe('space')
    L('nonspace');h('31d2');go('l1')
    L('sep');h('ba01000000')
    L('space');h('85d2');z('l1');h('8b442430 418844ca06');go('l1')
    # collect active original indices in line order; compute maximum and min odd.
    L('collect.init');put(20,0);put(24,127);h('8b4c2400')
    L('collect');h('3b4c2404');jae('threshold.init');h('410fb674ca06 81feff000000');z('collect.next')
    load(16);h('6641890cc2');inc(16)
    h('3b742414');jbe('odd');h('89742414')
    L('odd');h('40f6c601');z('collect.next');h('3b742418');jae('collect.next');h('89742418')
    L('collect.next');h('ffc1');go('collect')
    L('threshold.init');load(20);store(28)
    L('threshold');load(28);h('3b442418');jb('line.next')
    load(12);store(52)
    L('scan');load(52);h('3b442410');jae('threshold.next')
    h('410fb70cc2 410fb674ca06 3b74241c');jb('scan.next')
    store(56)
    L('run');inc(52);load(52);h('3b442410');jae('reverse.init')
    h('410fb70cc2 410fb674ca06 3b74241c');jae('run')
    # reverse [run_start,scan) using visual map entries only.
    L('reverse.init');h('8b4c2438 89c2 ffca')
    L('reverse');h('39d1');jae('scan');h('410fb704ca 410fb734d2 66418934ca 66418904d2 ffc1 ffca');go('reverse')
    L('scan.next');inc(52);go('scan')
    L('threshold.next');h('ff4c241c');go('threshold')
    L('line.next');load(4);store(0);inc(8);go('line')
    L('inverse.init');h('31c9')
    L('inverse');h('3b4c2410');jae('finish');h('410fb704ca 6641894cc202 ffc1');go('inverse')
    # stage map then publish; input/output/descriptor alias allowed.
    L('finish');h('4d85ed');z('count');h('4c89ef 4c89d6 4c89e1 f348a5')
    L('count');h('4c89e0')
    L('done');h('4881c400b00000 415f 415e 415d 415c 5b c3')
    L('room');h('48c7c0e4ffffff c3')
    L('early');h('48c7c0eaffffff c3')
    L('levels');a.b.extend((R/'r30cv/fixtures/197.bin').read_bytes());return a.finish()
def text_stage():
    a=Image();h,L,j=a.h,a.label,a.rel
    ja=lambda l:j('0f87',l);z=lambda l:j('0f84',l);neg=lambda l:j('0f88',l);go=lambda l:j('e9',l)
    # Single-line strict UTF8 convenience wrapper; scalar API handles arbitrary ends.
    h('4883f902');ja('early');h('53 4154 4155 4156 4157 4881ec40100000 4989fc 4989f5 4989d6 4d89c7 4c89cb')
    h('4989c8 4531c9 b9'+imm(28384));j('e8','paragraph');h('4885c0');neg('done')
    h('4889442408 c7042400000000')
    L('loop');h('4d85ed');z('resolve');h('4c89e7 4c89ee');j('e8','decode');h('4885c0');neg('done')
    h('8b0c24 89448c40 ff0424 48c1e820 4901c4 4929c5');go('loop')
    L('resolve');h('488d442400 4889442410 31c0 833c2400 0f95c0 4889442418')
    h('488d7c2440 8b3424 4c89f2 488d4c2408 4d89f8 4989d9');j('e8','reorder')
    L('done');h('4881c440100000 415f 415e 415d 415c 5b c3')
    L('early');h('48c7c0eaffffff c3')
    L('paragraph');a.b.extend((R/'r30cq/fixtures/188.bin').read_bytes())
    L('decode');a.b.extend((R/'r30c/fixtures/123.bin').read_bytes())
    L('reorder');a.b.extend(reorder());return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((R/'r30cv/fixtures/bidi-levels.pzc').read_bytes())
    for i,b in ((199,reorder()),(200,text_stage())):
        (out/f'{i}.bin').write_bytes(b);(out/f'{i}.hex').write_text(b.hex()+'\n');tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/'bidi-reorder.pzc').write_bytes(raw);print('catalog',len(raw),sha(raw).hex())
if __name__=='__main__':build(Path(sys.argv[1]))
