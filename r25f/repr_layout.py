"""Native x86-64 direct literal byte authoring; explicit fixups and ELF packing only."""
import sys
from dictionary import R,FORMS,table
sys.path.insert(0,str(R.parent/'r25d'))
from patch_layout import crypto
from byte_layout import Image,elf,imm,emit
IN=0x1000;OUT=0x402000;MAX=0x100000;WIRE=4*MAX+48
def layout():
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);jb=lambda s:j('0f82',s);ja=lambda s:j('0f87',s);jbe=lambda s:j('0f86',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s);neg=lambda s:j('0f88',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 def lea(op,o):h(op+imm(o))
 # argv exactly "e" or "d"
 h('fc 48833c2402');nz('usage');h('488b442410 6681386500');z('enc.mode');h('6681386400');nz('usage');h('bd01000000');go('map')
 L('enc.mode');h('31ed')
 L('map');h('31ff be00009000 ba03000000 41ba22000000 49c7c0ffffffff 4531c9');sc(9);h('4885c0');neg('io');h('4989c7 41896f08')
 lea('4d8da7',IN);lea('498d9f',OUT);h('4d89e5 4c89e6 31ff ba01001000 85ed');z('read.start');h('ba'+imm(WIRE+1))
 L('read.start');h('4989d0')
 L('read');h('4885d2');z('bad');h('31c0 0f05 4883f8fc');z('read');h('4885c0');neg('io');z('read.done');h('4801c6 4829c2');go('read')
 L('read.done');h('4989f5 4c89e8 4c29e0 418907 41837f0800');nz('decode')
 # header 48 B, digest; literal group len-field pointer [r15+16].
 h('c703505a4952 c7430450303100 894308 c7430c00000000 49c7471000000000')
 h('4c89e7 89c6 488d5310');call('sha256');h('85c0');nz('io')
 h('4c8d7330');j('488d2d','table')
 L('enc.loop');h('4d39ec');z('enc.done')
 # zero-run detection: only >=4 and <=65535, never read past input.
 h('4c89e8 4c29e0 4883f804');jb('try.form');h('41833c2400');nz('try.form')
 h('b904000000')
 L('zero.scan');h('81f9ffff0000');z('zero.emit');h('4d8d040c 4d39e8');z('zero.emit');h('41803800');nz('zero.emit');h('ffc1');go('zero.scan')
 L('zero.emit');h('41c60601 6641894e01 4983c603 4901cc 49c7471000000000');go('enc.loop')
 L('try.form');call('match');h('85c0');z('literal')
 # eax=id; rdx=entry; copy middle only, advance total.
 h('418806 49ffc6 0fb60a 498d340c 0fb64a01 4c89f7 f3a4 4989fe 0fb64203 4901c4 49c7471000000000');go('enc.loop')
 L('literal');h('498b4710 4885c0');z('literal.new');h('668338ff');z('literal.new');go('literal.add')
 L('literal.new');h('41c60600 498d4601 6641c746010000 4983c603 49894710')
 L('literal.add');h('66ff00 418a0424 418806 49ffc4 49ffc6');go('enc.loop')
 L('enc.done');h('4c89f2 4829da 4889de');go('write')
 # match: r12 current, r13 end, rbp table; eax id or 0; rdx entry.
 L('match');h('4889ea b810000000')
 L('match.loop');h('83f8'+f'{16+len(FORMS):02x}');z('match.no')
 h('0fb64a03 4d89e8 4d29e0 4939c8');jb('match.next')
 h('0fb60a 4c89e6 488d7a04 f3a6');nz('match.next')
 h('0fb64a01 4801ce 0fb64a02 488d7a0c 85c9');z('match.yes');h('f3a6');nz('match.next')
 L('match.yes');h('c3')
 L('match.next');h('4883c218 ffc0');go('match.loop')
 L('match.no');h('31c0 c3')
 # Decoder checks framing, digest, declared length. rbp table, r14 output cursor.
 L('decode');h('83f830');jb('bad');h('41813c24505a4952');nz('bad');h('41817c240450303100');nz('bad');h('41837c240c00');nz('bad')
 h('418b442408 3d00001000');ja('bad');h('41894704 4c8d0418 4d894718 4983c430 4989de');j('488d2d','table')
 L('dec.loop');h('4d39ec');z('dec.done');h('410fb60424 49ffc4 83f801');jbe('dec.run')
 h('83f810');jb('bad');h('83f8'+f'{16+len(FORMS):02x}');j('0f83','bad')
 h('83e810 6bc018 488d540500 0fb64a01 4d89e8 4d29e0 4939c8');jb('bad')
 h('0fb64a03 4d8b4718 4d29f0 4939c8');jb('bad')
 h('488d7204 4c89f7 0fb60a f3a4 4c89e6 0fb64a01 f3a4 4989f4 488d720c 0fb64a02 f3a4 4989fe');go('dec.loop')
 L('dec.run');h('4c89e9 4c29e1 4883f902');jb('bad');h('410fb70c24 4983c402 85c9');z('bad')
 h('4d8b4718 4d29f0 4939c8');jb('bad')
 h('85c0');nz('dec.zero');h('4d89e8 4d29e0 4939c8');jb('bad')
 h('4c89e6 4c89f7 f3a4 4989f4 4989fe');go('dec.loop')
 L('dec.zero');h('31c0 4c89f7 f3aa 4989fe');go('dec.loop')
 L('dec.done');h('4d3b7718');nz('bad');h('4889df 418b7704');lea('498d97',0x20);call('sha256');h('85c0');nz('io')
 lea('498db7',0x20);lea('498dbf',IN+16);h('b920000000 f3a6');nz('digest')
 h('4889de 418b5704')
 L('write');h('4885d2');z('ok');h('bf01000000');sc(1);h('4883f8fc');z('write');h('4885c0');j('0f8e','io');h('4801c6 4829c2');go('write')
 L('ok');h('31ff');go('exit')
 for name,n in [('usage',1),('bad',2),('io',3),('digest',4)]:
  L(name);h('bf'+imm(n));go('exit')
 L('exit');sc(60);h('0f0b')
 L('table');a.b.extend(table())
 L('sha256');a.b.extend(crypto())
 return elf(a.finish())
if __name__=='__main__':emit(sys.argv[1],layout())
