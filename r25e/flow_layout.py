"""Direct literal machine-code native workflow and catalog. External fixups/packing only."""
import sys,hashlib
from pathlib import Path
from catalog import R,CAT
from byte_layout import Image,elf,imm,emit
TOOLS={
 'link':('r25b/pz-link2','70b6ac324c2057a17430ffb351045fe6b5599db43c871d5a84387e306b6727cc'),
 'inspect':('r25c/pz-inspect','5510093c581afaa926c399c1266c84af935c7b88a2a8bb7f393c014166e217ae'),
 'patch':('r25d/pz-patch','3c86131dfdb401dfe7bac26a1032554c43071884ea74874bc72187cb805136bc'),
 'receiver':('r24a/pz-decode','0e7a34b1aa907893e64c85e57e0e1ab1960949c92a2cd18bd4720c670c716e9c')}
def tools():
 out={}
 for k,(p,d) in TOOLS.items():
  b=(R.parent/p).read_bytes();assert hashlib.sha256(b).hexdigest()==d;out[k]=b
 return out
IN=0x1000;LAY=0x701000;LINK=0x811000;PATCH=0x921000;RECV=0xa31000;REPORT=0xb42000
def layout():
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);jb=lambda s:j('0f82',s);ja=lambda s:j('0f87',s);jbe=lambda s:j('0f86',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s);neg=lambda s:j('0f88',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 def lea(reg,off):h(reg+imm(off)) # explicit opcode per register, r15 base
 def rip(reg,label):j(reg,label)
 def stage(name,inptr,inlen,outptr,cap,fail):
  rip('488d3d',name);h('be'+imm(len(blobs[name])));h(inptr);h(inlen);h(outptr);h('41b9'+imm(cap));call('stage');h('4885c0');neg(fail)
 blobs=tools()
 # argc; memory map private scratch
 h('fc 48833c2401');nz('usage')
 # require standard descriptors open so memfd cannot collide with 0/1/2
 for fd in range(3):
  h('bf'+imm(fd)+' be01000000');sc(72);h('4885c0');neg('io')
 h('31ff be0000c000 ba03000000 41ba22000000 49c7c0ffffffff 4531c9');sc(9);h('4885c0');neg('io');h('4989c7')
 h('31ff');lea('498db7',IN);h('ba00007000');call('readall');h('4883f8fe');z('bad');h('4885c0');neg('io');h('4883f820');jb('bad');h('498907')
 lea('498d9f',IN);h('813b505a464c');nz('bad');h('817b044f573100');nz('bad')
 h('8b4308 85c0');z('bad');h('83f820');ja('bad');h('41894708')
 h('8b430c 3d00010000');ja('bad');h('6bc018 41894710')
 h('8b4318 3d58000000');jb('bad');h('3d58102000');ja('bad');h('41894718')
 h('8b431c 85c0');z('bad');h('3d00003000');ja('bad');h('41894720')
 # layout header and cursor setup
 lea('498daf',LAY);h('c74500505a4c41 c7450459303200 8b4308 894508 8b430c 89450c 8b4310 894510 8b4314 894514 c7451c00000000')
 # recalc descriptor end and relocation end, verify full fixed header present
 h('8b4308 6bc038 488d440320 418b5710 4801d0 4c29f8 482d'+imm(IN)+' 493b07');ja('bad')
 h('8b4308 6bc038 488d740320 4889f0 418b4f10 4801c8 49894730') # literal cursor
 h('8b4308 c1e004 488d7c0520 418b4f10 f3a4 49897f40') # payload cursor
 h('488d4320 49894728 488d4520 49894738 8b4308 41894770 41c7477400000000')
 L('comp');h('41837f7000');z('components.done')
 h('4d8b6728 4d8b6f38')
 # descriptor: id/version/fs/ms/align/class/hash
 h('418b0424 85c0');z('literal');h('83f801');z('sha');h('83f802');z('writer');go('bad')
 L('sha');rip('488d35','sha256');h('b9'+imm(len(CAT[1])));go('known')
 L('writer');rip('488d35','writer32');h('b9'+imm(len(CAT[2])))
 L('known');h('41837c240401');nz('bad');h('41394c2408');nz('bad');h('41394c240c');nz('bad');h('41837c241400');nz('bad');go('selected')
 L('literal');h('41837c240400');nz('bad');h('418b4c2408 498b7730 488d040e 4c29f8 482d'+imm(IN)+' 493b07');ja('bad');h('488d040e 49894730')
 L('selected');h('418b4774 01c8 3d00001000');ja('bad');h('41894774 4989b798000000 41898fa0000000')
 # Hash selected exact bytes incl zero file length (SHA accepts empty)
 h('4889f7 89ce');lea('498d97',0x78);call('sha256');h('85c0');nz('io')
 lea('498db7',0x78);h('498d7c2418 b920000000 fc f3a6');nz('digest')
 # copy 16-byte descriptors and payload
 h('498d742408 4c89ef b910000000 f3a4 49897f38 498bb798000000 498b7f40 418b8fa0000000 f3a4 49897f40 4983472838 41ff4f70');go('comp')
 L('components.done');h('418b4774 894518 498b4740 4829e8 49894748')
 # trailing patch and transport exactly
 h('498b4730 49894750 418b4f18 4801c8 49894758 418b4f20 4801c8 4c29f8 482d'+imm(IN)+' 493b07');nz('bad')
 stage('link','498d97'+imm(LAY),'418b4f48','4d8d87'+imm(LINK),0x100000,'link.fail');h('49894760')
 stage('inspect','498d97'+imm(LINK),'418b4f60','4d8d87'+imm(REPORT),80,'inspect.fail');h('4883f850');nz('inspect.fail')
 stage('patch','498b5750','418b4f18','4d8d87'+imm(PATCH),0x100000,'patch.fail');h('49894768')
 # patch success implies validated request. Require actual original bytes exactly linked.
 h('498b7750 8b4608 413b4760');nz('patch.fail');h('8b4e10 c1e104 488d740e58 4d8d87'+imm(LINK)+' 4c89c7 89c1 f3a6');nz('patch.fail')
 stage('inspect','498d97'+imm(PATCH),'418b4f68','4d8d87'+imm(REPORT),80,'inspect.fail');h('4883f850');nz('inspect.fail')
 # Receiver writes fixed fresh path in trusted private cwd.
 stage('receiver','498b5758','418b4f20','4531c0',0,'receiver.fail')
 rip('488d3d','received');h('be00000200 31d2');sc(2);h('4885c0');neg('receiver.fail');h('498987a8000000 89c7');lea('498db7',RECV);h('ba01001000');call('readall');h('498987b0000000 418bbfa8000000');sc(3)
 rip('488d3d','received');sc(87);h('4885c0');neg('receiver.fail');h('498b87b0000000 493b4768');nz('receiver.fail')
 lea('498db7',RECV);lea('498dbf',PATCH);h('89c1 f3a6');nz('receiver.fail')
 h('bf01000000');lea('498db7',PATCH);h('418b5768');call('writeall');h('85c0');nz('io');h('31ff');go('exit')
 for name,n in [('usage',1),('bad',2),('io',3),('digest',4),('link.fail',5),('inspect.fail',6),('patch.fail',7),('receiver.fail',8)]:
  L(name);h('bf'+imm(n));go('exit')
 L('exit');sc(60);h('0f0b')
 # readall(fd,ptr,capacity): return length, -1 on error or full (cap includes spare).
 L('readall');h('4989f0 4989d1')
 L('read.loop');h('4885d2');z('read.full');h('31c0 0f05 4883f8fc');z('read.loop');h('4885c0');neg('read.bad');z('read.done');h('4801c6 4829c2');go('read.loop')
 L('read.done');h('4c89c8 4829d0 c3')
 L('read.bad');h('48c7c0ffffffff c3');L('read.full');h('48c7c0feffffff c3')
 L('writeall');h('4885d2');z('write.done')
 L('write.loop');sc(1);h('4883f8fc');z('write.loop');h('4885c0');j('0f8e','write.bad');h('4801c6 4829c2');nz('write.loop')
 L('write.done');h('31c0 c3');L('write.bad');h('b801000000 c3')
 # stage(tool, size, input, length, output, cap): local stack, three CLOEXEC memfds.
 L('stage');h('53 55 4154 4155 4156 4883ec60 48893c24 89742408 4889542410 894c2418 4c89442420 44894c2428 c7442430ffffffff c7442434ffffffff c7442438ffffffff')
 for off in (0x30,0x34,0x38):
  rip('488d3d','memname');h('be03000000');sc(319);h('4885c0');neg('stage.bad');h('894424'+f'{off:02x}')
 # fill executable and input, seal executable, seek input
 h('8b7c2430 488b3424 8b542408');call('writeall');h('85c0');nz('stage.bad')
 h('8b7c2430 be09040000 ba0f000000');sc(72);h('4885c0');neg('stage.bad')
 h('8b7c2434 488b742410 8b542418');call('writeall');h('85c0');nz('stage.bad')
 h('8b7c2434 31f6 31d2');sc(8);h('4885c0');neg('stage.bad')
 sc(57);h('4885c0');neg('stage.bad');z('child');h('8944243c')
 L('wait');h('8b7c243c 488d742440 31d2 4531d2');sc(61);h('4883f8fc');z('wait');h('4885c0');neg('stage.bad');h('837c244000');nz('stage.bad')
 h('48837c242000');z('stage.zero')
 h('8b7c2438 31f6 31d2');sc(8);h('4885c0');neg('stage.bad')
 h('8b7c2438 488b742420 8b542428 ffc2');call('readall');h('4885c0');neg('stage.bad');go('stage.finish')
 L('stage.zero');h('31c0');go('stage.finish')
 L('stage.bad');h('48c7c0ffffffff')
 L('stage.finish');h('4889442448')
 for off in (0x30,0x34,0x38):
  h('8b7c24'+f'{off:02x}'+' 85ff');neg('close'+str(off));sc(3);L('close'+str(off))
 h('488b442448 4883c460 415e 415d 415c 5d 5b c3')
 L('child');h('8b7c2434 31f6');sc(33);h('4885c0');neg('child.bad')
 h('8b7c2438 be01000000');sc(33);h('4885c0');neg('child.bad')
 rip('488d05','memname');h('4889442450 48c744245800000000 48837c242000');nz('child.args')
 go('child.receiver')
 L('child.args');h('488d542450');go('child.exec')
 L('child.receiver');rip('488d05','memname');h('4889442440');rip('488d05','received');h('4889442448 48c744245000000000 488d542440')
 L('child.exec');h('8b7c2430');rip('488d35','empty');h('4531d2 41b800100000');sc(322)
 L('child.bad');h('bf7f000000');sc(60);h('0f0b')
 for name,b in blobs.items():L(name);a.b.extend(b)
 L('memname');a.b.extend(b'pzflow\0');L('received');a.b.extend(b'.pzflow-received\0');L('empty');h('00')
 L('writer32');a.b.extend(CAT[2]);L('sha256');a.b.extend(CAT[1])
 return elf(a.finish())
if __name__=='__main__':emit(sys.argv[1],layout())
