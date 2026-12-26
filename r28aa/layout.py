"""Literal native receipt publisher, validator and exact-byte resync; external byte placement only."""
import importlib.util,pathlib,hashlib,sys,struct
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('frozen_layout',ROOT/'r28w/layout.py')
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
Image=W.Image;u=W.u;CAT_PIN=W.CAT_PIN
def sha(b):return hashlib.sha256(b).hexdigest()
APPS={
 'producer':('r28w/fixtures/v7.elf','fd698d3da5f3a257a95de59b823c3ac95488ab46ba806d93138a20e295c47a82'),
 'summary':('r28x/fixtures/inventory-summary.elf','7ae6bfe9e7505a8b7139afb02a1b9e27f87aebf896c72f154b271dd4fdfbdb4f'),
 'profile':('r24e/fixtures/csv-profile-v2','aeae9a2f6247be282e4dd8500d60c8db5fb1d4b693cc0eb01937be1fa6491caf'),
}
def inputs():
 result={}
 for n,(p,pin) in APPS.items():
  b=(ROOT/p).read_bytes();assert not pin or sha(b)==pin;result[n]=b
 return result
def caller(apps):
 a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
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
 h('48833c2404');nz('early.usage');h('4c8b642410 4c8b6c2418 4c8b742420 4881ec00100000 4989e7 fc 4c89ff 31c0 b900020000 f348ab')
 # +600 name ptr, +608 expected hex ptr, +610 resync flag, +614 file fd,
 # +618 length, +620 dev, +628 inode, +630 euid, +638 directory dev.
 h('4c89e6');j('488d3d','s.resync');call('equal');h('85c0');z('parse.workflow')
 h('41c7871006000001000000 4d89af00060000 4d89b708060000');put(0x3c,30);go('validate.name')
 L('parse.workflow');h('4d89b700060000')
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
 # Resync takes canonical exact expected hex, no read from untrusted stdin.
 h('4183bf1006000001');nz('preflight')
 h('498bb708060000 498dbf00080000 31c9')
 L('hex.next');h('0fb606 85c0');z('hex.done');h('81f980020000');jae('usage')
 call('nibble');h('c1e004 4189c0 48ffc6 0fb606');call('nibble')
 h('4409c0 8807 48ffc7 48ffc6 ffc1');go('hex.next')
 L('hex.done');h('85c9');z('usage');h('41898f18060000');call('receipt.valid');h('85c0');z('mismatch')
 L('preflight')
 # Workflow requires fd0..4; resync only fd4. stdout is unused in both.
 for i in range(4):
  h('4183bf1006000001');z('preflight.skip.'+str(i))
  h('bf'+u(i).hex()+' be01000000 31d2');sc(72);h('4885c0');neg('usage');L('preflight.skip.'+str(i))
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
 h('4183bf1006000001');nz('signal.init');h('bf03000000');sc(3)
 L('signal.init')
 # Block SIGINT, SIGTERM, SIGCHLD; restore other inherited mask bits in children.
 h('49c7474002400100 31ff 498d7740 498d5748 41ba08000000');sc(14);h('4885c0');nz('io')
 h('49816748fdbffeff') # clear the three bits in child restore mask
 for signum in (2,15,17,13):
  if signum==13:h('49c7475001000000')
  h('bf'+u(signum).hex()+' 498d7750 31d2 41ba08000000');sc(13);h('4885c0');nz('io')
 h('bfffffffff 498d7740 ba08000000 41ba00080800');sc(289);h('4885c0');neg('io');h('41894728 418987a0010000 6641c787a40100000100')
 sc(39);h('41894734')
 call('now');h('4885c0');neg('io');h('418b4f3c 4869c900ca9a3b 4801c8');j('0f80','io');h('498907')
 h('4183bf1006000001');z('recover')
 # Pre-existing names of any kind are refused before GUI start.
 call('name.stat');h('4885c0');z('duplicate');h('4883f8fe');nz('io')
 # Stage only embedded exact reviewed bytes, seal before any child starts.
 j('488d3d','s.producer');j('488d35','elf.producer');h('ba'+u(len(apps['producer'])).hex());call('seal');h('85c0');neg('io');h('41894710')
 h('41837f3800');nz('stage.profile');j('488d3d','s.summary');j('488d35','elf.summary');h('ba'+u(len(apps['summary'])).hex());go('stage.consumer')
 L('stage.profile');j('488d3d','s.profile');j('488d35','elf.profile');h('ba'+u(len(apps['profile'])).hex())
 L('stage.consumer');call('seal');h('85c0');neg('io');h('41894714')
 for off in (0x18,0x20):
  h('498d7f'+f'{off:02x}'+' be00000800');sc(293);h('4885c0');nz('io')
 call('guard')
 # Fork consumer first; parent records child PID before next fork.
 sc(57);h('4885c0');neg('io');z('child.consumer');h('4189470c');call('guard')
 sc(57);h('4885c0');neg('io');z('child.producer');h('41894708')
 # Parent owns neither workflow data endpoint; retain only report reader/signal fd.
 for off in (0x10,0x14,0x18,0x1c,0x24):fd(off);sc(3)
 for i in (0,3):h('bf'+u(i).hex());sc(3)
 L('supervise');call('guard')
 for off,fail in ((8,'producer.fail'),(12,'consumer.fail')):
  h('498d7f'+f'{off:02x}');call('reap');h('83f8fe');z('io');h('83f8ff');z('pending.'+str(off));h('85c0');nz(fail);L('pending.'+str(off))
 h('41837f0800');nz('wait.children');h('41837f0c00');z('admit')
 L('wait.children');h('498dbfa0010000 be01000000 ba32000000');sc(7);h('4883f8fc');z('supervise');h('4885c0');neg('io');go('supervise')
 # Both exact wait statuses zero: collect only the trusted consumer report.
 L('admit');call('guard');fd(0x20);h('be1b540000 498d9718060000');sc(16);h('4885c0');nz('io')
 h('418b8718060000 85c0');z('io');h('3d00020000');ja('io')
 h('4531f6')
 L('report.read');call('guard');fd(0x20);h('4b8db43780080000 418b9718060000 4429f2');sc(0)
 h('4883f8fc');z('report.read');h('4885c0');j('0f8e','io')
 h('4101c6 453bb718060000');ja('io');nz('report.read')
 fd(0x20);sc(3);call('guard')
 # Canonical receipt: two raw zero wait statuses, embedded approved identities,
 # exact report byte count and SHA-256 of unchanged report.
 h('41837f3800');nz('receipt.profile');j('488d35','receipt.summary');go('receipt.copy')
 L('receipt.profile');j('488d35','receipt.profile.template')
 L('receipt.copy');h('498dbf00080000 b960000000 f3a4 418b8718060000 41898718080000')
 h('498dbf80080000 89c6 498d9760080000');svc(2);h('85c0');nz('io')
 h('4181871806000080000000');call('receipt.valid');h('85c0');z('io');call('guard')
 # Anonymous staged inode, same explicitly granted directory, no fallback path.
 h('bf04000000');j('488d35','s.dot');h('ba01004900 41ba80010000');sc(257)
 h('4885c0');neg('io');h('41898714060000 89c7 be80010000');sc(91);h('4885c0');nz('io')
 call('file.stat');h('4885c0');nz('io');call('shape');h('85c0');z('io')
 h('4983bf9000000000');nz('io');h('4983bfb000000000');nz('io')
 h('498b8780000000 493b8738060000');nz('io');call('pin.stat')
 h('418bbf14060000 498db700080000 418b9718060000');svc(1);h('413b8718060000');nz('io')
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
 # Explicit recovery: exact supplied bytes, regular owner-only single-link
 # file, descriptor-relative nofollow, no creation/replacement/byte mutation.
 L('recover');call('guard')
 call('name.stat');h('4885c0');nz('mismatch');call('shape');h('85c0');z('mismatch')
 h('4983bf9000000001');nz('mismatch');h('498b87b0000000 418b9718060000 4839d0');nz('mismatch');call('pin.stat')
 h('bf04000000 498bb700060000 ba00080a00 4531d2');sc(257)
 h('4885c0');neg('mismatch');h('41898714060000')
 call('file.stat');h('4885c0');nz('io');call('identity');h('85c0');z('mismatch');h('4983bf9000000001');nz('mismatch')
 h('4531f6')
 L('recover.read');call('guard');h('418bbf14060000 4b8db437000b0000 418b9718060000 4429f2');sc(0)
 h('4883f8fc');z('recover.read');h('4885c0');neg('io');z('mismatch')
 h('4101c6 453bb718060000');ja('io');nz('recover.read')
 # Probe for extra byte without altering either compared region.
 h('418bbf14060000 498db780060000 ba01000000');sc(0);h('4885c0');neg('io');nz('mismatch')
 h('498db700080000 498dbf000b0000 418b8f18060000 f3a6');nz('mismatch')
 call('file.stat');h('4885c0');nz('io');call('identity');h('85c0');z('mismatch');h('4983bf9000000001');nz('mismatch')
 call('verify.name');h('85c0');z('mismatch');call('guard')
 h('418bbf14060000');sc(74);h('4885c0');nz('uncertain')
 call('verify.name');h('85c0');z('uncertain')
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
 L('child.common')
 h('bf04000000');sc(3);h('4885c0');nz('child.fail')
 # SIGKILL on parent death and verify race; restore child mask after prctl.
 h('bf01000000 be09000000 31d2 4531d2 4531c0');sc(157);h('4885c0');nz('child.fail')
 sc(110);h('413b4734');nz('child.fail')
 h('bf02000000 498d7748 31d2 41ba08000000');sc(14);h('4885c0');nz('child.fail');h('c3')
 # Fail closed, terminate only unreaped owned PIDs; cleanup has separate 2s budget.
 L('usage');h('bf01000000');go('fail')
 L('io');h('bf03000000');go('fail')
 L('timeout');h('bf04000000');go('fail')
 L('producer.fail');h('bf05000000');go('fail')
 L('consumer.fail');h('bf06000000');go('fail')
 L('duplicate');h('bf07000000');go('fail')
 L('uncertain');h('bf08000000');go('fail')
 L('mismatch');h('bf09000000');go('fail')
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
 h('4189c6 89c7 4c89e6 4489ea');svc(1);h('4c39e8');nz('seal.close')
 h('4489f7 be09040000 ba0f000000');sc(72);h('4885c0');nz('seal.close')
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
 L('nibble');h('83e830 83f809');j('0f86','nibble.ok')
 h('83e827 83f80a');jb('usage');h('83f80f');ja('usage')
 L('nibble.ok');h('c3')
 L('equal');h('8a06 3a07');nz('equal.no');h('84c0');z('equal.yes');h('48ffc6 48ffc7');go('equal')
 L('equal.no');h('31c0 c3')
 L('equal.yes');h('b801000000 c3')
 for n,b in [('summary',b'summary\0'),('profile',b'profile\0'),('producer',b'pz-inventory-v7\0'),('producer.argv',b'inventory-tally\0'),('consumer.argv',b'inventory-consumer\0'),('fd',b'fd\0'),('empty',b'\0'),('dot',b'.\0'),('resync',b'resync\0')]:
  L('s.'+n);a.b.extend(b)
 receipt_helpers(a,svc)
 for n,b in apps.items():L('elf.'+n);a.b.extend(b)
 return a.finish(),rs
