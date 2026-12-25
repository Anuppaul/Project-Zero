"""Literal machine bytes; external ELF packing/fixups only."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image,elf,imm
def layout(v2=False):
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);jb=lambda s:j('0f82',s);ja=lambda s:j('0f87',s);jae=lambda s:j('0f83',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 # r15 original argv stack; r12 private frame, request +0, path +4096, exec argv +8192.
 h('4989e7 4881ec00300000 4989e4 fc')
 h('49833f04');jb('bad');h('498b4710 80382f');nz('bad')
 # command comparison with exact NUL; rsi argv[3] and rdi keyword.
 for name in ('put','get','check','recover',*(['delete'] if v2 else [])):
  h('498b7720');j('488d3d','cmd.'+name);call('equal');h('85c0');z(name)
 go('bad')
 L('put');h('49833f07');nz('bad');h('4531ed');go('transaction')
 if v2:
  L('delete');h('49833f06');nz('bad');h('41bd01000000')
 L('transaction')
 # zero record including padding. parse generation and ID.
 h('4c89e7 31c0 b900020000 f348ab 498b7728');call('number');h('483d00010000');ja('bad');h('49890424 498b7730');call('number');h('4989442410 41c744240801000000 41c744240c505a5431')
 if v2:
  h('4585ed');nz('tomb')
 h('498b7738 498d7c2420 31c9')
 L('copytext');h('8a040e 84c0');z('textdone');h('81f9f0000000');jae('bad');h('88040f ffc1');go('copytext')
 L('textdone');h('41894c2418');go('crc')
 if v2:
  L('tomb');h('41c7442418ffffffff')
 # software CRC32C (explicit algorithm, no instruction generator).
 L('crc');h('b8ffffffff 4c89e6 b9fc0f0000')
 L('crcbyte');h('3206 ba08000000')
 L('crcbit');h('d1e8');j('0f83','no_xor');h('35 783bf682')
 L('no_xor');h('ffca');nz('crcbit');h('48ffc6 ffc9');nz('crcbyte');h('f7d0 41898424fc0f0000')
 j('488d35','suffix.commit');h('41be00100000');go('prepare')
 L('get');h('49833f06');nz('bad');h('498b7728');j('488d3d','latest');call('equal');h('85c0');nz('getnum');h('48c7c0ffffffff');go('getgen')
 L('getnum');h('498b7728');call('number');h('483d00010000');ja('bad')
 L('getgen');h('49890424 498b7730');call('number');h('4989442408');j('488d35','suffix.get');h('41be10000000');go('prepare')
 for name in ('check','recover'):
  L(name);h('49833f04');nz('bad');j('488d35','suffix.'+name);h('4531f6');go('prepare')
 # append exact suffix to SDK prefix; rsi saved keyword, max 4000; r14d request bytes.
 L('prepare');h('4989f5 498b7710 498dbc2400100000 31c9')
 L('pathcopy');h('8a040e 84c0');z('suffix');h('81f9a00f0000');jae('bad');h('88040f ffc1');go('pathcopy')
 L('suffix');h('4801cf 4c89ee')
 L('suffixcopy');h('ac aa 84c0');nz('suffixcopy')
 # no stdin rewrite for check/recover.
 h('4585f6');z('execute')
 j('488d3d','memname');h('31f6');sc(319);h('4885c0');j('0f88','bad');h('4989c5 4d89e0')
 L('write');h('4c89ef 4c89c6 4c89f2');sc(1);h('4883f8fc');z('write');h('4885c0');j('0f8e','bad');h('4901c0 4929c6');nz('write')
 h('4c89ef 31f6 31d2');sc(8);h('4885c0');j('0f88','bad')
 h('4d85ed');z('execute');h('4c89ef 31f6');sc(33);h('4885c0');j('0f88','bad');h('4c89ef');sc(3);h('4885c0');j('0f88','bad')
 L('execute');h('498dbc2400100000 4989bc2400200000 498b4718 4989842408200000 49c784241020000000000000 498db42400200000 31d2');sc(59);go('bad')
 # equal returns zero iff exact byte strings; consumes rsi/rdi, eax.
 L('equal');h('8a06 3a07');nz('different');h('84c0');z('same');h('48ffc6 48ffc7');go('equal')
 L('different');h('b801000000 c3')
 L('same');h('31c0 c3')
 # Parse canonical positive u64; multiply by 10 with unsigned multiply and carry check.
 L('number');h('0fb60e 80f931');jb('bad');h('80f939');ja('bad');h('31c0 41b90a000000')
 L('numloop');h('0fb60e 84c9');z('numdone');h('80e930 80f909');ja('bad');h('49f7e1 4885d2');nz('bad');h('4801c8');jb('bad');h('48ffc6');go('numloop')
 L('numdone');h('c3')
 L('bad');h('bf01000000');sc(60);h('0f0b')
 for name in ('put','get','check','recover',*(['delete'] if v2 else [])):L('cmd.'+name);a.b.extend(name.encode()+b'\0')
 for name in ('commit','get','check','recover'):L('suffix.'+name);a.b.extend(('/store-'+name).encode()+b'\0')
 for name in ('latest','memname'):L(name);a.b.extend(name.encode()+b'\0')
 return elf(a.finish())
def manifest(b):
 return dict(version='PZ-BGF/1',target='linux-x86_64-elf',size=len(b),records=['h'+b[i:i+64].hex() for i in range(0,len(b),64)])
if __name__=='__main__':
 b=layout('--v2' in sys.argv);Path(sys.argv[1]).write_text(json.dumps(manifest(b),indent=2)+'\n');print(len(b),hashlib.sha256(b).hexdigest())
