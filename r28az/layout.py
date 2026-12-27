"""Literal native sealed resync supervision, actual owned-child wait statuses."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('prior_verifier',ROOT/'r28ay/layout.py')
AR=importlib.util.module_from_spec(spec);spec.loader.exec_module(AR)
A,W,u=AR.A,AR.W,AR.u
AS=AR.AS
PINS={'recover': ('r28ax/fixtures/envelope-resync-outcome.elf', 'c11372951a442b0839cf4ba99774b2e0e64c6a3d43a2cdf5eefca2fea5481c7c'), 'verify': ('r28ay/fixtures/resync-outcome-verify.elf', '90fa174fedd09056b097d2b5a4dc62747a472818b7faa977b351ae0b4be2a703')}
def supervisor(apps):
 a=W.Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);jb=lambda x:j('0f82',x);ja=lambda x:j('0f87',x);jae=lambda x:j('0f83',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def sc(n):h('b8'+u(n).hex()+' 0f05')
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 def put(off,v):h('41c787'+u(off,v).hex())
 def load(off):h('418b87'+u(off).hex())
 def store(off):h('418987'+u(off).hex())
 def fd(off):h('418bbf'+u(off).hex())
 def addr(reg,off):h({'rsi':'498db7','rdi':'498dbf','rdx':'498d97','rax':'498d87'}[reg]+u(off).hex())
 # Stack: original R28-AS controls; +270 third directory identity,
 # +300 child argv, +350 empty environment, +600 receipt, +800 JSON,
 # +1000 envelope. Caller arguments copied before sealing.
 h('48833c2409');nz('early.usage')
 h('4989e0 4881ec00200000 4989e7 fc 4c89ff 31c0 b900040000 f348ab')
 for i in range(1,8):
  h('498b40'+f'{i*8+8:02x}'+' 498987'+u(0x300+i*8).hex())
 # argv name/token/historical/stored name/hash/device/inode.
 for i in (1,4):
  h('498bb7'+u(0x300+i*8).hex()+' 31c9')
  L('name.next.'+str(i));h('0fb606 85c0');z('name.done.'+str(i));h('83f940');jae('usage')
  h('3c30');jb('name.punct.'+str(i));h('3c39');j('0f86','name.ok.'+str(i))
  h('3c41');jb('name.punct.'+str(i));h('3c5a');j('0f86','name.ok.'+str(i))
  h('3c61');jb('name.punct.'+str(i));h('3c7a');j('0f86','name.ok.'+str(i))
  L('name.punct.'+str(i));h('85c9');z('usage')
  for v in ('2d','2e','5f'):h('3c'+v);z('name.ok.'+str(i))
  go('usage')
  L('name.ok.'+str(i));h('48ffc6 ffc1');go('name.next.'+str(i))
  L('name.done.'+str(i));h('85c9');z('usage')
 for i in (2,5):
  h('498bb7'+u(0x300+i*8).hex()+' b940000000')
  L('hex.next.'+str(i));h('0fb606 83e830 83f809');j('0f86','hex.ok.'+str(i))
  h('83e827 83f80a');jb('usage');h('83f80f');ja('usage')
  L('hex.ok.'+str(i));h('48ffc6 ffc9');nz('hex.next.'+str(i));h('803e00');nz('usage')
 for i in (3,6,7):
  h('498bb7'+u(0x300+i*8).hex());call('parse64')
  if i==3:h('483dffff0000');ja('usage')
 h('498b7048 0fb606 83e831 83f808');ja('usage');h('31c0')
 L('seconds');h('0fb616 85d2');z('seconds.done');h('83ea30 83fa09');ja('usage');h('6bc00a 01d0 3d100e0000');ja('usage');h('48ffc6');go('seconds')
 L('seconds.done');store(0x3c)
 # Admit explicit output and three independent directory authorities.
 h('bf01000000 be03000000 31d2');sc(72);h('4885c0');neg('usage')
 h('a900082000');nz('usage');h('83e003');z('usage');h('83f803');z('usage')
 h('bf01000000');addr('rsi',0x80);sc(5);h('4885c0');nz('usage')
 load(0x98);h('2500f00000 3d00100000');nz('usage')
 sc(107);store(0x208)
 for f,off in ((4,0x210),(5,0x220),(6,0x270)):
  h('bf'+u(f).hex());call('dir.stat');h('85c0');z('usage')
  for src,dst in ((0x80,off),(0x88,off+8)):h('498b87'+u(src).hex()+' 498987'+u(dst).hex())
 h('498b8710020000 493b8720020000');nz('dirs.distinct');h('498b8718020000 493b8728020000');z('usage')
 L('dirs.distinct')
 for off in (0x210,0x220):
  h('498b8770020000 493b87'+u(off).hex());nz('storage.distinct.'+str(off))
  h('498b8778020000 493b87'+u(off+8).hex());z('usage')
  L('storage.distinct.'+str(off))
 h('bf07000000 beffffffff 31d2');sc(436);h('4885c0');nz('io')
 # Occupy 0,2,3 with CLOEXEC directory duplicates: parents never use
 # caller's unrelated descriptors; all internal allocation >=6, no dup collision.
 for i in (0,2,3):
  h('bf04000000 be'+u(i).hex()+' ba00000800');sc(292);h('83f8'+f'{i:02x}');nz('io')
 # Signal setup and absolute CLOCK_MONOTONIC deadline.
 h('49c7474002400100 31ff 498d7740 498d5748 41ba08000000');sc(14);h('4885c0');nz('io')
 h('49816748fdbffeff')
 for signum in (2,15,17,13):
  if signum==13:h('49c7475001000000')
  h('bf'+u(signum).hex()+' 498d7750 31d2 41ba08000000');sc(13);h('4885c0');nz('io')
 h('bfffffffff 498d7740 ba08000000 41ba00080800');sc(289);h('4885c0');neg('io')
 store(0x28);store(0x1a0);h('6641c787a40100000100')
 sc(39);store(0x34)
 call('now');h('4885c0');neg('io');h('418b4f3c 4869c900ca9a3b 4801c8');j('0f80','io');h('498907')
 # Both exact embedded executables sealed before any recovery child.
 for name,off in (('recover',0x10),('verify',0x14)):
  j('488d3d','mem.'+name);j('488d35','elf.'+name);h('ba'+u(len(apps[name])).hex());call('seal');h('85c0');neg('io');store(off)
 put(0x38,0);put(0x1b4,337);addr('rax',0x600);h('498987b8010000');call('invoke')
 load(0x1b0);h('3d50010000');nz('producer.fail')
 load(0x2c);store(0x200);h('85c0');z('raw.ok')
 for v in (3,7,8,9,10,13):h('3d'+u(v<<8).hex());z('raw.ok')
 go('producer.fail')
 L('raw.ok')
 # Convert actual raw wait status (not caller input) to canonical decimal.
 load(0x200);addr('rdi',0x24f);h('c60700 b90a000000')
 L('decimal');h('31d2 f7f1 80c230 48ffcf 8817 85c0');nz('decimal');h('4989bf50020000')
 # Seal the exact complete receipt as independent verifier stdin.
 j('488d3d','mem.receipt');addr('rsi',0x600);h('ba50010000');call('seal');h('85c0');neg('io');store(0x18)
 h('89c7 31f6 31d2');sc(8);h('4885c0');nz('io')
 put(0x38,1);put(0x1b4,1025);addr('rax',0x800);h('498987b8010000');call('invoke')
 load(0x2c);store(0x204)
 load(0x200);h('85c0');nz('verify.nonzero')
 load(0x204);h('85c0');nz('verifier.fail');put(0x30,0);go('verify.ok')
 L('verify.nonzero');load(0x204);h('3d000a0000');nz('verifier.fail');put(0x30,10)
 L('verify.ok');load(0x1b0);h('85c0');z('verifier.fail');h('3d00040000');ja('verifier.fail')
 # A trusted pinned verifier writes exactly one canonical line, require newline last.
 load(0x1b0);h('ffc8 4180bc07000800000a');nz('verifier.fail')
 call('dirs.check');h('85c0');z('verifier.fail');call('guard')
 # PZRSSUP1: 96-byte header, exact 336-byte receipt, exact verifier JSON,
 # SHA-256 over header and payload. Record includes both raw child statuses.
 h('48b8'+b'PZRSSUP1'.hex()+' 49898700100000')
 put(0x1008,1);put(0x100c,96);load(0x200);store(0x1010);load(0x204);store(0x1014);put(0x1018,336);load(0x1b0);store(0x101c)
 for name,off in (('recover',0x1020),('verify',0x1040)):
  j('488d35','sha.'+name);addr('rdi',off);h('b920000000 f3a4')
 addr('rsi',0x600);addr('rdi',0x1060);h('b950010000 f3a4')
 addr('rsi',0x800);load(0x1b0);h('89c1 f3a4 4989fa');addr('rax',0x1000);h('4929c2 4489d6 4989fa');addr('rdi',0x1000);h('4c89d2');svc(2);h('85c0');nz('io')
 load(0x1b0);h('05d0010000');store(0x260);store(0x264)
 # Stage validated complete bounded envelope into private pipe.
 addr('rdi',0x20);h('be00000800');sc(293);h('4885c0');nz('io')
 fd(0x24);addr('rsi',0x1000);h('418b9760020000');svc(1);h('413b8760020000');nz('io')
 fd(0x24);sc(3);h('4885c0');nz('io')
 put(0x1a8,1);h('6641c787ac0100000400')
 L('publish');call('guard');addr('rdi',0x1a0);h('be02000000 ba32000000');sc(7);h('4883f8fc');z('publish');h('4885c0');neg('delivery');z('publish')
 call('guard');h('664183bfae01000000');z('publish')
 fd(0x20);h('31f6 ba01000000 4531d2 458b8764020000 41b902000000');sc(275)
 h('4883f8fc');z('publish');h('4883f8f5');z('publish');h('4885c0');neg('delivery');z('delivery')
 h('413b8764020000');ja('delivery');h('41298764020000');nz('publish')
 call('guard');fd(0x30);go('exit')
 # Invoke exact approved stage, using bounded nonblocking private read and
 # actual wait4 of sole owned child. Parent never trusts caller process status.
 L('invoke');call('dirs.check');h('85c0');z('io');call('guard')
 addr('rdi',0x20);h('be00000800');sc(293);h('4885c0');nz('io')
 fd(0x20);h('be04000000 ba00080000');sc(72);h('4885c0');nz('io')
 call('guard');sc(57);h('4885c0');neg('io');z('child');store(8)
 fd(0x24);sc(3);h('4885c0');nz('io')
 put(0x1b0,0);load(0x20);store(0x1a8);h('6641c787ac0100000100')
 L('capture');call('guard');fd(0x20);h('498bb7b8010000 418b8fb0010000 4801ce 418b97b4010000 29ca');z('stage.fail')
 sc(0);h('4883f8fc');z('capture');h('4883f8f5');z('capture.wait');h('4885c0');neg('io');z('capture.eof')
 h('410187b0010000');go('capture')
 L('capture.wait');addr('rdi',0x1a0);h('be02000000 ba32000000');sc(7);h('4883f8fc');z('capture');h('4885c0');neg('io');go('capture')
 L('capture.eof');fd(0x20);sc(3);h('4885c0');nz('io')
 L('wait');call('guard');call('reap');h('83f8fe');z('io');h('83f8ff');nz('wait.done')
 addr('rdi',0x1a0);h('be01000000 ba32000000');sc(7);h('4883f8fc');z('wait');h('4885c0');neg('io');go('wait')
 L('wait.done');call('guard');h('c3')
 L('stage.fail');load(0x38);h('85c0');z('producer.fail');go('verifier.fail')
 L('child')
 # Parent-death kill, race check, child restores pre-existing other signal mask.
 h('bf01000000 be09000000 31d2 4531d2 4531c0');sc(157);h('4885c0');nz('child.fail')
 sc(110);h('413b4734');nz('child.fail')
 h('bf02000000');addr('rsi',0x48);h('31d2 41ba08000000');sc(14);h('4885c0');nz('child.fail')
 fd(0x24);h('be01000000 31d2');sc(292);h('83f801');nz('child.fail')
 # All internal fds CLOEXEC; only fd1,4,5,6 (plus verifier input FD0) survive.
 load(0x38);h('85c0');nz('child.verify')
 j('488d05','argv.recover');h('49898700030000');fd(0x10);go('child.args')
 L('child.verify');fd(0x18);h('31f6 31d2');sc(292);h('85c0');nz('child.fail')
 j('488d05','argv.verify');h('49898700030000 498b8750020000 49898740030000');fd(0x14)
 L('child.args')
 j('488d35','empty');addr('rdx',0x300);h('4d8d9750030000 41b800100000');sc(322)
 L('child.fail');h('bf7f000000');go('exit')
 # Directory identity validation independent of child, no target sync or lock.
 L('dir.stat');h('be03000000 31d2');sc(72);h('4885c0');neg('dir.bad');h('a903002000');nz('dir.bad')
 addr('rsi',0x80);sc(5);h('4885c0');nz('dir.bad')
 load(0x98);h('89c2 2500f00000 3d00400000');nz('dir.bad');h('f7c212000000');nz('dir.bad')
 load(0x9c);h('413b8708020000');nz('dir.bad');h('b801000000 c3')
 L('dir.bad');h('31c0 c3')
 L('dirs.check')
 for f,off in ((4,0x210),(5,0x220),(6,0x270)):
  h('bf'+u(f).hex());call('dir.stat');h('85c0');z('dir.bad')
  for src,dst in ((0x80,off),(0x88,off+8)):h('498b87'+u(src).hex()+' 493b87'+u(dst).hex());nz('dir.bad')
 h('b801000000 c3')
 # Deadline and cancellation guards, owned-child cleanup only.
 L('guard');fd(0x28);addr('rsi',0x120);h('ba80000000');sc(0)
 h('4883f8f5');z('guard.time');h('4883f8fc');z('guard.time');h('483d80000000');nz('io')
 load(0x120);h('83f802');z('cancel.int');h('83f80f');z('cancel.term')
 L('guard.time');call('now');h('4885c0');neg('io');h('493b07');jae('timeout');h('c3')
 L('now');h('bf01000000 498d7770');sc(228);h('4885c0');nz('now.bad')
 h('498b4770 4869c000ca9a3b 49034778 c3')
 L('now.bad');h('48c7c0ffffffff c3')
 L('reap');fd(8);h('85ff');z('reap.zero');addr('rsi',0x2c);h('ba01000000 4531d2');sc(61)
 h('4885c0');z('reap.pending');neg('reap.error');h('413b4708');nz('reap.bad');put(8,0)
 L('reap.zero');h('31c0 c3')
 L('reap.error');h('4883f8fc');z('reap.pending');h('4883f8f6');nz('reap.bad');put(8,0)
 L('reap.bad');h('b8feffffff c3')
 L('reap.pending');h('b8ffffffff c3')
 L('parse64');h('0fb606 83e830 83f809');ja('usage');h('85c0');nz('parse64.more')
 h('807e0100');nz('usage');h('c3')
 L('parse64.more');h('b90a000000')
 L('parse64.loop');h('48ffc6 440fb60e 4585c9');z('parse64.end')
 h('4183e930 4183f909');ja('usage')
 h('48f7e1 4885d2');nz('usage');h('4c01c8');jb('usage');go('parse64.loop')
 L('parse64.end');h('c3')
 L('usage');h('bf01000000');go('fail')
 L('io');h('bf03000000');go('fail')
 L('timeout');h('bf04000000');go('fail')
 L('producer.fail');h('bf05000000');go('fail')
 L('verifier.fail');h('bf06000000');go('fail')
 L('delivery');h('bf0e000000');go('fail')
 L('cancel.int');h('bf82000000');go('fail')
 L('cancel.term');h('bf8f000000')
 L('fail');h('41897f30');fd(8);h('85ff');z('cleanup.done')
 h('be09000000');sc(62);call('now');h('4885c0');neg('cleanup.bad');h('480500943577 498907')
 L('cleanup.wait');call('reap');h('83f8fe');z('cleanup.bad');load(8);h('85c0');z('cleanup.done')
 call('now');h('4885c0');neg('cleanup.bad');h('493b07');jae('cleanup.bad')
 h('49c7477000000000 49c74778002d3101 498d7f70 31f6');sc(35);go('cleanup.wait')
 L('cleanup.bad');put(0x30,3)
 L('cleanup.done');fd(0x30);go('exit')
 L('early.usage');h('bf01000000')
 L('exit');sc(60);h('0f0b')
 # Exact native sealed memfd placement, write service and seal check.
 L('seal');h('4989f4 4189d5 be03000000');sc(319);h('4885c0');neg('seal.bad')
 h('4189c6 89c7 4c89e6 4489ea');svc(1);h('4c39e8');nz('seal.close')
 h('4489f7 be09040000 ba0f000000');sc(72);h('4885c0');nz('seal.close')
 h('4489f7 be0a040000 31d2');sc(72);h('83f80f');nz('seal.close');h('4489f0 c3')
 L('seal.close');h('4489f7');sc(3)
 L('seal.bad');h('b8ffffffff c3')
 for name,b in [('mem.recover',b'pz-resync-outcome\0'),('mem.verify',b'pz-outcome-verify\0'),('mem.receipt',b'pz-outcome-record\0'),('argv.recover',b'envelope-resync-outcome\0'),('argv.verify',b'resync-outcome-verify\0'),('empty',b'\0')]:L(name);a.b.extend(b)
 for name,b in apps.items():L('sha.'+name);a.b.extend(bytes.fromhex(PINS[name][1]));L('elf.'+name);a.b.extend(b)
 return a.finish(),rs
def evidence():
 for n,b in AR.evidence().items():assert (ROOT/'r28ay/fixtures'/n).read_bytes()==b,n
 apps={}
 for n,(p,pin) in PINS.items():
  b=(ROOT/p).read_bytes();assert A.sha(b)==pin;apps[n]=b
 cat,cs,_=W.parse_base();n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha=(id,v,b,size,al,k)
 assert sha is not None
 code,rs=supervisor(apps);comps=[(0,0,code,len(code),16,0),cs[2],sha]
 elf=W.linked(comps,rs)
 return {'supervised-resync.elf':elf,'supervised-resync.pzs':W.wire(cat,comps,rs),'supervised-resync.hex':(elf.hex(' ')+'\n').encode()}
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  q=out/n;q.write_bytes(b);q.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),A.sha(b))
if __name__=='__main__':build(Path(sys.argv[1]))