def template(selector):
 return struct.pack('<8s6I',b'PZWRCP01',1,selector,0,0,0,0)+bytes.fromhex(APPS['producer'][1])+bytes.fromhex(APPS[('summary','profile')[selector]][1])
def receipt_helpers(a,svc):
 h,L,j=a.h,a.label,a.rel
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);ja=lambda x:j('0f87',x);go=lambda x:j('e9',x)
 # r15 frame: receipt at +800, exact total byte count at +618,
 # scratch digest +e00. Returns 1 valid or 0 invalid; no I/O.
 L('receipt.valid')
 h('418b8718060000 3d81000000');j('0f82','receipt.bad');h('3d80020000');ja('receipt.bad')
 h('418b8f18080000 85c9');z('receipt.bad');h('81f900020000');ja('receipt.bad')
 h('81c180000000 39c8');nz('receipt.bad')
 h('418b870c080000 83f801');ja('receipt.bad');h('85c0');nz('receipt.valid.profile')
 j('488d35','receipt.summary');go('receipt.compare')
 L('receipt.valid.profile');j('488d35','receipt.profile.template')
 L('receipt.compare');h('498dbf00080000 b918000000 f3a6');nz('receipt.bad')
 h('4883c604 4883c704 b944000000 f3a6');nz('receipt.bad')
 h('498dbf80080000 418bb718080000 498d97000e0000');svc(2);h('85c0');nz('receipt.bad')
 h('498db760080000 498dbf000e0000 b920000000 f3a6');nz('receipt.bad')
 h('b801000000 c3')
 L('receipt.bad');h('31c0 c3')
 L('receipt.summary');a.b.extend(template(0))
 L('receipt.profile.template');a.b.extend(template(1))
