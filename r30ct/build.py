"""Literal x86-64 W1-W7 weak-type resolution; external byte packing only."""
import hashlib,struct,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r24a'))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN='06f8c3cb0a7a4af099cb35eef8f806c6dec6b2d565d26f1f7c0d84a8e2792890'
SIZE=28384
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from('<8s4I',raw);assert (magic,v,n,res)==(b'PZCAT01\0',1,98,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from('<6I',raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b''.join(b for _,_,b,_,_ in tab)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(tab),len(data),0)+b''.join(struct.pack('<6I',k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def weak():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);jae=lambda l:j('0f83',l);jbe=lambda l:j('0f86',l);go=lambda l:j('e9',l);neg=lambda l:j('0f88',l)
    # locals cursor=0, root sos=4; graph 0x100, sequence indices 0x2100,
    # type bytes 0x3100, staged 16-byte records 0x3500..0x7500.
    # input explicit records,count,base,out,cap,reserved
    h('4881fe00040000');ja('early');h('4883fa01');ja('early');h('4d85c9');nz('early')
    h('4885f6');z('input.ok');h('4885ff');z('early');h('488d04b500000000 4801f8');jb('early')
    L('input.ok');h('4981f800040000');ja('early');h('4d85c0');nz('out.present');h('4885c9');nz('early');go('valid')
    L('out.present');h('4885c9');z('early');h('4c89c0 48c1e004 4801c8');jb('early');h('4939f0');jb('room')
    L('valid');h('53 4154 4155 4156 4157 4881ec00760000 4989fc 4989f5 4989ce 4d89c7 89d3')
    h('4d85ed');z('count')
    h('4c89e7 4c89ee 89da 488d8c2400010000 4d89e8 4531c9');j('e8','sequences');h('4885c0');neg('done')
    # Copy explicit and graph records; weak type initially 255 for removed.
    h('31c9')
    L('init');h('4439e9');jae('roots.init')
    h('89c8 48c1e004 418b148c 89940400350000 488b94cc00010000 4889940404350000 c784040c350000ff000000 ffc1');go('init')
    L('roots.init');h('c7042400000000')
    L('roots');h('8b0424 4439e8');jae('finish');h('f684c40701000002');z('root.next')
    h('0fb68cc404010000 894c2404 4531c0')
    L('collect');h('4289848400210000 410fb64c8401 42888c0400310000 41ffc0 0fb784c402010000 3dffff0000');nz('collect')
    # W1: previous resulting type, with isolate/PDI reset for NSM.
    h('31c9 8b542404')
    L('w1');h('4439c1');jae('w23.init');h('0fb6840c00310000 83f808');nz('w1.save')
    h('89d0 83f813');jb('w1.store');h('b80d000000')
    L('w1.store');h('88840c00310000')
    L('w1.save');h('89c2 ffc1');go('w1')
    # W2 and W3 in one pass: retain pre-W3 last strong for subsequent ENs.
    L('w23.init');h('31c9 8b542404')
    L('w23');h('4439c1');jae('w4.init');h('0fb6840c00310000 83f802');ja('w2.en')
    h('89c2 83f802');nz('w23.next');h('b001');go('w23.store')
    L('w2.en');h('83f803');nz('w23.next');h('83fa02');nz('w23.next');h('b006')
    L('w23.store');h('88840c00310000')
    L('w23.next');h('ffc1');go('w23')
    # W4: a single separator flanked by the same number type.
    L('w4.init');h('b901000000')
    L('w4');h('8d4101 4439c0');jae('w5.init')
    h('0fb6840c00310000 83f804');z('w4.check');h('83f807');nz('w4.next')
    L('w4.check');h('0fb6940cff300000 3a940c01310000');nz('w4.next');h('83fa03');z('w4.store');h('83fa06');nz('w4.next');h('83f807');nz('w4.next')
    L('w4.store');h('88940c00310000')
    L('w4.next');h('ffc1');go('w4')
    # W5: forward then backward propagation from EN across each ET run.
    L('w5.init');h('31c9 ba0d000000')
    L('w5.fwd');h('4439c1');jae('w5.rev.init');h('0fb6840c00310000 83f805');nz('w5.fwd.next');h('83fa03');nz('w5.fwd.next');h('b003 88840c00310000')
    L('w5.fwd.next');h('89c2 ffc1');go('w5.fwd')
    L('w5.rev.init');h('4489c1 ba0d000000')
    L('w5.rev');h('85c9');z('w67.init');h('ffc9 0fb6840c00310000 83f805');nz('w5.rev.next');h('83fa03');nz('w5.rev.next');h('b003 88840c00310000')
    L('w5.rev.next');h('89c2');go('w5.rev')
    # W6 and W7: remaining ES/ET/CS become ON; track L/R for EN.
    L('w67.init');h('31c9 8b542404')
    L('w67');h('4439c1');jae('write.init');h('0fb6840c00310000 83f801');ja('w6')
    h('89c2');go('w67.next')
    L('w6');h('83f804');z('w6.on');h('83f805');z('w6.on');h('83f807');nz('w7')
    L('w6.on');h('b00d');go('w67.store')
    L('w7');h('83f803');nz('w67.next');h('85d2');nz('w67.next');h('31c0')
    L('w67.store');h('88840c00310000')
    L('w67.next');h('ffc1');go('w67')
    # Store weak types back to their original scalar records.
    L('write.init');h('31c9')
    L('write');h('4439c1');jae('root.next');h('8b848c00210000 48c1e004 0fb6940c00310000 8894040c350000 ffc1');go('write')
    L('root.next');h('ff0424');go('roots')
    L('finish');h('4d85ff');z('count');h('4c89f7 488db42400350000 428d0c6d00000000 fc f348a5')
    L('count');h('4c89e8');go('done')
    L('done');h('4881c400760000 415f 415e 415d 415c 5b c3')
    L('room');h('48c7c0e4ffffff c3')
    L('early');h('48c7c0eaffffff c3')
    L('sequences');a.b.extend((R/'r30cs/fixtures/191.bin').read_bytes());return a.finish()
def text_stage():
    a=Image();h,L,j=a.h,a.label,a.rel
    ja=lambda l:j('0f87',l);neg=lambda l:j('0f88',l);go=lambda l:j('e9',l)
    h('4883f902');ja('early');h('53 4154 4155 4156 4157 4881ec20100000 4989fc 4989f5 4989d6 4d89c7 4c89cb 894c2404')
    h('4989c8 4531c9 b9'+imm(SIZE));j('e8','paragraph');h('4885c0');neg('done');h('89442400')
    h('4c89e7 4c89ee 4c89f2 8b4c2404 4c8d442420 41b900040000');j('e8','text');h('4885c0');neg('done')
    h('488d7c2420 4889c6 8b1424 4c89f9 4989d8 4531c9');j('e8','weak')
    L('done');h('4881c420100000 415f 415e 415d 415c 5b c3')
    L('early');h('48c7c0eaffffff c3')
    L('paragraph');a.b.extend((R/'r30cq/fixtures/188.bin').read_bytes())
    L('text');a.b.extend((R/'r30cr/fixtures/190.bin').read_bytes())
    L('weak');a.b.extend(weak());return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((R/'r30cs/fixtures/bidi-sequences.pzc').read_bytes())
    for i,b in ((193,weak()),(194,text_stage())):
        (out/f'{i}.bin').write_bytes(b);(out/f'{i}.hex').write_text(b.hex()+'\n');tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/'bidi-weak.pzc').write_bytes(raw);print('catalog',len(raw),sha(raw).hex())
if __name__=='__main__':build(Path(sys.argv[1]))
