"""Literal native guarded recovery with token-bound phase outcome receipt."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('prior_exec',ROOT/'r28ap/layout.py')
AP=importlib.util.module_from_spec(spec);spec.loader.exec_module(AP)
AN=AP.AN
A,W,u,AK,AF,lease=AN.A,AN.W,AN.u,AN.AK,AN.AF,AN.lease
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
 h('4c8b642410 4c8b6c2418 4881ec00500300 4989e7 fc 4c89ff 31c0 b9006a0000 f348ab')
 h('4d89a700060000 4c89e6 31c9')
 L('name.next');h('0fb606 85c0');z('name.done');h('83f940');jae('usage')
 h('3c30');jb('name.punct');h('3c39');jbe('name.valid')
 h('3c41');jb('name.punct');h('3c5a');jbe('name.valid')
 h('3c61');jb('name.punct');h('3c7a');jbe('name.valid')
 L('name.punct');h('85c9');z('usage')
 for v in ('2d','2e','5f'):h('3c'+v);z('name.valid')
 go('usage')
 L('name.valid');h('ffc1 48ffc6');go('name.next')
 L('name.done');h('85c9');z('usage');h('41898f74060000')
 # Parse exactly 64 lowercase hexadecimal characters into a 32-byte intent.
 h('4c89ee 498dbf20320300 b920000000')
 L('token.parse');h('0fb606');call('nibble');h('c0e004 88c2 48ffc6 0fb606');call('nibble')
 h('08d0 aa 48ffc6 ffc9');nz('token.parse');h('803e00');nz('usage')
 # Descriptor-only directory authority and complete unrelated descriptor closure.
 h('bf04000000 be03000000 31d2');sc(72);h('4885c0');neg('usage')
 h('a903002000');nz('usage')
 sc(107);store(0x630);call('dir.stat');h('85c0');z('usage')
 h('498b8780000000 49898738060000 498b8788000000 49898748060000')
 call('auth.init');h('85c0');z('usage')
 # Explicit blocking writable pipe/FIFO output admitted before any lease or sync.
 h('bf01000000 be03000000 31d2');sc(72);h('4885c0');neg('usage')
 h('a900082000');nz('usage');h('83e003');z('usage');h('83f803');z('usage')
 h('bf01000000 498db780000000');sc(5);h('4885c0');nz('usage')
 h('418b8798000000 2500f00000 3d00100000');nz('usage')
 # Ignore SIGPIPE so broken output returns explicit reporting failure.
 h('49c7475001000000 bf0d000000 498d7750 31d2 41ba08000000');sc(13);h('4885c0');nz('io')
 # PZWOUT01 fixed 208-byte outcome record at +33400. Enable only after
 # canonical name/token, both directory identities, output and signal admission.
 h('48b8'+b'PZWOUT01'.hex()+' 49898700340300')
 movd(0x33408,1);movd(0x3340c,208)
 load(0x674);store(0x33428);h('89c1 498bb700060000 498dbf50340300 f3a4')
 for src,dst in ((0x638,0x33430),(0x648,0x33438),(0x650,0x33440),(0x658,0x33448)):
  h('498b87'+u(src).hex()+' 498987'+u(dst).hex())
 h('498db720320300 498dbf90340300 b920000000 f3a4')
 movd(0x334d0,1)
 h('bf06000000 beffffffff 31d2');sc(436);h('4885c0');nz('io')
 for fd in (0,2,3):h('bf'+u(fd).hex());sc(3)
 call('lease.acquire')
 # Read independent authority first, before opening any bundle.
 call('auth.prefix');call('auth.name');h('4885c0');nz('bad');call('auth.shape');h('85c0');z('bad')
 h('4983bf9000000001');nz('bad');h('4981bfb0000000e8000000');nz('bad')
 h('498b8788000000 49898768060000')
 h('bf05000000 498bb700060000 ba00080a00 4531d2');sc(257);h('4885c0');neg('bad');store(0x660)
 call('auth.held');h('85c0');z('bad');call('auth.read');h('85c0');z('bad')
 h('498db700040000 498dbf00050000 b968000000 f3a6');nz('bad')
 h('498db768050000 498dbf68040000 b980000000 f3a4')
 h('498db768040000 498dbf00030000 b980000000 f3a4')
 call('auth.check');h('85c0');z('bad')
 # Pre-open type check, no symlink following; same-UID hostile races not isolated.
 call('name.stat');h('4885c0');nz('bad');call('shape');h('85c0');z('bad')
 h('498b8788000000 49898728060000 498b87b0000000 49898740060000')
 # O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC; no creation or writes.
 h('bf04000000 498bb700060000 ba00080a00 4531d2');sc(257);h('4885c0');neg('bad');store(0x614)
 call('verify.file');h('85c0');z('bad')
 call('intent.capture');h('85c0');z('bad')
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
 call('auth.check');h('85c0');z('bad')
 call('intent.check');h('85c0');z('stale')
 call('intent.digest');h('85c0');z('stale');movd(0x33414,1)
 # Sync exact held journal, authority dir, held bundle, bundle dir.
 # Check names AND held metadata and independent proof between each sync.
 for phase,off in enumerate((0x660,5,0x614,4),1):
  if off<6:h('bf'+u(off).hex())
  else:load(off);h('89c7')
  movd(0x33418,phase);sc(74);h('4885c0');nz('uncertain');movd(0x3341c,phase)
  call('intent.check');h('85c0');z('uncertain');movd(0x33420,phase)
 # Rewind and reread exact held bundle; compare every byte, then recheck.
 load(0x614);h('89c7 31f6 31d2');sc(8);h('4885c0');nz('uncertain')
 h('4531f6')
 L('again');load(0x614);h('89c7 4b8db43700200200 ba11030100 4429f2');z('uncertain')
 sc(0);h('4883f8fc');z('again');h('4885c0');neg('uncertain');z('again.eof');h('4101c6');go('again')
 L('again.eof');h('453bb740060000');nz('uncertain')
 h('498db700100100 498dbf00200200 4489f1 f3a6');nz('uncertain')
 call('intent.check');h('85c0');z('uncertain');movd(0x33424,1);h('31ff');go('exit')
 # 504-byte PZWPLAN1 material at +33000, digest +33200, supplied +33220,
 # temporary stat record +33300. Snapshot held fds and compare named records.
 L('intent.capture')
 h('498dbf00300300 31c0 b93f000000 f348ab')
 h('48b8'+b'PZWPLAN1'.hex()+' 49898700300300')
 for src,dst in ((0x638,0x33008),(0x648,0x33010),(0x650,0x33018),(0x658,0x33020)):
  h('498b87'+u(src).hex()+' 498987'+u(dst).hex())
 load(0x674);store(0x33028);h('89c1 498bb700060000 498dbf30300300 f3a4')
 h('498db700040000 498dbf70300300 b9e8000000 f3a4')
 for off,dst in ((0x614,0x33158),(0x660,0x331a8)):
  load(off);h('89c7 498db780000000');sc(5);h('4885c0');nz('stat.bad')
  h('498dbf'+u(dst).hex());call('intent.pack')
 call('intent.check');h('c3')
 L('intent.digest');h('498dbf00300300 bef8010000 498d9700320300');svc(2);h('85c0');nz('stat.bad')
 h('498db700320300 498dbf20320300 b920000000 f3a6');nz('stat.bad');h('b801000000 c3')
 L('intent.check')
 call('auth.check');h('85c0');z('stat.bad')
 call('verify.file');h('85c0');z('stat.bad');call('verify.name');h('85c0');z('stat.bad')
 for fd,off,dst in ((4,0x614,0x33158),(5,0x660,0x331a8)):
  for held in (True,False):
   if held:
    load(off);h('89c7 498db780000000');sc(5)
   else:
    h('bf'+u(fd).hex()+' 498bb700060000 498d9780000000 41ba00010000');sc(262)
   h('4885c0');nz('stat.bad');h('498dbf00330300');call('intent.pack')
   h('498db700330300 498dbf'+u(dst).hex()+' b950000000 f3a6');nz('stat.bad')
 h('b801000000 c3')
 L('intent.pack');h('c70701000000 4883c704 498db780000000 b924000000 f3a4 498db7b0000000 b908000000 f3a4 498db7d8000000 b920000000 f3a4 c3')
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
 L('bad.early');h('bf01000000');go('raw.exit')
 L('usage');h('bf01000000');go('exit')
 L('stale');h('bf0d000000');go('exit')
 L('io');h('bf03000000');go('exit')
 L('uncertain');h('bf08000000');go('exit')
 L('exit');load(0x334d0);h('85c0');z('raw.exit')
 # All normal admitted paths emit one bounded record before lease release;
 # exact status, input token, directory IDs, counts, terminal recheck.
 h('4189bf10340300')
 h('498dbf00340300 beb0000000 498d97b0340300');svc(2);h('85c0');nz('report.fail')
 h('bf01000000 498db700340300 bad0000000');sc(1);h('483dd0000000');nz('report.fail')
 h('418bbf10340300');go('raw.exit')
 L('report.fail');h('bf0e000000')
 L('raw.exit');h('b83c000000 0f05 0f0b')
 AK.authority(a)
 lease(a,True)
 old=A.template
 def template(sel):
  return struct.pack('<8s6I',b'PZWRCP03',3,sel,0,0,0,0)+bytes.fromhex(A.sha((ROOT/'r28ae/fixtures/strict-v8.elf').read_bytes()))+bytes.fromhex(A.APPS[('summary','profile')[sel]][1])
 A.template=template
 try:AF.receipt_helpers(a,svc)
 finally:A.template=old
 return a.finish(),rs
def evidence():
 for n,b in AP.evidence().items():assert (ROOT/'r28ap/fixtures'/n).read_bytes()==b,n
 cat,cs,_=W.parse_base();n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha_component=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha_component=(id,v,b,size,al,k)
 assert sha_component is not None
 code,rs=recovery();comps=[(0,0,code,len(code),16,0),cs[2],sha_component]
 elf=W.linked(comps,rs)
 return {'recovery-outcome.elf':elf,'recovery-outcome.pzs':W.wire(cat,comps,rs),'recovery-outcome.hex':(elf.hex(' ')+'\n').encode()}
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  q=out/n;q.write_bytes(b);q.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),A.sha(b))
if __name__=='__main__':build(Path(sys.argv[1]))