def inspector():
 a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);go=lambda x:j('e9',x)
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 h('48833c2401');nz('bad');h('4881ec00100000 4989e7 fc 4c89ff 31c0 b900020000 f348ab')
 # Ignore SIGPIPE; bounded read until EOF (one extra byte detects overflow).
 h('49c7475001000000 bf0d000000 498d7750 31d2 41ba08000000 b80d000000 0f05 4885c0');nz('io')
 h('4531f6')
 L('read');h('31ff 4b8db43700080000 ba81020000 4429f2');z('bad')
 h('31c0 0f05 4883f8fc');z('read');h('4885c0');neg('io');z('read.done');h('4101c6');go('read')
 L('read.done');h('4589b718060000');j('e8','receipt.valid');h('85c0');z('bad')
 h('bf01000000 498db780080000 418b9718080000');svc(1);h('413b8718080000');nz('io')
 h('31ff');go('exit')
 L('bad');h('bf01000000');go('exit')
 L('io');h('bf03000000')
 L('exit');h('b83c000000 0f05 0f0b')
 receipt_helpers(a,svc)
 return a.finish(),rs
def evidence():
 cat,cs,_=W.parse_base();n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha_component=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha_component=(id,v,b,size,al,k)
 assert sha_component is not None
 out={}
 for name,(code,rs) in [('receipt-publisher',caller(inputs())),('receipt-inspect',inspector())]:
  comps=[(0,0,code,len(code),16,0),cs[2],sha_component]
  elf=W.linked(comps,rs);out.update({name+'.pzs':W.wire(cat,comps,rs),name+'.elf':elf,name+'.hex':(elf.hex(' ')+'\n').encode()})
 return out
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  p=out/n;p.write_bytes(b);p.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),sha(b))
if __name__=='__main__':build(pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'fixtures')
