"""Literal native guarded exact-proof session bundle resynchronization."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('atomic_prior',ROOT/'r28ai/layout.py')
AI=importlib.util.module_from_spec(spec);spec.loader.exec_module(AI)
A,W,u,AF=AI.A,AI.W,AI.u,AI.AF
def recovery():
 a=W.Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);jb=lambda x:j('0f82',x);ja=lambda x:j('0f87',x);jae=lambda x:j('0f83',x);jbe=lambda x:j('0f86',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 def movd(off,n):h('41c787'+u(off,n).hex())
 def store(off):h('418987'+u(off).hex())
 def load(off):h('418b87'+u(off).hex())
 # Frame +800 v3 receipt, +e00 digest, +e40 parsed numbers,
 # +e80 computed 13 dwords, +ec0 CSV byte count, +f00 result,
 # +1000..+10fff raw CSV (65536 B). Only initialized bytes are hashed.
 def sc(n):h('b8'+u(n).hex()+' 0f05')
 # +300 expected replay proof; +600 name, +614 file fd, +620/+628 inode identity,
 # +630 UID, +638 directory device, +640 exact size, +648 directory inode.
 h('48833c2403');nz('bad.early')
 h('4c8b642410 4c8b6c2418 4881ec00300300 4989e7 fc 4c89ff 31c0 b900660000 f348ab')
 h('4d89a700060000 4c89e6 31c9')
 L('name.next');h('0fb606 85c0');z('name.done');h('83f940');jae('usage')
 h('3c30');jb('name.punct');h('3c39');jbe('name.valid')
 h('3c41');jb('name.punct');h('3c5a');jbe('name.valid')
 h('3c61');jb('name.punct');h('3c7a');jbe('name.valid')
 L('name.punct');h('85c9');z('usage')
 for v in ('2d','2e','5f'):h('3c'+v);z('name.valid')
 go('usage')
 L('name.valid');h('ffc1 48ffc6');go('name.next')
 L('name.done');h('85c9');z('usage')
 # Exactly 256 lowercase hex characters, decoded to 128 expected proof bytes.
 h('4c89ee 498dbf00030000 b980000000')
 L('hex.next');h('0fb606');call('nibble');h('c1e004 4189c0 48ffc6 0fb606');call('nibble')
 h('4409c0 8807 48ffc7 48ffc6 ffc9');nz('hex.next')
 h('803e00');nz('usage')
 # Descriptor-only directory authority and complete unrelated descriptor closure.
 h('bf04000000 be03000000 31d2');sc(72);h('4885c0');neg('usage')
 h('a903002000');nz('usage')
 sc(107);store(0x630);call('dir.stat');h('85c0');z('usage')
 h('498b8780000000 49898738060000 498b8788000000 49898748060000')
 h('bf05000000 beffffffff 31d2');sc(436);h('4885c0');nz('io')
 for fd in range(4):h('bf'+u(fd).hex());sc(3)
 # Pre-open type check, no symlink following; same-UID hostile races not isolated.
 call('name.stat');h('4885c0');nz('bad');call('shape');h('85c0');z('bad')
 h('498b8788000000 49898728060000 498b87b0000000 49898740060000')
 # O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC; no creation or writes.
 h('bf04000000 498bb700060000 ba00080a00 4531d2');sc(257);h('4885c0');neg('bad');store(0x614)
 call('verify.file');h('85c0');z('bad')
 h('4531f6')
 L('bundle.read');load(0x614);h('89c7 4b8db43700100100 ba11030100 4429f2');z('bad')
 h('31c0 0f05 4883f8fc');z('bundle.read');h('4885c0');neg('io');z('bundle.eof');h('4101c6');go('bundle.read')
 L('bundle.eof');h('453bb740060000');nz('bad');h('4181fe21010000');jb('bad')
 h('48b8'+b'PZWSES01'.hex()+' 49398700100100');nz('bad')
 h('4183bf0810010001');nz('bad');h('4183bf0c10010001');ja('bad')
 h('4181bf1810010080000000');nz('bad');h('4183bf1c10010000');nz('bad')
 h('418b8710100100 3d81000000');jb('bad');h('3d80020000');ja('bad')
 h('418b8f14100100 81f9f0ff0000');ja('bad')
 h('01c8 05a0000000 4439f0');nz('bad')
 # Copy exact sections into the same frame locations used by replay.
 h('418b8f10100100 41898f18060000 498db720100100 498dbf00080000 f3a4')
 h('418b8f14100100 41898fc00e0000 498dbf00100000 f3a4')
 h('418b870c080000 413b870c100100');nz('bad')
 call('receipt.valid');h('85c0');z('bad')
 h('458bb7c00e0000')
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
 # Compare recomputed proof with supplied exact final 128 bytes.
 h('498db720100100 418b8710100100 4801c6 418b8714100100 4801c6 498dbf000f0000 b980000000 f3a6');nz('bad')
 # Caller must independently supply the exact expected replay record.
 h('498db700030000 498dbf000f0000 b980000000 f3a6');nz('bad')
 call('verify.file');h('85c0');z('bad');call('verify.name');h('85c0');z('bad');call('verify.dir');h('85c0');z('bad')
 # Once the sync sequence starts, failures are explicitly uncertain.
 load(0x614);h('89c7');sc(74);h('4885c0');nz('uncertain')
 h('bf04000000');sc(74);h('4885c0');nz('uncertain')
 # Rewind and reread the exact held inode into disjoint scratch; compare all bytes.
 load(0x614);h('89c7 31f6 31d2');sc(8);h('4885c0');nz('uncertain')
 h('4531f6')
 L('again');load(0x614);h('89c7 4b8db43700200200 ba11030100 4429f2');z('uncertain')
 sc(0);h('4883f8fc');z('again');h('4885c0');neg('uncertain');z('again.eof');h('4101c6');go('again')
 L('again.eof');h('453bb740060000');nz('uncertain')
 h('498db700100100 498dbf00200200 4489f1 f3a6');nz('uncertain')
 call('verify.file');h('85c0');z('uncertain');call('verify.name');h('85c0');z('uncertain');call('verify.dir');h('85c0');z('uncertain')
 h('31ff');go('exit')
 L('nibble');h('83e830 83f809');jbe('nibble.ok');h('83e827 83f80a');jb('usage');h('83f80f');ja('usage')
 L('nibble.ok');h('c3')
 L('dir.stat');h('bf04000000 498db780000000');sc(5);h('4885c0');nz('stat.bad')
 h('418b8798000000 89c2 2500f00000 3d00400000');nz('stat.bad');h('f7c212000000');nz('stat.bad')
 h('418b879c000000 413b8730060000');nz('stat.bad');h('b801000000 c3')
 L('verify.dir');call('dir.stat');h('85c0');z('stat.bad')
 h('498b8780000000 493b8738060000');nz('stat.bad')
 h('498b8788000000 493b8748060000');nz('stat.bad');h('b801000000 c3')
 L('name.stat');h('bf04000000 498bb700060000 498d9780000000 41ba00010000');sc(262);h('c3')
 L('shape');h('4181bf9800000080810000');nz('stat.bad')
 h('418b879c000000 413b8730060000');nz('stat.bad')
 h('4983bf9000000001');nz('stat.bad')
 h('498b8780000000 493b8738060000');nz('stat.bad')
 h('498b87b0000000 483d21010000');jb('stat.bad');h('483d10030100');ja('stat.bad')
 h('b801000000 c3')
 L('identity');call('shape');h('85c0');z('stat.bad')
 h('498b8788000000 493b8728060000');nz('stat.bad')
 h('498b87b0000000 493b8740060000');nz('stat.bad');h('b801000000 c3')
 L('verify.file');load(0x614);h('89c7 498db780000000');sc(5);h('4885c0');nz('stat.bad');go('identity')
 L('verify.name');call('name.stat');h('4885c0');nz('stat.bad');go('identity')
 L('stat.bad');h('31c0 c3')
 L('syntax');L('mismatch');L('bad');h('bf09000000');go('exit')
 L('bad.early');L('usage');h('bf01000000');go('exit')
 L('io');h('bf03000000');go('exit')
 L('uncertain');h('bf08000000');go('exit')
 L('exit');h('b83c000000 0f05 0f0b')
 old=A.template
 def template(sel):
  return struct.pack('<8s6I',b'PZWRCP03',3,sel,0,0,0,0)+bytes.fromhex(A.sha((ROOT/'r28ae/fixtures/strict-v8.elf').read_bytes()))+bytes.fromhex(A.APPS[('summary','profile')[sel]][1])
 A.template=template
 try:AF.receipt_helpers(a,svc)
 finally:A.template=old
 return a.finish(),rs
def evidence():
 for n,b in AI.evidence().items():assert (ROOT/'r28ai/fixtures'/n).read_bytes()==b,n
 apps=A.inputs();apps['producer']=(ROOT/'r28ae/fixtures/strict-v8.elf').read_bytes()
 cat,cs,_=W.parse_base();n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha_component=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha_component=(id,v,b,size,al,k)
 assert sha_component is not None
 out={}
 for name,(code,rs) in [('bundle-resync',recovery())]:
  comps=[(0,0,code,len(code),16,0),cs[2],sha_component];elf=W.linked(comps,rs)
  out[name+'.elf']=elf;out[name+'.pzs']=W.wire(cat,comps,rs);out[name+'.hex']=(elf.hex(' ')+'\n').encode()
 return out
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  q=out/n;q.write_bytes(b);q.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),A.sha(b))
if __name__=='__main__':build(Path(sys.argv[1]))
