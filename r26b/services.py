"""Literal native SysV service bytes; external relative fixups and packing only."""
import sys,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r24a'))
from byte_layout import Image,imm
MAX=65536;HORIZON=60000000000
def service(kind):
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);ja=lambda s:j('0f87',s);neg=lambda s:j('0f88',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s);ov=lambda s:j('0f80',s);jb=lambda s:j('0f82',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 def err(n):h('48c7c0'+imm(-n)+' c3')
 def bounds(position=False):
  h('85ff');neg('fd.bad');h('4881fa00000100');ja('invalid')
  if position:
   h('4885c9');neg('invalid');h('4889c8 4801d0');ov('invalid');h('4989ca')
  h('4885d2');z('zero');h('4889f0 4801d0');jb('invalid')
 def errors():
  L('zero');h('31c0 c3');L('fd.bad');err(9);L('invalid');err(22)
 if kind in ('read_some','pread_some','pwrite_some','write_all'):
  pos=kind in ('pread_some','pwrite_some');bounds(pos)
  if kind=='pwrite_some':
   # F_GETFL before positional write refuses Linux O_APPEND semantics.
   h('4989f0 4989d1 be03000000 31d2')
   L('flags');sc(72);h('4883f8fc');z('flags');h('4885c0');neg('return');h('a900040000');nz('invalid');h('4c89c6 4c89ca')
  if kind=='write_all':h('4989d0')
  L('io');sc({'read_some':0,'write_all':1,'pread_some':17,'pwrite_some':18}[kind]);h('4883f8fc');z('io')
  if kind=='write_all':
   h('4885c0');neg('return');z('write.zero');h('4801c6 4829c2');nz('io');h('4c89c0');go('return')
   L('write.zero');err(5)
  L('return');h('c3');errors()
 elif kind=='monotonic_ns':
  h('4883ec10')
  L('clock');h('bf01000000 4889e6');sc(228);h('4883f8fc');z('clock');h('4885c0');neg('finish')
  h('488b0424 4885c0');neg('overflow');h('488b542408 4881fa00ca9a3b');j('0f83','overflow')
  h('4869c000ca9a3b');ov('overflow');h('4801d0');ov('overflow');go('finish')
  L('overflow');h('48c7c0b5ffffff');L('finish');h('4883c410 c3')
 elif kind=='wait_fd_until':
  # int fd, uint events(POLLIN/OUT), signed int64 absolute monotonic ns.
  h('85ff');neg('fd.bad');h('83fe01');z('valid');h('83fe04');z('valid');h('83fe05');nz('invalid')
  L('valid');h('4885d2');neg('invalid')
  h('4883ec40 893c24 6689742404 6644c74424060000 4889542408')
  L('clock');h('bf01000000 488d742410');sc(228);h('4883f8fc');z('clock');h('4885c0');neg('finish')
  h('488b442410 4885c0');neg('overflow');h('488b542418 4881fa00ca9a3b');j('0f83','overflow')
  h('4869c000ca9a3b');ov('overflow');h('4801d0');ov('overflow')
  h('488b542408 4829c2');j('0f8e','expired')
  h('48b9'+HORIZON.to_bytes(8,'little').hex()+' 4839ca');ja('range')
  h('4889d0 31d2 b900ca9a3b 48f7f1 4889442420 4889542428 c744243000000000');go('poll')
  L('expired');h('48c744242000000000 48c744242800000000 c744243001000000')
  L('poll');h('66c74424060000 4889e7 be01000000 488d542420 4531d2 4531c0');sc(271);h('4883f8fc');nz('poll.result');h('837c243000');z('clock');go('finish')
  L('poll.result');h('4885c0');j('0f8e','finish');h('0fb7442406 a920000000');nz('badfd.stack');go('finish')
  L('range');h('48c7c0eaffffff');go('finish');L('badfd.stack');h('48c7c0f7ffffff');go('finish')
  L('overflow');h('48c7c0b5ffffff');L('finish');h('4883c440 c3');L('invalid');err(22);L('fd.bad');err(9)
 else:raise ValueError(kind)
 return a.finish()
NAMES={100:'read_some',101:'write_all',102:'pread_some',103:'pwrite_some',104:'monotonic_ns',105:'wait_fd_until'}
def entries():return [(id,1,service(name),16,0) for id,name in NAMES.items()]
def metadata():
 sig={100:'i64 read_some(i32 fd, void* buf, u64 len)',101:'i64 write_all(i32 fd, const void* buf, u64 len)',102:'i64 pread_some(i32 fd, void* buf, u64 len, i64 offset)',103:'i64 pwrite_some(i32 fd, const void* buf, u64 len, i64 offset)',104:'i64 monotonic_ns(void)',105:'i64 wait_fd_until(i32 fd, u32 events, i64 absolute_ns)'}
 return [dict(id=id,name=NAMES[id],abi_version=1,abi=sig[id],alignment=a,section='RX',size=len(b),sha256=hashlib.sha256(b).hexdigest()) for id,v,b,a,k in entries()]
if __name__=='__main__':
 (R/'services.json').write_text(json.dumps(metadata(),indent=2)+'\n')
 for id,v,b,a,k in entries():
  p=R/'fixtures'/f'{NAMES[id]}.bin';p.write_bytes(b)
  (R/'fixtures'/f'{NAMES[id]}.hex').write_text(b.hex()+'\n')
