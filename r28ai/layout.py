"""Literal native atomic session bundle publisher and independent inspector."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
s=importlib.util.spec_from_file_location('capture_prior',ROOT/'r28ah/layout.py')
AH=importlib.util.module_from_spec(s);s.loader.exec_module(AH)
AG,AF,A,W,u=AH.AG,AH.AF,AH.A,AH.W,AH.u
def publisher(apps):
 a=W.Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);ja=lambda x:j('0f87',x);jb=lambda x:j('0f82',x);jae=lambda x:j('0f83',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def sc(n):h('b8'+u(n).hex()+' 0f05')
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 def put(off,v):h('41c747'+f'{off:02x}'+u(v).hex())
 def fd(off):h('418b7f'+f'{off:02x}')
 # +0 deadline; +8/+c producer/consumer PID; +10/+14 memfds;
 # +18/+1c workflow pipe; +20/+24 report pipe; +28 signalfd;
 # +2c wait status; +30 exit status; +34 supervisor PID; +38 selector;
 # +3c timeout seconds; +40 signal mask; +48 child mask;
 # +50 sigaction; +70 clock; +80 stat; +120 signalfd record;
 # +1a0 pollfds; +1b0 remaining report bytes; +1c0 argv, +1e0 env.
 h('48833c2404');nz('early.usage');h('4c8b642410 4c8b6c2418 4c8b742420 4881ec00200200 4989e7 fc 4c89ff 31c0 b900020000 f348ab 4d89b700060000')
 h('4c89e6');j('488d3d','s.summary');call('equal');h('85c0');nz('selector.ok')
 h('4c89e6');j('488d3d','s.profile');call('equal');h('85c0');z('usage');put(0x38,1)
 L('selector.ok');h('410fb65500 83ea31 83fa08');ja('usage');h('31c0')
 L('parse');h('410fb65500 85d2');z('parsed');h('83ea30 83fa09');ja('usage');h('6bc00a 01d0 3d100e0000');ja('usage');h('49ffc5');go('parse')
 L('parsed');h('4189473c')
 L('validate.name');h('498bb700060000 31c9')
 L('name.next');h('0fb606 85c0');z('name.done');h('83f940');jae('usage')
 h('3c30');jb('name.punct');h('3c39');j('0f86','name.valid')
 h('3c41');jb('name.punct');h('3c5a');j('0f86','name.valid')
 h('3c61');jb('name.punct');h('3c7a');j('0f86','name.valid')
 L('name.punct');h('85c9');z('usage')
 for v in ('2d','2e','5f'):h('3c'+v);z('name.valid')
 go('usage')
 L('name.valid');h('ffc1 48ffc6');go('name.next')
 L('name.done');h('85c9');z('usage')
 for i in range(4):
  h('bf'+u(i).hex()+' be01000000 31d2');sc(72);h('4885c0');neg('usage')
 h('bf04000000 be03000000 31d2');sc(72);h('4885c0');neg('usage')
 h('a903002000');nz('usage') # O_ACCMODE or O_PATH not permitted
 h('bf04000000 498db780000000');sc(5);h('4885c0');nz('usage')
 h('418b8798000000 89c2 2500f00000 3d00400000');nz('usage')
 h('f7c212000000');nz('usage') # no group/other writable directory
 sc(107);h('413b879c000000');nz('usage');h('41898730060000 498b8780000000 49898738060000')
 # FD4 is explicit directory authority, never inherited by either application.
 h('bf04000000 be02000000 ba01000000');sc(72);h('4885c0');nz('io')
 h('bf04000000 be01000000 31d2');sc(72);h('83f801');nz('io')
 h('bf05000000 beffffffff 31d2');sc(436);h('4885c0');nz('io')
 # Block SIGINT, SIGTERM, SIGCHLD; restore other inherited mask bits in children.
 h('49c7474002400100 31ff 498d7740 498d5748 41ba08000000');sc(14);h('4885c0');nz('io')
 h('49816748fdbffeff') # clear the three bits in child restore mask
 for signum in (2,15,17,13):
  if signum==13:h('49c7475001000000')
  h('bf'+u(signum).hex()+' 498d7750 31d2 41ba08000000');sc(13);h('4885c0');nz('io')
 h('bfffffffff 498d7740 ba08000000 41ba00080800');sc(289);h('4885c0');neg('io');h('41894728 418987a0010000 6641c787a40100000100')
 sc(39);h('41894734')
 call('now');h('4885c0');neg('io');h('418b4f3c 4869c900ca9a3b 4801c8');j('0f80','io');h('498907')
 call('name.stat');h('4885c0');z('duplicate');h('4883f8fe');nz('io')
 # Stage only embedded exact reviewed bytes, seal before any child starts.
 j('488d3d','s.producer');j('488d35','elf.producer');h('ba'+u(len(apps['producer'])).hex());call('seal');h('85c0');neg('io');h('41894710')
 h('41837f3800');nz('stage.profile');j('488d3d','s.summary');j('488d35','elf.summary');h('ba'+u(len(apps['summary'])).hex());go('stage.consumer')
 L('stage.profile');j('488d3d','s.profile');j('488d35','elf.profile');h('ba'+u(len(apps['profile'])).hex())
 L('stage.consumer');call('seal');h('85c0');neg('io');h('41894714')
 # Capture producer only into dedicated kernel pipe. Nonblocking reader,
 # blocking writer; do not change borrowed stdout or display flags.
 h('498d7f18 be00000800');sc(293);h('4885c0');nz('io')
 fd(0x18);h('be04000000 ba00080000');sc(72);h('4885c0');nz('io')
 call('guard');sc(57);h('4885c0');neg('io');z('child.producer');h('41894708')
 for off in (0x10,0x1c):fd(off);sc(3)
 h('4531f6')
 L('capture');call('guard');fd(0x18);h('4b8db43700100000 baf1ff0000 4429f2');z('large')
 sc(0);h('4883f8fc');z('capture');h('4883f8f5');z('capture.wait');h('4885c0');neg('io');z('capture.eof')
 h('4101c6');go('capture')
 L('capture.wait');h('418b4718 418987a8010000 6641c787ac0100000100 498dbfa0010000 be02000000 ba32000000');sc(7);h('4883f8fc');z('capture');h('4885c0');neg('io');go('capture')
 L('capture.eof');h('4589b7c00e0000');fd(0x18);sc(3)
 L('producer.wait');call('guard');h('498d7f08');call('reap');h('83f8fe');z('io');h('83f8ff');z('producer.pending');h('85c0');nz('producer.fail');go('producer.admitted')
 L('producer.pending');h('498dbfa0010000 be01000000 ba32000000');sc(7);h('4883f8fc');z('producer.wait');h('4885c0');neg('io');go('producer.wait')
 L('producer.admitted');call('guard')
 # Exactly captured bytes written to sealed memfd and rewound, no path.
 j('488d3d','s.source');h('498db700100000 418b97c00e0000');call('seal');h('85c0');neg('io');h('41894718 89c7 31f6 31d2');sc(8);h('4885c0');nz('io')
 h('498d7f20 be00000800');sc(293);h('4885c0');nz('io');call('guard')
 sc(57);h('4885c0');neg('io');z('child.consumer');h('4189470c')
 for off in (0x14,0x18,0x24):fd(off);sc(3)
 for i in (0,3):h('bf'+u(i).hex());sc(3)
 L('consumer.wait');call('guard');h('498d7f0c');call('reap');h('83f8fe');z('io');h('83f8ff');z('consumer.pending');h('85c0');nz('consumer.fail');go('admit')
 L('consumer.pending');h('498dbfa0010000 be01000000 ba32000000');sc(7);h('4883f8fc');z('consumer.wait');h('4885c0');neg('io');go('consumer.wait')
 L('admit');call('guard');fd(0x20);h('be1b540000 498d9718060000');sc(16);h('4885c0');nz('io')
 h('418b8718060000 85c0');z('io');h('3d00020000');ja('io');h('4531f6')
 L('report.read');call('guard');fd(0x20);h('4b8db43780080000 418b9718060000 4429f2');sc(0)
 h('4883f8fc');z('report.read');h('4885c0');j('0f8e','io');h('4101c6 453bb718060000');ja('io');nz('report.read')
 fd(0x20);sc(3);call('guard')
 # Canonical v3 receipt; exact frozen producer/consumer identities.
 h('41837f3800');nz('receipt.profile');j('488d35','receipt.summary');go('receipt.copy')
 L('receipt.profile');j('488d35','receipt.profile.template')
 L('receipt.copy');h('498dbf00080000 b960000000 f3a4 418b8718060000 41898718080000')
 h('498dbf80080000 89c6 498d9760080000');svc(2);h('85c0');nz('io')
 h('4181871806000080000000');call('receipt.valid');h('85c0');z('io');call('guard')
 # Recompute actual captured stream metrics and canonical replay proof.
 def movd(off,n):h('41c787'+u(off,n).hex())
 def store(off):h('418987'+u(off).hex())
 def load(off):h('418b87'+u(off).hex())
 def jbe(x):j('0f86',x)
 h('458bb7c00e0000 4489f0 31d2 b915000000 f7f1 85d2');nz('syntax')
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
 # Build one bounded bundle in private memory: header, receipt, CSV, proof.
 call('guard');h('48b8'+b'PZWSES01'.hex()+' 49898700100100')
 movd(0x11008,1);load(0x80c);store(0x1100c);load(0x618);store(0x11010)
 load(0xec0);store(0x11014);movd(0x11018,128);movd(0x1101c,0)
 h('498dbf20100100 498db700080000 418b8f18060000 f3a4')
 h('498db700100000 418b8fc00e0000 f3a4 498db7000f0000 b980000000 f3a4')
 h('498db700100100 4829f7 89fa 4189bf18060000')
 # Owner-only anonymous inode under explicitly granted directory FD4.
 h('bf04000000');j('488d35','s.dot');h('ba01004900 41ba80010000');sc(257)
 h('4885c0');neg('io');h('41898714060000 89c7 be80010000');sc(91);h('4885c0');nz('io')
 call('file.stat');h('4885c0');nz('io');call('shape');h('85c0');z('io')
 h('4983bf9000000000');nz('io');h('4983bfb000000000');nz('io')
 h('498b8780000000 493b8738060000');nz('io');call('pin.stat')
 # Frozen write_all cap 65536: write in at most two exact requests.
 load(0x618);h('3d00000100');jbe('stage.single')
 h('418bbf14060000 498db700100100 ba00000100');svc(1);h('483d00000100');nz('io');call('guard')
 h('418bbf14060000 498db700100200 418b9718060000 81ea00000100');svc(1)
 h('418b8f18060000 81e900000100 39c8');nz('io');go('stage.written')
 L('stage.single');h('418bbf14060000 498db700100100 418b9718060000');svc(1);h('413b8718060000');nz('io')
 L('stage.written')
 call('guard');h('418bbf14060000');sc(74);h('4885c0');nz('io')
 call('file.stat');h('4885c0');nz('io');call('identity');h('85c0');z('io');h('4983bf9000000000');nz('io')
 call('guard')
 # Atomic namespace commit. EEXIST never replaces. After link, never unlink.
 h('418bbf14060000');j('488d35','s.empty');h('ba04000000 4d8b9700060000 41b800100000');sc(265)
 h('4883f8ef');z('duplicate');h('4885c0');nz('io')
 # Post-commit: sync inode metadata and directory even if cancellation is pending.
 call('verify.name');h('85c0');z('uncertain')
 h('418bbf14060000');sc(74);h('4885c0');nz('uncertain')
 h('bf04000000');sc(74);h('4885c0');nz('uncertain')
 call('verify.name');h('85c0');z('uncertain');h('31ff');go('exit')
 # Native child setup, no new executable path, no inherited ambient environment.
 L('child.consumer');call('child.common')
 for off,dest in ((0x18,0),(0x24,1)):
  fd(off);h('be'+u(dest).hex()+' 31d2');sc(292);h('83f8'+f'{dest:02x}');nz('child.fail')
 h('bf03000000');sc(3)
 j('488d05','s.consumer.argv');h('498987c0010000');fd(0x14);go('child.exec')
 L('child.producer');call('child.common')
 fd(0x1c);h('be01000000 31d2');sc(292);h('83f801');nz('child.fail')
 j('488d05','s.producer.argv');h('498987c0010000');j('488d05','s.fd');h('498987c8010000');fd(0x10)
 L('child.exec');j('488d35','s.empty');h('498d97c0010000 4d8d97e0010000 41b800100000');sc(322)
 L('child.fail');h('bf7f000000');go('exit')
 L('child.common');h('bf04000000');sc(3);h('4885c0');nz('child.fail')
 # SIGKILL on parent death and verify race; restore child mask after prctl.
 h('bf01000000 be09000000 31d2 4531d2 4531c0');sc(157);h('4885c0');nz('child.fail')
 sc(110);h('413b4734');nz('child.fail')
 h('bf02000000 498d7748 31d2 41ba08000000');sc(14);h('4885c0');nz('child.fail');h('c3')
 # Fail closed, terminate only unreaped owned PIDs; cleanup has separate 2s budget.
 L('usage');h('bf01000000');go('fail')
 L('io');h('bf03000000');go('fail')
 L('timeout');h('bf04000000');go('fail')
 L('large');h('bf02000000');go('fail')
 L('syntax');h('bf09000000');go('fail')
 L('mismatch');h('bf09000000');go('fail')
 L('duplicate');h('bf07000000');go('fail')
 L('uncertain');h('bf08000000');go('fail')
 L('producer.fail');h('bf05000000');go('fail')
 L('consumer.fail');h('bf06000000');go('fail')
 L('cancel.int');h('bf82000000');go('fail')
 L('cancel.term');h('bf8f000000')
 L('fail');h('41897f30 41837f0800');nz('kill.children');h('41837f0c00');z('cleanup.done')
 L('kill.children')
 for off in (8,12):
  fd(off);h('85ff');z('kill.skip.'+str(off));h('be09000000');sc(62);L('kill.skip.'+str(off))
 call('now');h('4885c0');neg('cleanup.bad');h('480500943577 498907')
 L('cleanup.wait')
 for off in (8,12):
  h('498d7f'+f'{off:02x}');call('reap');h('83f8fe');z('cleanup.bad')
 h('41837f0800');nz('cleanup.pending');h('41837f0c00');z('cleanup.done')
 L('cleanup.pending');call('now');h('4885c0');neg('cleanup.bad');h('493b07');jae('cleanup.bad')
 # nanosleep 20 ms, signal mask remains blocked.
 h('49c7477000000000 49c74778002d3101 498d7f70 31f6');sc(35);go('cleanup.wait')
 L('cleanup.bad');put(0x30,3)
 L('cleanup.done');fd(0x30);go('exit')
 L('early.usage');h('bf01000000')
 L('exit');sc(60);h('0f0b')
 # Internal helpers, fixed absolute monotonic cutoff, nonblocking signal read.
 L('guard');fd(0x28);h('498db720010000 ba80000000');sc(0)
 h('4883f8f5');z('guard.time');h('4883f8fc');z('guard.time');h('483d80000000');nz('io')
 h('418b8720010000 83f802');z('cancel.int');h('83f80f');z('cancel.term')
 L('guard.time');call('now');h('4885c0');neg('io');h('493b07');jae('timeout');h('c3')
 L('now');h('bf01000000 498d7770');sc(228);h('4885c0');nz('now.bad')
 h('498b4770 4869c000ca9a3b 49034778 c3')
 L('now.bad');h('48c7c0ffffffff c3')
 # rdi points to PID slot; zero is already reaped. -1 pending, -2 failure.
 L('reap');h('4989fc 8b3f 85ff');z('reap.zero')
 h('498d772c ba01000000 4531d2');sc(61);h('4885c0');z('reap.pending');neg('reap.error')
 h('41c7042400000000 418b472c c3')
 L('reap.error');h('4883f8fc');z('reap.pending');h('b8feffffff c3')
 L('reap.pending');h('b8ffffffff c3')
 L('reap.zero');h('31c0 c3')
 # rdi name, rsi source, edx size; return sealed fd or -1. CLOEXEC.
 L('seal');h('4989f4 4189d5 be03000000');sc(319);h('4885c0');neg('seal.bad')
 # The frozen write_all ABI caps one request at 65536 bytes. The
 # maximum same-session bundle is slightly larger, so split explicitly.
 h('4189c6 4181fd00000100');j('0f86','seal.single')
 h('4489f7 4c89e6 ba00000100');svc(1);h('483d00000100');nz('seal.close')
 h('4489f7 498db42400000100 4489ea 81ea00000100');svc(1)
 h('4489e9 81e900000100 4839c8');nz('seal.close');go('seal.apply')
 L('seal.single');h('4489f7 4c89e6 4489ea');svc(1);h('4c39e8');nz('seal.close')
 L('seal.apply');h('4489f7 be09040000 ba0f000000');sc(72);h('4885c0');nz('seal.close')
 h('4489f7 be0a040000 31d2');sc(72);h('83f80f');nz('seal.close');h('4489f0 c3')
 L('seal.close');h('4489f7');sc(3)
 L('seal.bad');h('b8ffffffff c3')
 # Stat helpers reuse +80 scratch. Shape checks exact owner-only regular.
 L('name.stat');h('bf04000000 498bb700060000 498d9780000000 41ba00010000');sc(262);h('c3')
 L('file.stat');h('418bbf14060000 498db780000000');sc(5);h('c3')
 L('shape');h('4181bf9800000080810000');nz('stat.bad')
 h('418b879c000000 413b8730060000');nz('stat.bad');h('b801000000 c3')
 L('pin.stat');h('498b8780000000 49898720060000 498b8788000000 49898728060000 c3')
 L('identity');call('shape');h('85c0');z('stat.bad')
 h('498b8780000000 493b8720060000');nz('stat.bad');h('498b8788000000 493b8728060000');nz('stat.bad')
 h('498b87b0000000 418b9718060000 4839d0');nz('stat.bad');h('b801000000 c3')
 L('verify.name');call('name.stat');h('4885c0');nz('stat.bad');call('identity');h('85c0');z('stat.bad')
 h('4983bf9000000001');nz('stat.bad');h('b801000000 c3')
 L('stat.bad');h('31c0 c3')
 L('equal');h('8a06 3a07');nz('equal.no');h('84c0');z('equal.yes');h('48ffc6 48ffc7');go('equal')
 L('equal.no');h('31c0 c3')
 L('equal.yes');h('b801000000 c3')
 for n,b in [('summary',b'summary\0'),('profile',b'profile\0'),('producer',b'pz-inventory-v8\0'),('producer.argv',b'inventory-tally\0'),('consumer.argv',b'inventory-consumer\0'),('fd',b'fd\0'),('empty',b'\0')]:
  L('s.'+n);a.b.extend(b)
 L('s.source');a.b.extend(b'pz-captured-csv\0')
 L('s.dot');a.b.extend(b'.\0')
 old=A.template
 def template(sel):
  return struct.pack('<8s6I',b'PZWRCP03',3,sel,0,0,0,0)+bytes.fromhex(A.sha(apps['producer']))+bytes.fromhex(A.sha(apps[('summary','profile')[sel]]))
 A.template=template
 try:AF.receipt_helpers(a,svc)
 finally:A.template=old
 for n,b in apps.items():L('elf.'+n);a.b.extend(b)
 return a.finish(),rs
def inspector():
 a=W.Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);jb=lambda x:j('0f82',x);ja=lambda x:j('0f87',x);jae=lambda x:j('0f83',x);jbe=lambda x:j('0f86',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 def movd(off,n):h('41c787'+u(off,n).hex())
 def store(off):h('418987'+u(off).hex())
 def load(off):h('418b87'+u(off).hex())
 # Frame +800 v3 receipt, +e00 digest, +e40 parsed numbers,
 # +e80 computed 13 dwords, +ec0 CSV byte count, +f00 result,
 # +1000..+10fff raw CSV (65536 B). Only initialized bytes are hashed.
 h('48833c2401');nz('bad');h('4881ec00200200 4989e7 fc 4c89ff 31c0 b900020000 f348ab')
 h('49c7475001000000 bf0d000000 498d7750 31d2 41ba08000000 b80d000000 0f05 4885c0');nz('io')
 h('4531f6')
 L('bundle.read');h('31ff 4b8db43700100100 ba11030100 4429f2');z('bad')
 h('31c0 0f05 4883f8fc');z('bundle.read');h('4885c0');neg('io');z('bundle.eof');h('4101c6');go('bundle.read')
 L('bundle.eof');h('4181fe21010000');jb('bad')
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
 h('bf01000000 498db7000f0000 ba80000000');svc(1);h('3d80000000');nz('io')
 h('31ff');go('exit')
 L('syntax');L('mismatch');L('bad');h('bf01000000');go('exit')
 L('io');h('bf03000000');go('exit')
 L('exit');h('b83c000000 0f05 0f0b')
 old=A.template
 def template(sel):
  return struct.pack('<8s6I',b'PZWRCP03',3,sel,0,0,0,0)+bytes.fromhex(A.sha((ROOT/'r28ae/fixtures/strict-v8.elf').read_bytes()))+bytes.fromhex(A.APPS[('summary','profile')[sel]][1])
 A.template=template
 try:AF.receipt_helpers(a,svc)
 finally:A.template=old
 return a.finish(),rs
def evidence():
 for n,b in AH.evidence().items():assert (ROOT/'r28ah/fixtures'/n).read_bytes()==b,n
 apps=A.inputs();apps['producer']=(ROOT/'r28ae/fixtures/strict-v8.elf').read_bytes()
 cat,cs,_=W.parse_base();n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha_component=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha_component=(id,v,b,size,al,k)
 assert sha_component is not None
 out={}
 for name,(code,rs) in [('bundle-publisher',publisher(apps)),('bundle-inspect',inspector())]:
  comps=[(0,0,code,len(code),16,0),cs[2],sha_component];elf=W.linked(comps,rs)
  out[name+'.elf']=elf;out[name+'.pzs']=W.wire(cat,comps,rs);out[name+'.hex']=(elf.hex(' ')+'\n').encode()
 return out
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  q=out/n;q.write_bytes(b);q.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),A.sha(b))
if __name__=='__main__':build(Path(sys.argv[1]))
