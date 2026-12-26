"""Literal native supervisor; external byte placement, no compiler/assembler."""
import importlib.util,pathlib,hashlib,sys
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
 h('48833c2403');nz('early.usage');h('4c8b642410 4c8b6c2418 4881ec00040000 4989e7 fc 4c89ff 31c0 b980000000 f348ab')
 h('4c89e6');j('488d3d','s.summary');call('equal');h('85c0');nz('selector.ok')
 h('4c89e6');j('488d3d','s.profile');call('equal');h('85c0');z('usage');put(0x38,1)
 L('selector.ok');h('410fb65500 83ea31 83fa08');ja('usage');h('31c0')
 L('parse');h('410fb65500 85d2');z('parsed');h('83ea30 83fa09');ja('usage');h('6bc00a 01d0 3d100e0000');ja('usage');h('49ffc5');go('parse')
 L('parsed');h('4189473c')
 # Require stable fds 0..3, writable FIFO stdout; no direct device/file.
 for i in range(4):
  h('bf'+u(i).hex()+' be01000000 31d2');sc(72);h('4885c0');neg('usage')
 h('bf01000000 be03000000 31d2');sc(72);h('4885c0');neg('usage');h('83e003 83f801');jb('usage');h('83f802');ja('usage')
 h('bf01000000 498db780000000');sc(5);h('4885c0');nz('usage');h('418b8798000000 2500f00000 3d00100000');nz('usage')
 # Close unrelated inherited descriptors in this process's private table.
 h('bf04000000 beffffffff 31d2');sc(436);h('4885c0');nz('io')
 # Block SIGINT, SIGTERM, SIGCHLD; restore other inherited mask bits in children.
 h('49c7474002400100 31ff 498d7740 498d5748 41ba08000000');sc(14);h('4885c0');nz('io')
 h('49816748fdbffeff') # clear the three bits in child restore mask
 for signum in (2,15,17,13):
  if signum==13:h('49c7475001000000')
  h('bf'+u(signum).hex()+' 498d7750 31d2 41ba08000000');sc(13);h('4885c0');nz('io')
 h('bfffffffff 498d7740 ba08000000 41ba00080800');sc(289);h('4885c0');neg('io');h('41894728 418987a0010000 6641c787a40100000100')
 sc(39);h('41894734')
 call('now');h('4885c0');neg('io');h('418b4f3c 4869c900ca9a3b 4801c8');j('0f80','io');h('498907')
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
 # Both exact wait statuses are zero. Known approved consumer output cap.
 L('admit');call('guard');fd(0x20);h('be1b540000 498d97b0010000');sc(16);h('4885c0');nz('io')
 h('418b87b0010000 85c0');z('io');h('3d00020000');ja('io')
 h('41c787a801000001000000 6641c787ac0100000400')
 L('publish');call('guard')
 # Check report delivery via splice(nonblocking), no borrowed flags mutation.
 h('498dbfa0010000 be02000000 ba32000000');sc(7);h('4883f8fc');z('publish');h('4885c0');neg('io');z('publish');call('guard')
 h('664183bfae01000000');z('publish')
 fd(0x20);h('31f6 ba01000000 4531d2 458b87b0010000 41b902000000');sc(275)
 h('4883f8fc');z('publish');h('4883f8f5');z('publish');h('4885c0');j('0f8e','io')
 h('413b87b0010000');ja('io');h('412987b0010000');nz('publish')
 h('31ff');go('exit')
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
 L('equal');h('8a06 3a07');nz('equal.no');h('84c0');z('equal.yes');h('48ffc6 48ffc7');go('equal')
 L('equal.no');h('31c0 c3')
 L('equal.yes');h('b801000000 c3')
 for n,b in [('summary',b'summary\0'),('profile',b'profile\0'),('producer',b'pz-inventory-v7\0'),('producer.argv',b'inventory-tally\0'),('consumer.argv',b'inventory-consumer\0'),('fd',b'fd\0'),('empty',b'\0')]:
  L('s.'+n);a.b.extend(b)
 for n,b in apps.items():L('elf.'+n);a.b.extend(b)
 return a.finish(),rs
def evidence():
 cat,cs,_=W.parse_base();code,rs=caller(inputs());cs=[(0,0,code,len(code),16,0),cs[2]]
 elf=W.linked(cs,rs);return {'workflow-supervisor.pzs':W.wire(cat,cs,rs),'workflow-supervisor.elf':elf,'workflow-supervisor.hex':(elf.hex(' ')+'\n').encode()}
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  p=out/n;p.write_bytes(b);p.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),sha(b))
if __name__=='__main__':build(pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'fixtures')
