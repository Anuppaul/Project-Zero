"""Literal x86-64 neutral/implicit resolution and single-line L1."""
import hashlib,struct,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r24a'))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN='e9d6a08a5bc51fcc2984877c96c3521401265b615b0f023ce235f9172b4f1ad3'
SIZE=28384
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from('<8s4I',raw);assert (magic,v,n,res)==(b'PZCAT01\0',1,102,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from('<6I',raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b''.join(b for _,_,b,_,_ in tab)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(tab),len(data),0)+b''.join(struct.pack('<6I',k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def levels():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);jae=lambda l:j('0f83',l);jbe=lambda l:j('0f86',l);go=lambda l:j('e9',l);neg=lambda l:j('0f88',l)
    def put(off,v):h('c74424'+f'{off:02x}'+imm(v))
    def load(off):h('8b4424'+f'{off:02x}')
    def store(off):h('894424'+f'{off:02x}')
    def inc(off):h('ff4424'+f'{off:02x}')
    # scalars,count,asset,base,out,capacity. Locals root=0, current=4,
    # neutral start=8, scan=12, preceding=16, eos=20, embed=24, dir=28,
    # base=32. N0 records 0x100..0x6100, types 0x6100, I levels 0x6500,
    # single-line L1 levels 0x6900. Output packed only after all validated.
    h('4881fe00040000');ja('early');h('4883f901');ja('early')
    h('4885f6');z('input.ok');h('4885ff');z('early');h('488d04b500000000 4801f8');jb('early')
    L('input.ok');h('4981f900040000');ja('early');h('4d85c9');nz('out.present');h('4d85c0');nz('early');go('valid')
    L('out.present');h('4d85c0');z('early');h('4c89c8 48c1e005 4c01c0');jb('early');h('4939f1');jb('room')
    L('valid');h('53 4154 4155 4156 4157 4881ec00700000 4989fc 4989f5 4989d6 4d89c7 4c89cb 894c2420')
    # Prior native engine validates and resolves original scalars, even empty input.
    h('4c89e7 4c89ee 4c89f2 8b4c2420 4c8d842400010000 41b900040000');j('e8','brackets');h('4885c0');neg('done')
    h('31c9')
    L('init');h('4439e9');jae('roots.init');h('488d0449 48c1e003 0fb6840416010000 88840c00610000 ffc1');go('init')
    L('roots.init');put(0,0)
    L('roots');load(0);h('4439e8');jae('implicit.init');h('488d0440 48c1e003 f684040b01000002');z('root.next')
    h('0fb68c0408010000 894c2410 0fb68c0409010000 894c2414 0fb68c040a010000 83e101 894c2418')
    load(0);store(4)
    L('seq');load(4);h('3dffff0000');z('root.next');h('0fb6840400610000');j('e8','strong');h('83f8ff');z('neutral')
    store(16);load(4);j('e8','next');store(4);go('seq')
    # Maximal neutral/isolate-format run: compare strong bounds, use embedding on conflict.
    L('neutral');load(4);store(8);store(12)
    L('scan');load(12);j('e8','next');store(12);h('3dffff0000');z('eos')
    h('0fb6840400610000');j('e8','strong');h('83f8ff');z('scan');go('choose')
    L('eos');load(20)
    L('choose');h('3b442410');z('direction');load(24)
    L('direction');store(28);load(8)
    L('fill');h('3b44240c');z('filled');h('8b4c241c 888c0400610000');j('e8','next');go('fill')
    L('filled');load(12);store(4);go('seq')
    L('root.next');inc(0);go('roots')
    # Compute I1/I2, preserving N0 type and explicit level in prior record.
    L('implicit.init');h('31c9')
    L('implicit');h('4439e9');jae('l1.init')
    h('488d0449 48c1e003 0fb6940402010000 0fb6840c00610000 3dff000000');z('removed')
    h('83f801');jbe('i.type.ok');h('83f803');z('i.type.ok');h('83f806');nz('bad')
    L('i.type.ok');h('f6c201');z('even');h('83f801');z('i.store');h('ffc2');go('i.store')
    L('even');h('85c0');z('i.store');h('83f801');z('even.r');h('83c202');go('i.store')
    L('even.r');h('ffc2');go('i.store')
    L('removed');h('baff000000')
    L('i.store');h('88940c00650000 88940c00690000 ffc1');go('implicit')
    # L1 for one supplied line: backward pass; B/S and trailing or
    # pre-B/S original WS/isolate chars take paragraph level, X9 skipped.
    L('l1.init');h('4489e9 ba01000000')
    L('l1');h('85c9');z('finish');h('ffc9 80bc0c00610000ff');z('l1')
    h('488d0449 48c1e003 0fb6840400010000 83f80a');z('sep');h('83f80b');z('sep')
    h('83f80c');z('space');h('83f813');jb('nonspace');h('83f816');jbe('space')
    L('nonspace');h('31d2');go('l1')
    L('sep');h('ba01000000')
    L('space');h('85d2');z('l1');h('8b442420 88840c00690000');go('l1')
    # No writes before validation; pack 32-byte record in caller buffer.
    L('finish');h('4885db');z('count');h('31c9')
    L('pack');h('4439e9');jae('count')
    h('488d0449 48c1e003 89ca 48c1e205')
    h('488bb40400010000 49893417 488bb40408010000 4989741708 488bb40410010000 4989741710')
    h('0fb6840c00610000 4188441718 0fb6840c00650000 4188441719 0fb6840c00690000 418844171a 41c744171b00000000 41c644171f00 ffc1');go('pack')
    L('count');h('4c89e8');go('done')
    L('bad');h('48c7c0eaffffff')
    L('done');h('4881c400700000 415f 415e 415d 415c 5b c3')
    # Helpers use rsp+8 adjustment for return address, preserve locals.
    L('next');h('488d0440 48c1e003 0fb784040e010000 c3')
    L('strong');h('83f801');jbe('strong.ret');h('83f803');z('strong.r');h('83f806');z('strong.r');h('b8ffffffff c3')
    L('strong.r');h('b801000000')
    L('strong.ret');h('c3')
    L('room');h('48c7c0e4ffffff c3')
    L('early');h('48c7c0eaffffff c3')
    L('brackets');a.b.extend((R/'r30cu/fixtures/195.bin').read_bytes());return a.finish()
def text_stage():
    a=Image();h,L,j=a.h,a.label,a.rel
    ja=lambda l:j('0f87',l);z=lambda l:j('0f84',l);neg=lambda l:j('0f88',l);go=lambda l:j('e9',l)
    h('4883f902');ja('early');h('53 4154 4155 4156 4157 4881ec20100000 4989fc 4989f5 4989d6 4d89c7 4c89cb')
    h('4989c8 4531c9 b9'+imm(SIZE));j('e8','paragraph');h('4885c0');neg('done');h('89442404 c7042400000000')
    L('loop');h('4d85ed');z('resolve');h('4c89e7 4c89ee');j('e8','decode');h('4885c0');neg('done')
    h('8b0c24 89448c20 ff0424 48c1e820 4901c4 4929c5');go('loop')
    L('resolve');h('488d7c2420 8b3424 4c89f2 8b4c2404 4d89f8 4989d9');j('e8','levels')
    L('done');h('4881c420100000 415f 415e 415d 415c 5b c3')
    L('early');h('48c7c0eaffffff c3')
    L('paragraph');a.b.extend((R/'r30cq/fixtures/188.bin').read_bytes())
    L('decode');a.b.extend((R/'r30c/fixtures/123.bin').read_bytes())
    L('levels');a.b.extend(levels());return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((R/'r30cu/fixtures/bidi-brackets.pzc').read_bytes())
    for i,b in ((197,levels()),(198,text_stage())):
        (out/f'{i}.bin').write_bytes(b);(out/f'{i}.hex').write_text(b.hex()+'\n');tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/'bidi-levels.pzc').write_bytes(raw);print('catalog',len(raw),sha(raw).hex())
if __name__=='__main__':build(Path(sys.argv[1]))
