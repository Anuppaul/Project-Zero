"""Native literal x86-64 bytes; external fixed ELF packing and relative fixups."""
import sys,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image,elf,imm,emit
def layout():
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);jb=lambda s:j('0f82',s);ja=lambda s:j('0f87',s);jae=lambda s:j('0f83',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 # stack: input end, evidence base, count, diagnostic index, header size, prev source end.
 h('48833c2401');nz('usage')
 h('4883ec40 31ff be00401000 ba03000000 41ba22000000 49c7c0ffffffff 4531c9');sc(9);h('4885c0');j('0f88','io')
 h('4989c4 4c8da800000000 4d8dbc2400301000 4989c6 4d8d9c2401201000')
 # r11 syscall-clobbered: use stack end bound
 h('4c891c24 c7442414ffffffff') # bound and initial diagnostic index
 L('read');h('488b1424 4c29f2');z('input.bad');h('31ff 4c89f6');sc(0);h('4883f8fc');z('read');h('4885c0');j('0f88','io');z('read.done');h('4901c6');go('read')
 L('read.done');h('4d29e6 49c7c500000000 4d89e5 c744241000000000')
 h('4983fe08');jb('input.bad');h('41813c24505a494e');nz('raw')
 h('41817c240453303100');nz('input.bad');h('4983fe10');jb('input.bad')
 h('418b442408 3d00001000');ja('input.bad');h('418b54240c 85d2');z('input.bad');h('81fa00010000');ja('input.bad')
 h('89c1 89d3 c1e304 8d5c1910') # total = size + count*16 +16
 h('4c39f3');nz('input.bad');h('4983c510 4189c6 89542410 498d440500 4889442408');go('size')
 L('raw');h('4981fe00001000');ja('input.bad')
 L('size');h('4983fe40');jb('header.bad')
 # common ELF header compare prefix24, middle24, last6 (phnum ignored)
 h('4c89ef');j('488d35','header');h('b918000000 fc f3a6');nz('header.bad')
 h('498d7d20');j('488d35','header.middle');h('b918000000 f3a6');nz('header.bad')
 h('6641837d3a00');nz('header.bad');h('41837d3c00');nz('header.bad')
 h('410fb74538 83f802');z('v1');h('83f804');nz('header.bad')
 h('41b802000000 c744241820010000');go('profile')
 L('v1');h('41b801000000 c7442418b0000000')
 L('profile');h('8b442418 4939c6');jb('header.bad')
 # stack PH exact template at header end-56.
 h('498d7c05c8');j('488d35','stack.ph');h('b938000000 f3a6');nz('header.bad')
 # Set report fields; report zeroed mapping.
 h('4589470c 45897710 8b442410 41894718 41c7471cffffffff')
 # segment loop r10d index, rbx ph pointer, ebp previous file end.
 h('498d5d40 4531d2 31ed')
 L('segment');h('4489542414 833b00');nz('load')
 h('4585d2');z('segment.bad')
 h('4889df 31c0 b938000000 f3ae');nz('segment.bad');go('segment.next')
 L('load');h('833b01');nz('segment.bad')
 # expected flags.
 h('4183fa00');z('rx');h('4183fa01');z('r')
 h('837b0406');nz('segment.bad');go('offset')
 L('rx');h('837b0405');nz('segment.bad');go('offset')
 L('r');h('837b0404');nz('segment.bad')
 L('offset');h('8d85ff0f0000 2500f0ffff 48394308');nz('segment.bad')
 # r11d offset, canonical vaddr/phys and align.
 h('4189c3 0500004000 48394310');nz('segment.bad');h('48394318');nz('segment.bad');h('48817b3000100000');nz('segment.bad')
 # fs and ms bounded, ms positive, fs<=ms; RX/R equal.
 h('488b4320 488b5328 4885d2');z('segment.bad');h('4839d0');ja('segment.bad')
 h('4881fa00001000');ja('segment.bad')
 h('4183fa02');z('bss.ok');h('4839d0');nz('segment.bad')
 L('bss.ok');h('4a8d0c1a 4881f900001000');ja('segment.bad')
 h('4a8d0c18 4c39f1');ja('segment.bad')
 # RX must contain at least one byte beyond header.
 h('4585d2');nz('padding');h('3b442418');j('0f86','segment.bad')
 L('padding')
 # all bytes between previous file end and this segment start zero.
 h('4489d9 29e9');z('padding.done');h('498d7c2d00 50 31c0 f3ae 58');nz('segment.bad');L('padding.done')
 # report slot = base+32+index*16, update previous file end.
 h('4489d1 c1e104 498d4c0f20 448919 894104 895108 8b5304 89510c 428d2c18')
 L('segment.next');h('4883c338 41ffc2 4183f801');z('segments.done');h('4183fa03');jb('segment')
 L('segments.done');h('4c39f5');nz('segment.bad')
 # entry offset relative base, strict RX file region.
 h('498b4518 482d00004000');jb('entry.bad');h('8b4c2418 4839c8');jb('entry.bad');h('418b4f24 4839c8');jae('entry.bad')
 h('41894714 c744241c00000000 4531d2')
 L('evidence');h('443b542410');jae('ok')
 h('4489542414 488b5c2408 4489d0 c1e004 4801c3 837b0c00');nz('reloc.bad')
 h('8b4308 83f801');z('width4');h('83f802');nz('reloc.bad');h('41bb08000000');go('width.done')
 L('width4');h('41bb04000000')
 L('width.done');h('8b03 3b44241c');jb('reloc.bad');h('3b442418');jb('reloc.bad');h('3d00001000');jae('reloc.bad')
 h('428d0418 8944241c 3d00001000');ja('reloc.bad')
 # find source field wholly inside backed segment, target inside mem.
 h('8b03 428d1418 498d7720 31c9')
 L('source.find');h('837e0800');z('source.next');h('3b06');jb('source.next');h('8b7e04 033e 39fa');j('0f86','source.ok')
 L('source.next');h('4883c610 ffc1 83f903');jb('source.find');go('reloc.bad')
 L('source.ok');h('8b5304 3b542418');jb('reloc.bad');h('81fa00001000');jae('reloc.bad');h('498d7720 31c9')
 L('target.find');h('837e0800');z('target.next');h('3b16');jb('target.next');h('8b7e08 033e 39fa');jb('target.ok')
 L('target.next');h('4883c610 ffc1 83f903');jb('target.find');go('reloc.bad')
 L('target.ok');h('4183fb04');nz('abs');h('29c2 83ea04 4139540500');nz('reloc.bad');go('evidence.next')
 L('abs');h('81c200004000 4939540500');nz('reloc.bad')
 L('evidence.next');h('41ffc2');go('evidence')
 L('ok');h('31db');go('report')
 L('input.bad');h('bb02000000');go('error.global')
 L('header.bad');h('bb04000000');go('error.global')
 L('segment.bad');h('bb05000000');go('error.index')
 L('entry.bad');h('bb06000000');go('error.global')
 L('reloc.bad');h('bb07000000');go('error.index')
 L('error.global');h('c7442414ffffffff')
 L('error.index');h('4c89ff 31c0 b950000000 f3aa 41895f08 8b442414 4189471c')
 L('report');h('41c707505a494e 41c7470453503031 4d89fd 41be50000000')
 L('write');h('4d85f6');z('report.done');h('bf01000000 4c89ee 4c89f2');sc(1);h('4883f8fc');z('write');h('4885c0');j('0f8e','io');h('4901c5 4929c6');go('write')
 L('report.done');h('89df');go('exit')
 L('usage');h('bf01000000');go('exit')
 L('io');h('bf03000000')
 L('exit');sc(60);h('0f0b')
 template=elf(b'');L('header');a.b.extend(template[:24]);L('header.middle');a.b.extend(template[32:56]);L('stack.ph');a.b.extend(template[120:176])
 return elf(a.finish())
if __name__=='__main__':emit(sys.argv[1],layout())
