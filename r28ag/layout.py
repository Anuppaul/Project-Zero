"""Literal native v3 receipt/CSV replay comparison and content digest record."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('semantic_prior',ROOT/'r28af/layout.py')
AF=importlib.util.module_from_spec(spec);spec.loader.exec_module(AF)
A,W,u=AF.A,AF.W,AF.u
def caller():
 a=W.Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);ja=lambda x:j('0f87',x);jae=lambda x:j('0f83',x);jbe=lambda x:j('0f86',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 def movd(off,n):h('41c787'+u(off,n).hex())
 def store(off):h('418987'+u(off).hex())
 def load(off):h('418b87'+u(off).hex())
 # Frame +800 v3 receipt, +e00 digest, +e40 parsed numbers,
 # +e80 computed 13 dwords, +ec0 CSV byte count, +f00 result,
 # +1000..+10fff raw CSV (65536 B). Only initialized bytes are hashed.
 h('48833c2401');nz('bad');h('4881ec00200100 4989e7 fc 4c89ff 31c0 b900020000 f348ab')
 h('49c7475001000000 bf0d000000 498d7750 31d2 41ba08000000 b80d000000 0f05 4885c0');nz('io')
 h('4531f6')
 L('receipt.read');h('31ff 4b8db43700080000 ba81020000 4429f2');z('bad')
 h('31c0 0f05 4883f8fc');z('receipt.read');h('4885c0');neg('io');z('receipt.eof')
 h('4101c6');go('receipt.read')
 L('receipt.eof');h('4589b718060000');call('receipt.valid');h('85c0');z('bad')
 # FD3 is a caller-granted CSV byte stream. A 65,521st byte is rejected.
 h('4531f6')
 L('csv.read');h('bf03000000 4b8db43700100000 baf1ff0000 4429f2');z('large')
 h('31c0 0f05 4883f8fc');z('csv.read');h('4885c0');neg('io');z('csv.eof')
 h('4101c6');go('csv.read')
 L('csv.eof');h('4589b7c00e0000 4489f0 31d2 b915000000 f7f1 85d2');nz('syntax')
 store(0xe80);h('85c0');z('compare')
 # Row pointer r13 and zero-based row index r12d. Fixed digits/delimiters.
 h('4d8daf00100000 4531e4')
 L('row')
 for i in range(3):
  h('498d75'+f'{7*i:02x}'+' 31c0 b906000000')
  L('digit.'+str(i));h('0fb616 83ea30 83fa09');ja('syntax')
  h('6bc00a 01d0 48ffc6 ffc9');nz('digit.'+str(i))
  h('803e'+('0a' if i==2 else '2c'));nz('syntax')
  first,last,low,high=[0xe80+x+4*i for x in (4,16,28,40)]
  store(last);h('4585e4');nz('extrema.'+str(i))
  for off in (first,low,high):store(off)
  go('next.'+str(i))
  L('extrema.'+str(i));h('413b87'+u(low).hex());jae('max.'+str(i));store(low)
  L('max.'+str(i));h('413b87'+u(high).hex());jbe('next.'+str(i));store(high)
  L('next.'+str(i))
 h('4983c515 41ffc4 453ba7800e0000');nz('row')
 L('compare');h('4183bf0c08000000');nz('profile')
 load(0xe80);h('413b87400e0000');nz('mismatch');h('85c0');z('proof')
 h('498db7400e0000 498dbf800e0000 b90d000000 f3a7');nz('mismatch');go('proof')
 L('profile');load(0xe80);h('413b87440e0000');nz('mismatch')
 # Exact PZWRPL01 content-binding record; no assertion of authenticated origin.
 L('proof');h('48b8'+b'PZWRPL01'.hex()+' 498987000f0000')
 movd(0xf08,1);load(0x80c);store(0xf0c);load(0xe80);store(0xf10)
 load(0xec0);store(0xf14);load(0x618);store(0xf18);movd(0xf1c,0)
 h('498dbf00080000 418bb718060000 498d97200f0000');svc(2);h('85c0');nz('io')
 h('498dbf00100000 418bb7c00e0000 498d97400f0000');svc(2);h('85c0');nz('io')
 h('498db760080000 498dbf600f0000 b920000000 f3a4')
 h('bf01000000 498db7000f0000 ba80000000');svc(1);h('3d80000000');nz('io')
 h('31ff');go('exit')
 for name,code in [('bad',1),('large',2),('io',3),('syntax',6),('mismatch',7)]:
  L(name);h('bf'+u(code).hex());go('exit')
 L('exit');h('b83c000000 0f05 0f0b')
 # Reuse exact v3 receipt integrity + semantics parser, including pinned
 # schema templates; no new interpretation of receipt v1/v2.
 old=A.template
 def template(sel):
  return struct.pack('<8s6I',b'PZWRCP03',3,sel,0,0,0,0)+bytes.fromhex(A.sha((ROOT/'r28ae/fixtures/strict-v8.elf').read_bytes()))+bytes.fromhex(A.APPS[('summary','profile')[sel]][1])
 A.template=template
 try:AF.receipt_helpers(a,svc)
 finally:A.template=old
 return a.finish(),rs
def evidence():
 for n,b in AF.evidence().items():assert (ROOT/'r28af/fixtures'/n).read_bytes()==b,n
 cat,cs,_=W.parse_base();n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha_component=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha_component=(id,v,b,size,al,k)
 assert sha_component is not None
 code,rs=caller();comps=[(0,0,code,len(code),16,0),cs[2],sha_component];elf=W.linked(comps,rs)
 return {'receipt-replay.elf':elf,'receipt-replay.pzs':W.wire(cat,comps,rs),'receipt-replay.hex':(elf.hex(' ')+'\n').encode()}
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  q=out/n;q.write_bytes(b);q.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),A.sha(b))
if __name__=='__main__':build(Path(sys.argv[1]))
