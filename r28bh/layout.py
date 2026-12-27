"""Literal native planner selection and pinned workflow dispatch."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('prior_verifier',ROOT/'r28ay/layout.py')
AR=importlib.util.module_from_spec(spec);spec.loader.exec_module(AR)
A,W,u=AR.A,AR.W,AR.u
AS=AR.AS
PINS={'plan':('r28ao/fixtures/recovery-plan.elf','a1cc5f869e389951f202ab446f8d42f84242cf517d6c9e338a92a085c50d3cdf')}
HANDOFF=('r28bg/fixtures/recovery-workflow.elf','80f6a1a30845622b0952f37aa8fc2ef33de2ce1102f6d047149e889f7e2e2727',37381)
BF=('r28bf/fixtures/workflow-coordinator.elf','a989e9bed5997da03e635eb668d6a2d50fd1e32c1055d0f920124af3be0d6a32',46205)
RES=b'{"resync":"stored-supervised-resynced","sync_attempted":2,"sync_completed":2,"sync_checked":2,"stored_name":"'
FIELDS={'start':b'{"snapshot":"leased-observed-stable","policy":"PZWPLAN1","entries":[',
 'name':b'{"name":"','journal':b'","journal":','bundle':b',"bundle":','pair':b',"pair":',
 'retry':b',"action":"retry-resync","token":"','mismatch':b',"action":"preserve-mismatch","token":null',
 'invalid':b',"action":"preserve-invalid","token":null','journalonly':b',"action":"preserve-journal","token":null',
 'authority':b',"action":"require-authority","token":null','absent':b',"action":"hold-absent","token":null',
 'end':b']}\n'}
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
 # Private stack: argv and control, image scratch and bounded planner report.
 h('48833c2405');nz('early.usage')
 h('4989e0 4881ec00200200 4989e7 fc 4c89ff 31c0 b900440000 f348ab')
 for i,off in ((1,0x388),(2,0x390),(3,0x398),(4,0x3a8)):
  h('498b40'+f'{i*8+8:02x}'+' 498987'+u(off).hex())
 for i,off in enumerate((0x388,0x390,0x398)):
  h('498bb7'+u(off).hex()+' 31c9')
  L('name.next.'+str(i));h('0fb606 85c0');z('name.done.'+str(i));h('83f940');jae('usage')
  h('3c30');jb('name.punct.'+str(i));h('3c39');j('0f86','name.ok.'+str(i))
  h('3c41');jb('name.punct.'+str(i));h('3c5a');j('0f86','name.ok.'+str(i))
  h('3c61');jb('name.punct.'+str(i));h('3c7a');j('0f86','name.ok.'+str(i))
  L('name.punct.'+str(i));h('85c9');z('usage')
  for v in ('2d','2e','5f'):h('3c'+v);z('name.ok.'+str(i))
  go('usage')
  L('name.ok.'+str(i));h('48ffc6 ffc1');go('name.next.'+str(i))
  L('name.done.'+str(i));h('85c9');z('usage')
 h('498bb7a8030000 0fb606 83e831 83f808');ja('usage');h('31c0')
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
 h('bf0a000000 beffffffff 31d2');sc(436);h('4885c0');nz('io')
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
 # Independently admit BF source, then seal BG. BF is again admitted
 # and sealed by BG before recovery; no reliance on mutable initial read.
 for f,pin,label in ((8,BF,'bf'),(9,HANDOFF,'handoff')):
  h('bf'+u(f).hex()+' be03000000 31d2');sc(72);h('4885c0');neg('usage');h('a903082000');nz('usage')
  h('bf'+u(f).hex());addr('rsi',0x80);sc(5);h('4885c0');nz('usage')
  load(0x98);h('2500f00000 3d00800000');nz('usage')
  h('4981bfb0000000'+u(pin[2]).hex());nz('pin.fail')
  h('bf'+u(f).hex());addr('rsi',0x4000);h('ba'+u(pin[2]+1).hex()+' 4531d2');sc(17)
  h('483d'+u(pin[2]).hex());nz('pin.fail')
  addr('rdi',0x4000);h('be'+u(pin[2]).hex());addr('rdx',0x700);svc(2);h('85c0');nz('io')
  addr('rsi',0x700);j('488d3d','sha.'+label);h('b920000000 f3a6');nz('pin.fail')
  if f==9:
   j('488d3d','mem.handoff');addr('rsi',0x4000);h('ba'+u(pin[2]).hex());call('seal');h('85c0');neg('io');store(0x404)
   h('bf09000000');sc(3);h('4885c0');nz('io')
 for i,name in enumerate(PINS):
  j('488d3d','mem.'+name);j('488d35','elf.'+name);h('ba'+u(len(apps[name])).hex());call('seal');h('85c0');neg('io');store(0x400+i*4)
 def stage(i,name,cap,buf):
  put(0x38,i);put(0x1b4,cap);addr('rax',buf);h('498987b8010000')
  j('488d05','argv.'+name);h('49898700030000')
  load(0x400+i*4);store(0x410);call('invoke')
 stage(0,'plan',65537,0x10000)
 load(0x2c);h('85c0');nz('stage.fail')
 addr('rdi',0x10000);h('4989fe');load(0x1b0);h('4901c6')
 def match(field):j('488d35','literal.'+field);call('matchz')
 def digit(off):
  h('4c39f7');jae('plan.fail');h('0fb607 83e830 83f802');ja('plan.fail');store(off);h('48ffc7')
 match('start')
 L('entry.check');h('4c39f7');jae('plan.fail');h('803f5d');z('plan.end')
 L('entry');load(0x2a0);h('ffc0 3d00010000');ja('plan.fail');store(0x2a0)
 match('name')
 h('57');addr('rdi',0x800);h('31c0 b941000000 f3aa 5f');addr('rsi',0x800);h('31c9')
 L('entry.name');h('4c39f7');jae('plan.fail');h('0fb607 3c22');z('entry.name.end');h('83f940');jae('plan.fail')
 h('3c30');jb('entry.punct');h('3c39');j('0f86','entry.char')
 h('3c41');jb('entry.punct');h('3c5a');j('0f86','entry.char')
 h('3c61');jb('entry.punct');h('3c7a');j('0f86','entry.char')
 L('entry.punct');h('85c9');z('plan.fail')
 for v in ('2d','2e','5f'):h('3c'+v);z('entry.char')
 go('plan.fail')
 L('entry.char');h('8806 48ffc6 48ffc7 ffc1');go('entry.name')
 L('entry.name.end');h('85c9');z('plan.fail')
 # Strictly ascending names and byte-exact explicit selection.
 h('57');addr('rsi',0x800);addr('rdi',0x850);h('b941000000 f3a6');j('0f86','plan.fail')
 addr('rsi',0x800);addr('rdi',0x850);h('b941000000 f3a4 5f')
 put(0x2ac,0);addr('rsi',0x800);h('498b9788030000')
 L('select.name');h('0fb606 3a02');nz('select.done');h('84c0');z('select.yes');h('48ffc6 48ffc2');go('select.name')
 L('select.yes');put(0x2ac,1)
 L('select.done');match('journal');digit(0x2b4);match('bundle');digit(0x2b8);match('pair');digit(0x2bc)
 load(0x2b4);h('83f801');nz('not.paired');load(0x2b8);h('83f801');nz('not.paired')
 load(0x2bc);h('83f801');z('retry');h('83f802');nz('plan.fail');match('mismatch');go('entry.end')
 L('not.paired');load(0x2bc);h('85c0');nz('plan.fail')
 load(0x2b4);h('83f802');z('invalid');load(0x2b8);h('83f802');z('invalid')
 load(0x2b4);h('83f801');z('journalonly');load(0x2b8);h('83f801');z('authority')
 match('absent');go('entry.end')
 for field in ('invalid','journalonly','authority'):
  L(field);match(field);go('entry.end')
 L('retry');match('retry');addr('rsi',0x660);h('b940000000')
 L('token.next');h('4c39f7');jae('plan.fail');h('0fb607 83e830 83f809');j('0f86','token.ok')
 h('83e827 83f80a');jb('plan.fail');h('83f80f');ja('plan.fail')
 L('token.ok');h('4183bfac02000000');z('token.skip');h('8a078806')
 L('token.skip');h('48ffc6 48ffc7 ffc9');nz('token.next');h('4c39f7');jae('plan.fail');h('803f22');nz('plan.fail');h('48ffc7')
 load(0x2ac);h('85c0');z('entry.end');put(0x2b0,1)
 L('entry.end');h('4c39f7');jae('plan.fail');h('803f7d');nz('plan.fail');h('48ffc7 4c39f7');jae('plan.fail');h('803f2c');nz('plan.end');h('48ffc7');go('entry')
 L('plan.end');match('end');h('4c39f7');nz('plan.fail');load(0x2b0);h('85c0');z('no.intent')
 call('guard')
 for off,slot in ((0x388,0x308),(0x390,0x318),(0x398,0x320),(0x3a8,0x328)):
  h('498b87'+u(off).hex()+' 498987'+u(slot).hex())
 addr('rax',0x660);h('49898710030000')
 stage(1,'handoff',2049,0x2a00)
 load(0x2c);h('85c0');z('handoff.ok');h('3d000a0000');nz('workflow.fail')
 L('handoff.ok');load(0x1b0);h('85c0');z('workflow.fail');h('ffc8 498bbfb8010000 803c070a');nz('workflow.fail')
 addr('rdi',0x2a00);h('4989fe');load(0x1b0);h('4901c6')
 j('488d35','prefix.resync');call('matchz')
 h('498bb798030000');call('matchz');j('488d35','field.device');call('matchz')
 call('dirs.check');h('85c0');z('workflow.fail');call('guard')
 load(0x2c);h('c1e808');store(0x30)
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
 L('stage.fail');load(0x38);h('85c0');nz('workflow.fail');h('bf05000000');go('fail')
 L('plan.fail');load(0x38);h('85c0');nz('workflow.fail');h('bf06000000');go('fail')
 L('no.intent');h('bf07000000');go('fail')
 L('workflow.fail');h('bf08000000');go('fail')
 L('child')
 # Parent-death kill, race check, child restores pre-existing other signal mask.
 h('bf01000000 be09000000 31d2 4531d2 4531c0');sc(157);h('4885c0');nz('child.fail')
 sc(110);h('413b4734');nz('child.fail')
 h('bf02000000');addr('rsi',0x48);h('31d2 41ba08000000');sc(14);h('4885c0');nz('child.fail')
 fd(0x24);h('be01000000 31d2');sc(292);h('83f801');nz('child.fail')
 # Planner never receives publication authorities or BF image.
 load(0x38);h('85c0');nz('child.args')
 for f in (6,7,8):
  h('bf'+u(f).hex());sc(3);h('4885c0');nz('child.fail')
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
 L('matchz');h('0fb606 84c0');z('match.done');h('4c39f7');jae('plan.fail');h('3a07');nz('plan.fail');h('48ffc6 48ffc7');go('matchz')
 L('match.done');h('c3')
 L('pin.fail');h('bf09000000');go('fail')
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
 for name in (*PINS,'handoff'):
  L('mem.'+name);a.b.extend(('pz-workflow-'+name).encode()+b'\0')
  L('argv.'+name);a.b.extend((name+'-stage').encode()+b'\0')
 for name,b in [('empty',b''),('prefix.resync',RES),('field.device',b'","stored_device":'),*((('literal.'+k,v) for k,v in FIELDS.items()))]:
  L(name);a.b.extend(b+b'\0')
 L('sha.handoff');a.b.extend(bytes.fromhex(HANDOFF[1]))
 L('sha.bf');a.b.extend(bytes.fromhex(BF[1]))
 for name,b in apps.items():L('elf.'+name);a.b.extend(b)
 return a.finish(),rs
def evidence():
 apps={}
 for n,(p,pin) in PINS.items():
  b=(ROOT/p).read_bytes();assert A.sha(b)==pin;apps[n]=b
 for pin in (HANDOFF,BF):
  b=(ROOT/pin[0]).read_bytes();assert len(b)==pin[2] and A.sha(b)==pin[1]
 return link_apps(apps)
def link_apps(apps):
 cat,cs,_=W.parse_base()
 n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha=(id,v,b,size,al,k)
 assert sha is not None
 code,rs=supervisor(apps);comps=[(0,0,code,len(code),16,0),cs[2],sha]
 elf=W.linked(comps,rs)
 return {'intent-dispatch.elf':elf,'intent-dispatch.pzs':W.wire(cat,comps,rs),'intent-dispatch.hex':(elf.hex(' ')+'\n').encode()}
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  q=out/n;q.write_bytes(b);q.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),A.sha(b))
if __name__=='__main__':build(Path(sys.argv[1]))
