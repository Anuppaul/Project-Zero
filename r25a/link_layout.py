"""Direct x86-64 bytes for native PZLAY01 layout receiver. External fixups only for tool itself."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image,elf,imm,emit
def layout():
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);jb=lambda s:j('0f82',s);ja=lambda s:j('0f87',s);go=lambda s:j('e9',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 h('48833c2401');nz('usage')
 # input 0x110000 bytes, output 1 MiB, metadata after output. Anonymous RW never executed.
 h('31ff be00002200 ba03000000 41ba22000000 49c7c0ffffffff 4531c9');sc(9);h('4885c0');j('0f88','io')
 h('4989c4 4c8da800001100 4989c6 4d8dbc2401201000')
 L('read');h('4c89fa 4c29f2');z('bad');h('31ff 4c89f6');sc(0);h('4883f8fc');z('read');h('4885c0');j('0f88','io');z('read.done');h('4901c6');go('read')
 L('read.done');h('4c89f0 4c29e0 4883f820');jb('bad')
 h('41813c24505a4c41');nz('bad');h('41817c240459303100');nz('bad')
 h('41837c241c00');nz('bad');h('418b442408 85c0');z('bad');h('83f820');ja('bad')
 h('418b54240c 81fa00010000');ja('bad');h('448d04c520000000 6bd218 4101d0')
 h('418b442418 85c0');z('bad');h('3d00001000');ja('bad');h('4401c0 4c89f2 4c29e2 4839c2');nz('bad')
 # Header template first, retain payload pointer in rsi and input end r8.
 h('4b8d3404 56 4c89ef');j('488d35','header');h('b9b0000000 fc f3a4 5e')
 h('4d89f0 498d6d00 4881c500001000 4989ef 4d8d742420 41b9b0000000 458b542408')
 L('component')
 h('418b4604 85c0');z('bad');h('3d00100000');ja('bad');h('8d50ff 85d0');nz('bad')
 h('4101d1 f7d2 4121d1 418b0e 85c9');z('bad');h('81f900001000');ja('bad')
 h('418d0409') # eax = r9 + rcx via explicit SIB
 # EAX end, bound; verify payload extent
 h('3d00001000');ja('bad');h('488d140e 4c39c2');ja('bad')
 h('45890f 41894f04 4b8d7c0d00 f3a4 4189c1 4983c608 4983c708 41ffca');nz('component')
 h('4c39c6');nz('bad')
 # entry comp and offset.
 h('418b442410 413b442408');j('0f83','bad');h('418b542414 3b54c504');j('0f83','bad');h('0354c500 81c200004000 49895518')
 h('4d894d60 4d894d68 458b7c240c 31db')
 L('reloc');h('4585ff');z('output')
 h('41837e1400');nz('bad');h('418b4610 83f801');z('rel32.width');h('83f802');nz('bad');h('41ba08000000');go('width.done')
 L('rel32.width');h('41ba04000000')
 L('width.done');h('418b06 413b442408');j('0f83','bad')
 h('8b54c504 4439d2');jb('bad');h('4429d2 418b4e04 39d1');ja('bad')
 h('034cc500 4189cb 4139db');jb('bad');h('438d1c13')
 h('418b4608 413b442408');j('0f83','bad');h('418b560c 3b54c504');j('0f83','bad');h('0354c500')
 h('4183fa04');nz('abs')
 h('43837c1d0000');nz('bad');h('4429da 83ea04 4389541d00');go('next')
 L('abs');h('4b837c1d0000');nz('bad');h('81c200004000 4b89541d00')
 L('next');h('4983c618 41ffcf');go('reloc')
 L('output');h('4d89ee 4589cf')
 L('write');h('4d85ff');z('ok');h('bf01000000 4c89f6 4c89fa');sc(1);h('4883f8fc');z('write');h('4885c0');j('0f8e','io');h('4901c6 4929c7');go('write')
 L('ok');h('31ff');go('exit')
 L('usage');h('bf01000000');go('exit')
 L('bad');h('bf02000000');go('exit')
 L('io');h('bf03000000')
 L('exit');sc(60);h('0f0b')
 L('header');a.b.extend(elf(b''))
 return elf(a.finish())
if __name__=='__main__':emit(sys.argv[1],layout())
