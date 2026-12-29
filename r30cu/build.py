"""Literal x86-64 Unicode paired bracket identification and N0 resolution."""
import hashlib,struct,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r24a'))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN='8cf323a7fbf92cdf7ee1852449b73cc3e4128a0bb1c6af3df52b2be4119a59ee'
SIZE=28384
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from('<8s4I',raw);assert (magic,v,n,res)==(b'PZCAT01\0',1,100,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from('<6I',raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b''.join(b for _,_,b,_,_ in tab)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(tab),len(data),0)+b''.join(struct.pack('<6I',k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def brackets():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);jae=lambda l:j('0f83',l);jbe=lambda l:j('0f86',l);go=lambda l:j('e9',l);neg=lambda l:j('0f88',l)
    def put(off,v):h('c74424'+f'{off:02x}'+imm(v))
    def load(off):h('8b4424'+f'{off:02x}')
    def store(off):h('894424'+f'{off:02x}')
    def inc(off):h('ff4424'+f'{off:02x}')
    # Scalars,count,asset,base,out,capacity. Locals base=0,index=4,seq length=8,
    # bracket stack depth=12,root=16,pos=20,open=24,close=28,embed=32,sos=36,
    # opposite=40,direction=44,open index=48,close index=52.
    # metadata 100, classes 1100, explicit 1500, weak 2500, types 6500,
    # pair 6900, flags 7900, seq indices 7d00, scratch opening positions 8d00,
    # bracket stack 9d00, output a000..10000.
    h('4881fe00040000');ja('early');h('4883f901');ja('early')
    h('4885f6');z('input.ok');h('4885ff');z('early');h('488d04b500000000 4801f8');jb('early')
    L('input.ok');h('4981f900040000');ja('early');h('4d85c9');nz('out.present');h('4d85c0');nz('early');go('valid')
    L('out.present');h('4d85c0');z('early');h('4b8d0449 48c1e003 4c01c0') # cap*24
    jb('early');h('4939f1');jb('room')
    L('valid');h('53 4154 4155 4156 4157 4881ec00000100 4989fc 4989f5 4989d6 4d89c7 4c89cb 894c2400')
    h('4c89f7 be'+imm(SIZE)+' 31d2');j('e8','property');h('4885c0');neg('done');h('4d85ed');z('count')
    put(4,0)
    L('properties');load(4);h('4439e8');jae('explicit.stage')
    h('418b1484 4c89f7 be'+imm(SIZE));j('e8','property');h('4885c0');neg('done')
    h('8b4c2404 89c2 83e21f 88940c00110000 89c2 c1ea06 83e203')
    h('85d2');z('no.bracket')
    h('83fa01');nz('closing');h('48c1e808 25ffff1f00 ffc8');go('canonical')
    L('closing');h('418b048c')
    L('canonical');h('3d2a230000');nz('pack.meta');h('b809300000')
    L('pack.meta');h('c1e218 09d0');go('meta.store')
    L('no.bracket');h('31c0')
    L('meta.store');h('89848c00010000');inc(4);go('properties')
    L('explicit.stage');h('488dbc2400110000 4c89ee 8b1424 488d8c2400150000 4d89e8 4531c9');j('e8','explicit');h('4885c0');neg('done')
    h('488dbc2400150000 4c89ee 8b1424 488d8c2400250000 4d89e8 4531c9');j('e8','weak');h('4885c0');neg('done')
    h('31c9')
    L('init');h('4439e9');jae('roots.init');h('89c8 48c1e004 0fb684040c250000 88840c00650000 c7848c00690000ffffffff c6840c0079000000 ffc1');go('init')
    L('roots.init');put(16,0)
    L('roots');load(16);h('4439e8');jae('finish');h('48c1e004 f684040b25000002');z('root.next')
    h('0fb68c0408250000 894c2424 0fb68c040a250000 83e101 894c2420')
    load(16);h('31c9')
    L('collect');h('89848c007d0000 c7848c008d0000ffffffff ffc1 48c1e004 0fb7840406250000 3dffff0000');nz('collect')
    h('894c2408');put(12,0);put(20,0)
    # BD16: current working type ON; metadata paired bracket kind.
    L('pair.scan');load(20);h('3b442408');jae('resolve.init')
    h('8b8484007d0000 80bc04006500000d');nz('pair.next')
    h('8b848400010000 89c2 c1ea18 83fa01');z('push');h('83fa02');nz('pair.next')
    h('25ffffff00 8b4c240c')
    L('match.search');h('85c9');z('pair.next');h('ffc9 3b84cc009d0000');nz('match.search')
    h('894c240c 8b84cc049d0000 8b542414 899484008d0000');go('pair.next')
    L('push');h('8b4c240c 83f93f');jae('overflow')
    h('25ffffff00 8984cc009d0000 8b442414 8984cc049d0000');inc(12)
    L('pair.next');inc(20);go('pair.scan')
    # Overflow discards ALL pairs in this sequence; mark retained members.
    L('overflow');h('31c9')
    L('overflow.loop');h('3b4c2408');jae('root.next');h('8b848c007d0000 80a40400790000f7 808c040079000008 ffc1');go('overflow.loop')
    # Process pair list in ascending opening sequence position.
    L('resolve.init');put(20,0)
    L('resolve');load(20);h('3b442408');jae('root.next');h('8b8484008d0000 83f8ff');z('resolve.next')
    store(28);load(20);store(24);h('8b8484007d0000');store(48)
    load(28);h('8b8484007d0000');store(52)
    load(48);h('8b4c2434 898c8400690000 808c040079000001')
    load(52);h('8b4c2430 898c8400690000 808c040079000002')
    put(40,0)
    load(24);h('8d4801')
    L('interior');h('3b4c241c');jae('interior.end')
    h('8b848c007d0000 0fb6840400650000');j('e8','strong')
    h('83f8ff');z('interior.next');h('3b442420');z('embed');put(40,1)
    L('interior.next');h('ffc1');go('interior')
    L('interior.end');h('837c242800');z('resolve.next');load(24);h('89c1')
    L('preceding');h('85c9');z('sos');h('ffc9 8b848c007d0000 0fb6840400650000');j('e8','strong');h('83f8ff');z('preceding');go('direction')
    L('sos');load(36);go('direction')
    L('embed');load(32)
    L('direction');store(44)
    h('8b4c2430 88840c00650000 808c0c0079000004 8b4c2434 88840c00650000 808c0c0079000004')
    load(24);j('e8','nsm');load(28);j('e8','nsm')
    L('resolve.next');inc(20);go('resolve')
    L('root.next');inc(16);go('roots')
    # Strong type normalization; preserve ecx loop position.
    L('strong');h('83f801');jbe('strong.ret');h('83f803');z('strong.r');h('83f806');z('strong.r');h('b8ffffffff c3')
    L('strong.r');h('b801000000')
    L('strong.ret');h('c3')
    # Called with eax pair sequence position, rsp locals shifted by 8.
    L('nsm');h('8d4801')
    L('nsm.loop');h('3b4c2410');jae('nsm.ret');h('8b848c087d0000 80bc040811000008');nz('nsm.ret')
    h('8b542434 88940408650000 808c040879000010 ffc1');go('nsm.loop')
    L('nsm.ret');h('c3')
    # Pack output 24 bytes per scalar, keeping previous W record unchanged.
    L('finish');h('4885db');z('count')
    h('31c9')
    L('pack');h('4439e9');jae('copy')
    h('89c8 48c1e004 488d1449 48c1e203') # rdx=24*rcx
    h('488bb40400250000 4889b41400a00000 488bb40408250000 4889b41408a00000')
    h('418b048c 89841410a00000 8b848c00690000 6689841414a00000 0fb6840c00650000 88841416a00000 0fb6840c00790000 88841417a00000 ffc1');go('pack')
    L('copy');h('4c89ff 488db42400a00000 438d4c6d00 fc f348a5')
    L('count');h('4c89e8');go('done')
    L('done');h('4881c400000100 415f 415e 415d 415c 5b c3')
    L('room');h('48c7c0e4ffffff c3')
    L('early');h('48c7c0eaffffff c3')
    for label,p in [('property',R/'r30cq/fixtures/187.bin'),('explicit',R/'r30cr/fixtures/189.bin'),('weak',R/'r30ct/fixtures/193.bin')]:
        L(label);a.b.extend(p.read_bytes())
    return a.finish()
def text_stage():
    a=Image();h,L,j=a.h,a.label,a.rel
    ja=lambda l:j('0f87',l);z=lambda l:j('0f84',l);neg=lambda l:j('0f88',l);go=lambda l:j('e9',l)
    # UTF8,len,asset,mode,out,capacity; decode to scalar array.
    h('4883f902');ja('early');h('53 4154 4155 4156 4157 4881ec20100000 4989fc 4989f5 4989d6 4d89c7 4c89cb')
    h('4989c8 4531c9 b9'+imm(SIZE));j('e8','paragraph');h('4885c0');neg('done');h('89442404 c7042400000000')
    L('loop');h('4d85ed');z('resolve');h('4c89e7 4c89ee');j('e8','decode');h('4885c0');neg('done')
    h('8b0c24 89448c20 ff0424 48c1e820 4901c4 4929c5');go('loop')
    L('resolve');h('488d7c2420 8b3424 4c89f2 8b4c2404 4d89f8 4989d9');j('e8','brackets')
    L('done');h('4881c420100000 415f 415e 415d 415c 5b c3')
    L('early');h('48c7c0eaffffff c3')
    L('paragraph');a.b.extend((R/'r30cq/fixtures/188.bin').read_bytes())
    L('decode');a.b.extend((R/'r30c/fixtures/123.bin').read_bytes())
    L('brackets');a.b.extend(brackets());return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((R/'r30ct/fixtures/bidi-weak.pzc').read_bytes())
    for i,b in ((195,brackets()),(196,text_stage())):
        (out/f'{i}.bin').write_bytes(b);(out/f'{i}.hex').write_text(b.hex()+'\n');tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/'bidi-brackets.pzc').write_bytes(raw);print('catalog',len(raw),sha(raw).hex())
if __name__=='__main__':build(Path(sys.argv[1]))
