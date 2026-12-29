"""Literal x86-64 isolating run sequence graph and UTF-8 consuming wrapper."""
import hashlib,struct,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r24a'))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN='b4a49576df7646f9fe82d3d3c2e160d9fdbb488235577d15c165bba7aa6da0e0'
SIZE=28384
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from('<8s4I',raw);assert (magic,v,n,res)==(b'PZCAT01\0',1,96,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from('<6I',raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b''.join(b for _,_,b,_,_ in tab)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(tab),len(data),0)+b''.join(struct.pack('<6I',k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def sequences():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);jae=lambda l:j('0f83',l);jbe=lambda l:j('0f86',l);go=lambda l:j('e9',l);neg=lambda l:j('0f88',l)
    def put(off,v):h('c74424'+f'{off:02x}'+imm(v))
    def load(off):h('8b4424'+f'{off:02x}')
    def store(off):h('894424'+f'{off:02x}')
    def inc(off):h('ff4424'+f'{off:02x}')
    # locals: active count 0, stack depth 4, cursor 8, current 12, target 16,
    # root 20, tail 24, sos 28, eos 32, visited 36, current level 40.
    # classes 0x100, verified explicit 0x500, active indices 0x1500,
    # isolate stack 0x2500, matches 0x3500, output 0x4500, active positions 0x6500.
    h('4881fe00040000');ja('early');h('4883fa01');ja('early');h('4d85c9');nz('early')
    h('4885f6');z('input.ok');h('4885ff');z('early');h('488d04b500000000 4801f8');jb('early')
    L('input.ok');h('4981f800040000');ja('early');h('4d85c0');nz('out.present');h('4885c9');nz('early');go('valid')
    L('out.present');h('4885c9');z('early');h('4a8d04c500000000 4801c8');jb('early');h('4939f0');jb('room')
    L('valid');h('53 4154 4155 4156 4157 4881ec00760000 4989fc 4989f5 4989ce 4d89c7 89d3')
    # Recompute explicit records from the original class, reject any semantic mutation.
    h('31c9');L('classes');h('4439e9');jae('recompute');h('410fb6048c 88840c00010000 ffc1');go('classes')
    L('recompute');h('4d85ed');z('verified');h('488dbc2400010000 4c89ee 89da 488d8c2400050000 4d89e8 4531c9');j('e8','explicit');h('4885c0');neg('done')
    h('4d85ed');z('verified');h('4c89e6 488dbc2400050000 4489e9 fc f3a7');nz('bad') # zero-count special below
    L('verified')
    for off in (0,4,8,36):put(off,0)
    h('488dbc2400350000 b900040000 b8ffffffff fc f3ab')
    # Gather retained scalars and pair original isolate initiators/PDIs.
    L('gather');load(8);h('4439e8');jae('links.init');h('418b0c84 89ca c1ea10 81e2ff000000')
    h('48beffffffffffffff01 4889b4c400450000 81faff000000');z('gather.next')
    # initial output = ffff head, ffff next, ff sos/eos, level, 0 flags.
    h('4889d6 48c1e630 48baffffffffffff0000 4809d6 4889b4c400450000')
    h('8b1424 89849400150000 89948400650000 ff0424 89ca 81e2ff000000')
    h('83fa13');jb('gather.next');h('83fa15');ja('gather.pdi')
    h('8b542404 89849400250000 ff442404');go('gather.next')
    L('gather.pdi');h('837c240400');z('gather.next')
    h('ff4c2404 8b542404 8b949400250000 89849400350000')
    L('gather.next');inc(8);go('gather')
    # Links to next retained scalar in same level run, or matching PDI.
    L('links.init');put(8,0)
    L('links');load(8);h('3b0424');jae('roots.init')
    h('8b848400150000');store(12);h('410fb6548402 89542428')
    load(8);h('ffc0 3b0424');jae('link.isolate')
    h('8b848400150000 410fb64c8402 3b4c2428');z('connect')
    L('link.isolate');load(12);h('410fb60484 83f813');jb('link.next');h('83f815');ja('link.next')
    load(12);h('8b848400350000 83f8ff');z('link.next')
    L('connect');store(16);h('3b44240c');jbe('bad')
    h('410fb64c8402 3b4c2428');nz('bad')
    h('6683bcc400450000ff');nz('bad') # incoming must be absent
    h('66c784c400450000feff 8b4c240c 668984cc02450000')
    L('link.next');inc(8);go('links')
    # For each root in logical order, find tail and boundary context.
    L('roots.init');put(8,0)
    L('roots');load(8);h('3b0424');jae('finish');h('8b848400150000 6683bcc400450000ff');nz('root.next')
    store(20);store(24);h('410fb6548402 89542428')
    load(8);h('85c0');z('sos.base');h('ffc8 8b848400150000 410fb6448402');go('sos.max')
    L('sos.base');h('89d8')
    L('sos.max');h('3b442428 0f42442428 83e001');store(28)
    L('tail');load(24);h('0fb784c402450000 3dffff0000');z('tail.done');store(24);go('tail')
    L('tail.done');load(24);h('410fb60c84 83f913');jb('eos.position');h('83f915');jbe('eos.base')
    L('eos.position');h('8b848400650000 ffc0 3b0424');jae('eos.base')
    h('8b848400150000 410fb6448402');go('eos.max')
    L('eos.base');h('89d8')
    L('eos.max');h('3b442428 0f42442428 83e001');store(32)
    load(20);store(12)
    L('assign');load(12);h('8b4c2414 66898cc400450000 8b4c241c 888cc404450000 8b4c2420 888cc405450000')
    h('31c9 3b442414');nz('not.head');h('83c902')
    L('not.head');h('3b442418');nz('not.tail');h('83c904')
    L('not.tail');h('888cc407450000');inc(36)
    h('0fb784c402450000 3dffff0000');z('root.next');store(12);go('assign')
    L('root.next');inc(8);go('roots')
    L('finish');load(36);h('3b0424');nz('bad');h('4d85ff');z('count')
    h('4c89f7 488db42400450000 4489e9 fc f348a5')
    L('count');h('4c89e8');go('done')
    L('bad');h('48c7c0eaffffff')
    L('done');h('4881c400760000 415f 415e 415d 415c 5b c3')
    L('room');h('48c7c0e4ffffff c3')
    L('early');h('48c7c0eaffffff c3')
    L('explicit');a.b.extend((R/'r30cr/fixtures/189.bin').read_bytes())
    return a.finish()
def text_stage():
    a=Image();h,L,j=a.h,a.label,a.rel
    ja=lambda l:j('0f87',l);neg=lambda l:j('0f88',l);go=lambda l:j('e9',l)
    # UTF8,len,asset,mode,out,capacity. Resolve base and explicit records.
    h('4883f902');ja('early');h('53 4154 4155 4156 4157 4881ec20100000 4989fc 4989f5 4989d6 4d89c7 4c89cb 894c2404')
    h('4989c8 4531c9 b9'+imm(SIZE));j('e8','paragraph');h('4885c0');neg('done');h('89442400')
    h('4c89e7 4c89ee 4c89f2 8b4c2404 4c8d442420 41b900040000');j('e8','text');h('4885c0');neg('done')
    h('488d7c2420 4889c6 8b1424 4c89f9 4989d8 4531c9');j('e8','sequences')
    L('done');h('4881c420100000 415f 415e 415d 415c 5b c3')
    L('early');h('48c7c0eaffffff c3')
    L('paragraph');a.b.extend((R/'r30cq/fixtures/188.bin').read_bytes())
    L('text');a.b.extend((R/'r30cr/fixtures/190.bin').read_bytes())
    L('sequences');a.b.extend(sequences());return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((R/'r30cr/fixtures/bidi-explicit.pzc').read_bytes())
    for i,b in ((191,sequences()),(192,text_stage())):
        (out/f'{i}.bin').write_bytes(b);(out/f'{i}.hex').write_text(b.hex()+'\n');tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/'bidi-sequences.pzc').write_bytes(raw);print('catalog',len(raw),sha(raw).hex())
if __name__=='__main__':build(Path(sys.argv[1]))
