"""Literal native workflow coordination: four pinned native stages."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('prior_verifier',ROOT/'r28ay/layout.py')
AR=importlib.util.module_from_spec(spec);spec.loader.exec_module(AR)
A,W,u=AR.A,AR.W,AR.u
AS=AR.AS
PINS={
 'super':('r28az/fixtures/supervised-resync.elf','eead5e737dbabed8955117683d1f41dd833d70d6440e849b63af884446f1af03'),
 'publish':('r28bb/fixtures/supervised-resync-publish.elf','3656720b6169c2718be6ce15d9969cbd1d98149685fa71e434aaf4192b1e1696'),
 'inspect':('r28bc/fixtures/stored-supervised-resync-inspect.elf','e1aa0dc33cfae2366f24e3d0f2dc73b6ab187c73ee6838ea56003b7f1af39742'),
 'resync':('r28bd/fixtures/stored-supervised-resync.elf','451068ff9336da8f07592c675c8a64eeab38ee9b514b2f3430fa10b019fa0f20'),
}
INS=b'{"inspection":"stored-supervised-resync-consistent","stored_name":"'
RES=b'{"resync":"stored-supervised-resynced","sync_attempted":2,"sync_completed":2,"sync_checked":2,"stored_name":"'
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
 # 0..0x2ff inherited supervisor control; +300 child argv, +390 saved
 # publication/seconds, +3a0 empty env, +400 sealed executable fds;
 # +600 decimal publication identity, +660 digest, +1000 raw envelope,
 # +1800 publisher report, +2100 inspection, +2a00 final report.
 h('48833c240a');nz('early.usage')
 h('4989e0 4881ec00400000 4989e7 fc 4c89ff 31c0 b900080000 f348ab')
 for i in range(1,10):
  h('498b40'+f'{i*8+8:02x}'+' 498987'+u(0x300+i*8).hex())
 h('498b8740030000 49898790030000 498b8748030000 49898798030000')
 # argv name/token/historical/stored name/hash/device/inode.
 for i in (1,4,8):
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
 h('498b7050 0fb606 83e831 83f808');ja('usage');h('31c0')
 L('seconds');h('0fb616 85d2');z('seconds.done');h('83ea30 83fa09');ja('usage');h('6bc00a 01d0 3d100e0000');ja('usage');h('48ffc6');go('seconds')
 L('seconds.done');store(0x3c)
 # Admit explicit output and four independent directory authorities.
 h('bf01000000 be03000000 31d2');sc(72);h('4885c0');neg('usage')
 h('a900082000');nz('usage');h('83e003');z('usage');h('83f803');z('usage')
 h('bf01000000');addr('rsi',0x80);sc(5);h('4885c0');nz('usage')
 load(0x98);h('2500f00000 3d00100000');nz('usage')
 sc(107);store(0x208)
 for f,off in ((4,0x210),(5,0x220),(6,0x270),(7,0x280)):
  h('bf'+u(f).hex());call('dir.stat');h('85c0');z('usage')
  for src,dst in ((0x80,off),(0x88,off+8)):h('498b87'+u(src).hex()+' 498987'+u(dst).hex())
 for i,off in enumerate((0x210,0x220,0x270,0x280)):
  for other in (0x210,0x220,0x270,0x280)[:i]:
   lab=f'distinct.{off}.{other}'
   h('498b87'+u(off).hex()+' 493b87'+u(other).hex());nz(lab)
   h('498b87'+u(off+8).hex()+' 493b87'+u(other+8).hex());z('usage');L(lab)
 h('bf08000000 beffffffff 31d2');sc(436);h('4885c0');nz('io')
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
 # Seal all approved images before any stage; no external executable fallback.
 for i,name in enumerate(PINS):
  j('488d3d','mem.'+name);j('488d35','elf.'+name);h('ba'+u(len(apps[name])).hex());call('seal');h('85c0');neg('io');store(0x400+i*4)
 def stage(i,name,cap,buf):
  put(0x38,i);put(0x1b4,cap);addr('rax',buf);h('498987b8010000')
  j('488d05','argv.'+name);h('49898700030000')
  load(0x400+i*4);store(0x410);call('invoke')
 def status():
  load(0x2c);h('413b8700020000');nz('stage.fail')
 def line():
  load(0x1b0);h('85c0');z('stage.fail');h('ffc8 498bbfb8010000 803c070a');nz('stage.fail')
 # Stage 0: sealed supervisor; actual normal wait determines all later exits.
 h('498b8798030000 49898740030000 49c7874803000000000000')
 stage(0,'super',1489,0x1000)
 load(0x2c);store(0x200);h('85c0');z('super.ok');h('3d000a0000');nz('stage.fail')
 L('super.ok');load(0x1b0);h('3dd1010000');jb('stage.fail');h('3dd0050000');ja('stage.fail');store(0x2a0)
 h('48b8'+b'PZRSSUP1'.hex()+' 49398700100000');nz('stage.fail')
 # Take exact digest bytes from captured envelope. BB independently verifies it.
 load(0x2a0);h('83e820');addr('rsi',0x1000);h('4801c6');addr('rdi',0x660);h('b920000000');j('4c8d05','hex.table')
 L('digest.hex');h('0fb606 89c2 c1e804 83e20f 418a0400 aa 418a0410 aa 48ffc6 ffc9');nz('digest.hex');h('c60700')
 # Actual raw wait to canonical decimal. Set common BB/BC/BD argv.
 load(0x200);addr('rdi',0x24f);h('c60700 b90a000000')
 L('decimal');h('31d2 f7f1 80c230 48ffcf 8817 85c0');nz('decimal');h('4989bf40030000')
 h('498b8790030000 49898748030000')
 # Seal exact captured supervisor envelope for BB stdin, rewind.
 j('488d3d','mem.receipt');addr('rsi',0x1000);h('418b97a0020000');call('seal');h('85c0');neg('io');store(0x18)
 h('89c7 31f6 31d2');sc(8);h('4885c0');nz('io')
 stage(1,'publish',2049,0x1800);status();line();load(0x1b0);store(0x2a4)
 stage(2,'inspect',2049,0x2100);status();line();load(0x1b0);store(0x2a8)
 # BC prefix, canonical name, device, inode, length; exact BB report nested.
 addr('rdi',0x2100);j('488d35','prefix.inspect');call('matchz')
 h('498bb790030000');call('matchz')
 j('488d35','field.device');call('matchz');addr('rsi',0x600);call('readnum')
 j('488d35','field.inode');call('matchz');addr('rsi',0x620);call('readnum')
 j('488d35','field.bytes');call('matchz');addr('rsi',0x640);call('readnum')
 addr('rsi',0x640);call('parse64');h('418b8fa0020000 4839c8');nz('stage.fail')
 j('488d35','field.envelope');call('matchz')
 addr('rsi',0x1800);load(0x2a4);h('89c1 ffc9 f3a6');nz('stage.fail')
 h('66813f7d0a');nz('stage.fail');h('4883c702');addr('rax',0x2100);h('418b8fa8020000 4801c8 4839c7');nz('stage.fail')
 # BD receives exact expected digest and publication identity from BC.
 for off,slot in ((0x660,0x350),(0x600,0x358),(0x620,0x360)):
  addr('rax',off);h('498987'+u(slot).hex())
 stage(3,'resync',2049,0x2a00);status();line()
 # Exact expected final report: alternate prefix, byte-identical BC suffix.
 load(0x2a8);h('05'+u(len(RES)-len(INS)).hex()+' 413b87b0010000');nz('stage.fail')
 addr('rdi',0x2a00);j('488d35','prefix.resync');call('matchz')
 addr('rsi',0x2100+len(INS));load(0x2a8);h('89c1 81e9'+u(len(INS)).hex()+' f3a6');nz('stage.fail')
 call('dirs.check');h('85c0');z('stage.fail');call('guard')
 load(0x200);h('c1e808');store(0x30)
 load(0x1b0);store(0x260);store(0x264)
 # Stage validated complete bounded envelope into private pipe.
 addr('rdi',0x20);h('be00000800');sc(293);h('4885c0');nz('io')
 fd(0x24);addr('rsi',0x2a00);h('418b9760020000');svc(1);h('413b8760020000');nz('io')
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
 L('stage.fail');load(0x38);h('83c005 89c7');go('fail')
 L('child')
 # Parent-death kill, race check, child restores pre-existing other signal mask.
 h('bf01000000 be09000000 31d2 4531d2 4531c0');sc(157);h('4885c0');nz('child.fail')
 sc(110);h('413b4734');nz('child.fail')
 h('bf02000000');addr('rsi',0x48);h('31d2 41ba08000000');sc(14);h('4885c0');nz('child.fail')
 fd(0x24);h('be01000000 31d2');sc(292);h('83f801');nz('child.fail')
 # Only BB receives sealed envelope stdin. Child argv prepared in parent.
 load(0x38);h('83f801');nz('child.args')
 fd(0x18);h('31f6 31d2');sc(292);h('85c0');nz('child.fail')
 L('child.args');fd(0x410)
 j('488d35','empty');addr('rdx',0x300);h('4d8d97a0030000 41b800100000');sc(322)
 L('child.fail');h('bf7f000000');go('exit')
 # Directory identity validation independent of child, no target sync or lock.
 L('dir.stat');h('be03000000 31d2');sc(72);h('4885c0');neg('dir.bad');h('a903002000');nz('dir.bad')
 addr('rsi',0x80);sc(5);h('4885c0');nz('dir.bad')
 load(0x98);h('89c2 2500f00000 3d00400000');nz('dir.bad');h('f7c212000000');nz('dir.bad')
 load(0x9c);h('413b8708020000');nz('dir.bad');h('b801000000 c3')
 L('dir.bad');h('31c0 c3')
 L('dirs.check')
 for f,off in ((4,0x210),(5,0x220),(6,0x270),(7,0x280)):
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
 L('matchz');h('0fb606 84c0');z('match.done');h('3a07');nz('stage.fail');h('48ffc6 48ffc7');go('matchz')
 L('match.done');h('c3')
 L('readnum');h('4989f0 31c9')
 L('readnum.loop');h('0fb607 83e830 83f809');ja('readnum.end')
 h('83f914');jae('stage.fail');h('0430 8806 48ffc6 48ffc7 ffc1');go('readnum.loop')
 L('readnum.end');h('85c9');z('stage.fail');h('803f2c');nz('stage.fail');h('c60600 4150 57 4c89c6');call('parse64');h('5f 4158 c3')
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
 for name in PINS:
  L('mem.'+name);a.b.extend(('pz-workflow-'+name).encode()+b'\0')
  L('argv.'+name);a.b.extend((name+'-stage').encode()+b'\0')
 for name,b in [('mem.receipt',b'pz-supervised-receipt'),('empty',b''),('hex.table',b'0123456789abcdef'),
                 ('prefix.inspect',INS),('prefix.resync',RES),('field.device',b'","stored_device":'),
                 ('field.inode',b',"stored_inode":'),('field.bytes',b',"stored_bytes":'),('field.envelope',b',"envelope":')]:
  L(name);a.b.extend(b+b'\0')
 for name,b in apps.items():L('elf.'+name);a.b.extend(b)
 return a.finish(),rs
def evidence():
 apps={}
 for n,(p,pin) in PINS.items():
  b=(ROOT/p).read_bytes();assert A.sha(b)==pin;apps[n]=b
 cat,cs,_=W.parse_base()
 code,rs=supervisor(apps);comps=[(0,0,code,len(code),16,0),cs[2]]
 elf=W.linked(comps,rs)
 return {'workflow-coordinator.elf':elf,'workflow-coordinator.pzs':W.wire(cat,comps,rs),'workflow-coordinator.hex':(elf.hex(' ')+'\n').encode()}
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  q=out/n;q.write_bytes(b);q.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),A.sha(b))
if __name__=='__main__':build(Path(sys.argv[1]))
