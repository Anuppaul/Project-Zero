"""Literal native state machine for reusable GUI controls."""
import hashlib,struct,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r24a'))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN='c6bb1ce65e17bb3d59481c6a63f2df561183d519b45ceae79d7bf17f0caf8d85'
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from('<8s4I',raw);assert (magic,v,n,res)==(b'PZCAT01\0',1,114,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from('<6I',raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b''.join(b for _,_,b,_,_ in tab)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(tab),len(data),0)+b''.join(struct.pack('<6I',k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def state():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);jae=lambda l:j('0f83',l);jbe=lambda l:j('0f86',l);go=lambda l:j('e9',l)
    def call(l):j('e8',l)
    def put(o,v):h('c74424'+f'{o:02x}'+imm(v))
    def load(o):h('8b4424'+f'{o:02x}')
    def store(o):h('894424'+f'{o:02x}')
    # records,count,event,out,capacity. 32 bytes each; event 12 bytes.
    # locals focus=0,capture=4,action=8,type=12,a=16,b=20,index=24,target=28.
    h('4883fe40');ja('early');h('4983f840');ja('early');h('4885d2');z('early');h('4889d0 4883c00c');jb('early')
    h('4885f6');z('input.ok');h('4885ff');z('early');h('4889f0 48c1e005 4801f8');jb('early')
    L('input.ok');h('4d85c0');nz('out.present');h('4885c9');nz('early');go('prologue')
    L('out.present');h('4885c9');z('early');h('4c89c0 48c1e005 4801c8');jb('early');h('4939f0');jb('room')
    L('prologue');h('53 4154 4155 4156 4157 4881ec00090000 4989f5 4989ce 4989d7 4c8da42400010000')
    # snapshot input/event before writes; stable caller spans.
    h('4889fe 4c89e7 4c89e9 48c1e102 f348a5 418b07 8944240c 418b4704 89442410 418b4708 89442414')
    put(0,-1);put(4,-1);put(8,0);put(24,0)
    # record validation
    L('validate');load(24);h('4439e8');jae('event.validate');call('ptr')
    h('41833a07');ja('bad');h('418b4204 a9f8ffffff');nz('bad')
    # geometry x,y <1024; w,h positive and fit; all u32.
    for xy,wh in ((8,16),(12,20)):
        h('418b42'+f'{xy:02x}'+' 3dff030000');ja('bad')
        h('418b4a'+f'{wh:02x}'+' 85c9');z('bad');h('81f900040000');ja('bad');h('01c8 3d00040000');ja('bad')
    # kinds 1..5 interactive; other kinds cannot focus/capture.
    h('418b02 83f801');jb('passive');h('83f805');ja('passive')
    h('41f6420401');z('enabled')
    L('passive');h('41f6420406');nz('bad');go('value')
    L('enabled');h('41f6420402');z('capture.check');h('837c2400ff');nz('bad');load(24);store(0)
    L('capture.check');h('41f6420404');z('value');h('837c2404ff');nz('bad');h('41f6420402');z('bad');load(24);store(4)
    L('value');h('418b02 83f802');jb('zero.value');h('83f804');jbe('bool.value');h('83f806');jbe('range.value');go('zero.value')
    L('bool.value');h('41837a1801');ja('bad');h('83f803');z('radio.value');h('41837a1c00');nz('bad');go('validate.next')
    L('radio.value');h('41837a1c00');z('bad');h('41837a1800');z('validate.next')
    # enforce at most one selected radio per group, including disabled.
    h('418b5a1c 31c9')
    L('radio.scan');h('3b4c2418');jae('validate.next');h('89c8');call('ptr');h('41833a03');nz('radio.next');h('41395a1c');nz('radio.next');h('41837a1801');z('bad')
    L('radio.next');h('ffc1');go('radio.scan')
    L('range.value');h('418b421c 85c0');z('bad');h('41394218');ja('bad');go('validate.next')
    L('zero.value');h('41837a1800');nz('bad');h('41837a1c00');nz('bad')
    L('validate.next');h('ff442418');go('validate')
    L('event.validate');load(12);h('83f805');ja('bad');h('83f804');z('key.validate');h('83f805');z('zero.event');h('85c0');z('zero.event')
    h('817c2410ffff0000');ja('bad');h('817c2414ffff0000');ja('bad');go('dispatch')
    L('key.validate');h('837c241001');jb('bad');h('837c241008');ja('bad');h('837c241400');nz('bad');go('dispatch')
    L('zero.event');h('837c241000');nz('bad');h('837c241400');nz('bad')
    L('dispatch');load(12);h('85c0');z('finish');h('83f801');z('down');h('83f802');z('up');h('83f803');z('move');h('83f804');z('key')
    # cancel capture
    L('cancel');load(4);h('83f8ff');z('finish');call('ptr');h('41836204fb');go('finish')
    L('down');h('837c2404ff');nz('finish');call('hit');store(28);call('focus');load(28);h('83f8ff');z('finish');call('ptr');h('41834a0404');store(4);go('slider.only')
    L('move');load(4);h('83f8ff');z('finish');store(28)
    L('slider.only');call('ptr');h('41833a05');nz('finish');call('slide');go('finish')
    L('up');load(4);h('83f8ff');z('finish');store(28);call('ptr');h('41836204fb 41833a05');z('slide.up');call('hit');h('3b44241c');nz('finish');call('activate');go('finish')
    L('slide.up');call('slide');go('finish')
    # key ignored while captured; tab/backtab wrap.
    L('key');h('837c2404ff');nz('finish');load(16);h('83f802');jbe('tab')
    load(0);h('83f8ff');z('finish');store(28);call('ptr');h('837c241004');jbe('key.activate');h('41833a05');nz('finish')
    h('418b4218 837c241005');z('left');h('837c241006');z('right');h('837c241007');z('home')
    h('418b421c');go('key.set')
    L('left');h('85c0');z('finish');h('ffc8');go('key.set')
    L('right');h('413b421c');jae('finish');h('ffc0');go('key.set')
    L('home');h('31c0')
    L('key.set');call('set.value');go('finish')
    L('key.activate');h('41833a05');z('finish');load(28);call('activate');go('finish')
    L('tab');h('4585ed');z('finish');load(0);h('89c3 31c9 837c241001');z('tab.forward');h('83fbff');nz('tab.back');h('4489eb')
    L('tab.back');h('ffcb 83fbff');nz('tab.test');h('4489eb ffcb');go('tab.test')
    L('tab.forward');h('ffc3 4439eb');jb('tab.test');h('31db')
    L('tab.test');h('89d8');call('ptr');h('41833a01');jb('tab.next');h('41833a05');ja('tab.next');h('41f6420401');z('tab.found')
    L('tab.next');h('ffc1 4439e9');jae('finish');h('837c241001');z('tab.forward');go('tab.back')
    L('tab.found');h('89d8');call('focus');go('finish')
    L('finish');h('4d85f6');z('result');h('4c89f7 4c89e6 4c89e9 48c1e102 f348a5')
    L('result');load(8);go('done')
    L('bad');h('48c7c0eaffffff')
    L('done');h('4881c400090000 415f 415e 415d 415c 5b c3')
    L('room');h('48c7c0e4ffffff c3');L('early');h('48c7c0eaffffff c3')
    # helpers access locals at rsp+8. ptr preserves eax, ecx, edx, ebx.
    L('ptr');h('4189c2 49c1e205 4d01e2 c3')
    # hit helper inline ptr arithmetic; type interactive incl disabled; disabled occludes.
    L('hit');h('4489e8')
    L('hit.loop');h('85c0');z('hit.none');h('ffc8 4189c2 49c1e205 4d01e2 41833a01');jb('hit.loop');h('41833a05');ja('hit.loop')
    h('8b4c2418 412b4a08');jb('hit.loop');h('413b4a10');jae('hit.loop');h('8b4c241c 412b4a0c');jb('hit.loop');h('413b4a14');jae('hit.loop');h('41f6420401');nz('hit.none');h('c3')
    L('hit.none');h('b8ffffffff c3')
    # focus helper takes eax; preserve selection across old pointer calculation.
    L('focus');h('89c2 8b442408 83f8ff');z('focus.set');h('4189c2 49c1e205 4d01e2 41836204fd')
    L('focus.set');h('89542408 89d0 83f8ff');z('focus.ret');h('4189c2 49c1e205 4d01e2 41834a0402')
    L('focus.ret');h('c3')
    # Slider is continuous, exact floor interpolation across w-1.
    L('slide');h('8b442418 412b4208');jb('slide.zero');h('418b4a10 ffc9');z('slide.zero');h('39c8');jbe('slide.scale');h('89c8')
    L('slide.scale');h('418b521c 48f7e2 48f7f1');go('set.value')
    L('slide.zero');h('31c0')
    L('set.value');h('41394218');z('helper.ret');h('41894218 8b442424 ffc0 0d00000200 89442410')
    L('helper.ret');h('c3')
    # activation: button action, checkbox/toggle flip, radio select group.
    L('activate');h('4189c2 49c1e205 4d01e2 41833a01');z('button.action')
    h('41833a03');z('radio.action');h('418b4218 83f001');go('set.value')
    L('button.action');h('ffc0 0d00000100 89442410 c3')
    L('radio.action');h('41837a1801');z('helper.ret');h('418b5a1c 31c9')
    L('radio.clear');h('4439e9');jae('radio.set');h('4189ca 49c1e205 4d01e2 41833a03');nz('radio.clear.next');h('41395a1c');nz('radio.clear.next');h('41c7421800000000')
    L('radio.clear.next');h('ffc1');go('radio.clear')
    L('radio.set');h('8b442424 4189c2 49c1e205 4d01e2 b801000000');go('set.value')
    return a.finish()
def painter():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);ja=lambda l:j('0f87',l);jb=lambda l:j('0f82',l);jae=lambda l:j('0f83',l);jbe=lambda l:j('0f86',l);go=lambda l:j('e9',l);neg=lambda l:j('0f88',l)
    def put(o,v):h('c78424'+imm(o)+imm(v))
    def load(o):h('8b8424'+imm(o))
    def store(o):h('898424'+imm(o))
    def call(l):j('e8',l)
    # pixels,count,records,widget_count,W,H
    h('4983f801');jb('early');h('4981f800040000');ja('early');h('4983f901');jb('early');h('4981f900040000');ja('early')
    h('4c89c0 490fafc1 4839f0');nz('early');h('4885ff');z('early');h('488d04b500000000 4801f8');jb('early')
    h('4883f940');ja('early')
    h('53 4154 4155 4156 4157 4881ec000b0000 4989fc 4989f5 4989cf 4489442400 44894c2404 4c8db42400020000')
    # snapshot+validate all records via existing state routine and zero event
    h('4889d7 4889ce');j('488d15','zero');h('4c89f1 41b840000000');call('state');h('4885c0');neg('done')
    # preflight complete canvas containment for every record before first paint.
    h('31c9')
    L('check');h('4439f9');jae('init');h('89c8 c1e005 498d1c06 8b4308 034310 3b0424');ja('bad');h('8b430c 034314 3b442404');ja('bad');h('ffc1');go('check')
    L('init');put(8,0);put(0x124,256);put(0x128,0);put(0x12c,2)
    L('loop');load(8);h('4439f8');jae('ok');h('c1e005 498d1c06 833b00');z('next')
    # Base geometry copied to rect descriptor.
    load(0);store(0x100);load(4);store(0x104);h('488b4308 4889842408010000 488b4310 4889842410010000')
    # base color: passive card, rails, buttons, bool states, disabled/focused/captured
    h('b8f6eee600')
    h('833b07');z('card');h('833b05');jae('rail')
    h('b8f3e8da00 837b1800');z('focus.color');h('b8ad75a000');go('focus.color')
    L('card');h('b8f7faff00');go('base.color')
    L('rail');h('b8e2d8d000');go('base.color')
    L('focus.color');h('f6430402');z('capture.color');h('b8b8a0e000')
    L('capture.color');h('f6430404');z('base.color');h('b888629800')
    L('base.color');h('f6430401');z('base.set');h('b8c8c8c800')
    L('base.set');store(0x11c);store(0x120);call('round')
    # range fills; scale full width; slider/progress both exact proportional fill.
    h('833b05');jb('boolean');h('833b06');ja('next')
    h('8b4310 8b4b18 480fafc1 31d2 8b4b1c 48f7f1 85c0');z('next');store(0x110)
    h('b8aa77b800 f6430401');z('fill.color');h('b8a8a8a800')
    L('fill.color');store(0x11c);store(0x120);call('round');go('next')
    # bool mark / toggle thumb; for small controls only base; square inset.
    L('boolean');h('833b02');jb('next');h('833b04');ja('next')
    h('8b4310 3b4314');jbe('size');h('8b4314')
    L('size');h('83f804');jb('next');h('d1e8 8944240c 833b04');z('toggle')
    h('837b1800');z('next');h('8b4b10 29c1 d1e9 034b08 898c2408010000');go('mark.y')
    L('toggle');h('8b4b10 29c1 837b1800');z('toggle.left');h('ffc9');go('toggle.x')
    L('toggle.left');h('b901000000')
    L('toggle.x');h('034b08 898c2408010000')
    L('mark.y');h('8b4b14 29c1 d1e9 034b0c 898c240c010000');load(12);store(0x110);store(0x114)
    h('b8ffffff00 f6430401');z('mark.color');h('b8eeeeee00')
    L('mark.color');store(0x11c);store(0x120);call('round')
    L('next');h('ff442408');go('loop')
    L('ok');h('4c89f8');go('done')
    L('bad');h('48c7c0eaffffff')
    L('done');h('4881c4000b0000 415f 415e 415d 415c 5b c3')
    L('early');h('48c7c0eaffffff c3')
    # private helper: radius min(w,h)/4, radio/toggle radius min/2
    L('round');h('4883ec08 8b8424'+imm(0x120)+' 3b8424'+imm(0x124));jbe('radius.min');h('8b8424'+imm(0x124))
    L('radius.min');h('d1e8 833b03');z('radius.set');h('833b04');z('radius.set');h('d1e8')
    L('radius.set');h('898424'+imm(0x128)+' 4c89e7 4c89ee 488d9424'+imm(0x110));call('raster');h('4883c408 c3')
    L('zero');a.b.extend(bytes(12))
    L('state');a.b.extend(state())
    L('raster');a.b.extend((R/'r30a/fixtures/118.bin').read_bytes());return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((R/'r30cy/fixtures/arabic-shape.pzc').read_bytes())
    for i,b in ((209,state()),(210,painter())):
        (out/f'{i}.bin').write_bytes(b);(out/f'{i}.hex').write_text(b.hex()+'\n');tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/'widget-state.pzc').write_bytes(raw);print('catalog',len(raw),sha(raw).hex())
if __name__=='__main__':build(Path(sys.argv[1]))
