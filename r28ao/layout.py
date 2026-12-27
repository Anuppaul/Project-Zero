"""Literal native lease-aware non-destructive recovery plan coordinator."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('lease_prior',ROOT/'r28an/layout.py')
AN=importlib.util.module_from_spec(spec);spec.loader.exec_module(AN)
A,W,u,AK=AN.A,AN.W,AN.u,AN.AK
def planner(apps):
 a=W.Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);jb=lambda x:j('0f82',x);ja=lambda x:j('0f87',x);jae=lambda x:j('0f83',x);jbe=lambda x:j('0f86',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def sc(n):h('b8'+u(n).hex()+' 0f05')
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 def load(off):h('418b87'+u(off).hex())
 def store(off):h('418987'+u(off).hex())
 def movd(off,n):h('41c787'+u(off,n).hex())
 def addr(reg,off):
  h({'rsi':'498db7','rdi':'498dbf','rdx':'498d97','rax':'498d87'}[reg]+u(off).hex())
 # Frame +630..+658 directory identity, +680 scanner fd, +684 classifier fd,
 # +688 owned child PID, +68c parent PID, +690 pipe fds, +698 wait status,
 # +6a0 child kind, +6a4 cap, +6a8 result length, +6b0 output destination,
 # +6b8 argv, +6d8 env, +6e0 first inventory size, +6e4 pass, +6e8 name offset,
 # +6ec entry index, +6f0 name length, +6f8 report end pointer, +700 result count.
 # +800 current name, +900 classifier reply, +940 template scratch,
 # +1000 first inventory, +6000 comparison inventory, +b000/+b100 metadata,
 # +c000 fixed 240-byte records, +1c000 report (capacity <64 KiB).
 h('48833c2401');nz('usage')
 h('4881ec00c00200 4989e7 fc 4c89ff 31c0 b900580000 f348ab')
 h('bf01000000 be03000000 31d2');sc(72);h('4885c0');neg('usage');h('a900002000');nz('usage');h('83e003');z('usage');h('83f803');z('usage')
 h('bf01000000');addr('rsi',0x80);sc(5);h('4885c0');nz('usage');h('418b8798000000 2500f00000 3d00100000');nz('usage')
 h('bf04000000 be03000000 31d2');sc(72);h('4885c0');neg('usage');h('a903002000');nz('usage')
 sc(107);store(0x630);h('bf04000000');call('auth.dir.stat');h('85c0');z('usage')
 h('498b8780000000 49898738060000 498b8788000000 49898748060000')
 call('auth.init');h('85c0');z('usage')
 h('bf06000000 beffffffff 31d2');sc(436);h('4885c0');nz('io')
 for fd in (0,2,3):h('bf'+u(fd).hex());sc(3)
 call('lease.acquire')
 h('49c7475001000000 bf0d000000 498d7750 31d2 41ba08000000');sc(13);h('4885c0');nz('io')
 h('49c7475000000000 bf11000000 498d7750 31d2 41ba08000000');sc(13);h('4885c0');nz('io')
 sc(39);store(0x68c)
 # Seal exact immutable AL executables before first child.
 for name,off in (('names',0x680),('classify',0x684)):
  j('488d35','elf.'+name);h('ba'+u(len(apps[name])).hex());call('seal');h('4885c0');neg('io');store(off)
 # First bounded enumeration and initial report prefix.
 movd(0x6a0,0);movd(0x6a4,16641);addr('rax',0x1000);h('498987b0060000');call('invoke')
 load(0x6a8);store(0x6e0);movd(0x708,1);addr('rax',0x1c000);h('498987f8060000')
 j('488d35','report.start');h('b9'+u(len(b'{"snapshot":"leased-observed-stable","policy":"PZWPLAN1","entries":[')).hex());call('append')
 movd(0x6e4,0)
 L('pass.start');movd(0x6e8,0);movd(0x6ec,0)
 L('entry.next');load(0x6e8);h('413b87e0060000');z('pass.done');ja('io')
 load(0x6ec);h('3d00010000');jae('io')
 # Parse canonical newline name from exact scanner bytes; independently bound it.
 load(0x6e8);h('498db40700100000');addr('rdi',0x800);h('31c9')
 L('name.loop');h('413b87e0060000');jae('io')
 h('0fb616 80fa0a');z('name.done')
 h('83f940');jae('io');h('80fa30');jb('name.punct');h('80fa39');jbe('name.ok')
 h('80fa41');jb('name.punct');h('80fa5a');jbe('name.ok');h('80fa61');jb('name.punct');h('80fa7a');jbe('name.ok')
 L('name.punct');h('85c9');z('io')
 for v in ('2d','2e','5f'):h('80fa'+v);z('name.ok')
 go('io')
 L('name.ok');h('8817 48ffc7 48ffc6 ffc1 ffc0');go('name.loop')
 L('name.done');h('85c9');z('io');h('c60700 ffc0');store(0x6e8);h('41898ff0060000')
 # Before/after stat snapshots, independently of classifier outcome.
 addr('rdi',0xb000);call('snapshot')
 load(0x6e4);h('83f802');z('sweep.compare')
 movd(0x6a0,1);movd(0x6a4,35);addr('rax',0x900);h('498987b0060000');call('invoke')
 load(0x6a8);h('83f822');nz('io')
 # Validate complete canonical 34-byte child line, enum digits 0..3.
 addr('rsi',0x900);addr('rdi',0x940);h('b922000000 f3a4')
 for i in (11,22,31):
  h('410fb687'+u(0x940+i).hex()+' 83e830 83f803');ja('io');z('uncertain')
  h('41c687'+u(0x940+i).hex()+'30')
 addr('rsi',0x940);j('488d3d','class.template');h('b922000000 f3a6');nz('io')
 addr('rdi',0xb100);call('snapshot')
 addr('rsi',0xb000);addr('rdi',0xb100);h('b9a0000000 f3a6');nz('uncertain')
 call('plan.action');addr('rdi',0xa400);h('31c0 b904000000 f348ab')
 load(0x72c);h('83f801');nz('token.done');call('plan.token')
 L('token.done');addr('rdi',0xb100);call('snapshot')
 addr('rsi',0xb000);addr('rdi',0xb100);h('b9a0000000 f3a6');nz('uncertain')
 # Baseline record = 160 metadata bytes and 34 exact classification bytes.
 load(0x6ec);h('69c0f0000000 498dbc0700c00000')
 load(0x6e4);h('85c0');nz('record.compare')
 addr('rsi',0xb000);h('b9a0000000 f3a4');addr('rsi',0x900);h('b922000000 f3a4');addr('rsi',0xa400);h('b920000000 f3a4');load(0x72c);h('ab')
 # Append canonical entry to private report; no escaped names needed by grammar.
 load(0x6ec);h('85c0');z('entry.prefix')
 j('488d35','comma');h('b901000000');call('append')
 L('entry.prefix');j('488d35','entry.start');h('b9'+u(len(b'{"name":"')).hex());call('append')
 addr('rsi',0x800);h('418b8ff0060000');call('append')
 j('488d35','entry.mid');h('b902000000');call('append')
 addr('rsi',0x901);h('b91f000000');call('append')
 j('488d35','action.prefix');h('b9'+u(len(b',"action":"')).hex());call('append')
 load(0x72c)
 for i,label in enumerate(('hold-absent','retry-resync','preserve-mismatch','preserve-invalid','preserve-journal','require-authority')):
  h('83f8'+f'{i:02x}');z('action.'+str(i))
 go('io')
 for i,label in enumerate(('hold-absent','retry-resync','preserve-mismatch','preserve-invalid','preserve-journal','require-authority')):
  L('action.'+str(i));j('488d35','action.text.'+str(i));h('b9'+u(len(label)).hex());go('action.append')
 L('action.append');call('append')
 load(0x72c);h('83f801');nz('token.null')
 j('488d35','token.prefix');h('b9'+u(len(b'","token":"')).hex());call('append')
 addr('rsi',0xa400);h('498bbff8060000 b920000000');j('488d1d','hex.table')
 L('hex.loop');h('ac 0fb6d0 89d0 c1e804 83e20f 8a0403 aa 8a0413 aa ffc9');nz('hex.loop')
 h('4989bff8060000');j('488d35','token.end');h('b902000000');call('append');go('entry.advance')
 L('token.null');j('488d35','token.null.text');h('b9'+u(len(b'","token":null}')).hex());call('append');go('entry.advance')
 L('record.compare');addr('rsi',0xb000);h('b9a0000000 f3a6');nz('uncertain')
 addr('rsi',0x900);h('b922000000 f3a6');nz('uncertain')
 L('sweep.compare');load(0x6ec);h('69c0f0000000 498dbc0700c00000');addr('rsi',0xb000);h('b9a0000000 f3a6');nz('uncertain')
 L('entry.advance');h('418387ec06000001');go('entry.next')
 L('pass.done');load(0x6e4);h('85c0');nz('second.done')
 load(0x6ec);store(0x700);call('scan.again');movd(0x6e4,1);go('pass.start')
 L('second.done');load(0x6ec);h('413b8700070000');nz('uncertain')
 load(0x6e4);h('83f802');z('final.done');call('scan.again');movd(0x6e4,2);go('pass.start')
 L('final.done');call('scan.again');call('auth.dirs');h('85c0');z('uncertain')
 j('488d35','report.end');h('b903000000');call('append')
 # Output only after both passes, final metadata sweep and all four name scans match.
 addr('rsi',0x1c000);h('498b97f8060000 4829f2 41899704070000 81fa00000100');ja('io')
 h('bf01000000');svc(1);h('413b8704070000');nz('io')
 h('31ff');go('exit')
 L('scan.again');movd(0x6a0,0);movd(0x6a4,16641);addr('rax',0x6000);h('498987b0060000');call('invoke')
 load(0x6a8);h('413b87e0060000');nz('uncertain')
 h('89c1');addr('rsi',0x1000);addr('rdi',0x6000);h('f3a6');nz('uncertain');h('c3')
 # Classifier tuple -> explicit conservative disposition. Any impossible
 # tuple is internal failure; indeterminate already suppressed by coordinator.
 L('plan.action');h('410fb6870b090000 83e830 4189c0 410fb68716090000 83e830 4189c1 410fb6871f090000 83e830')
 h('83f801');z('plan.match');h('83f802');z('plan.mismatch');h('85c0');nz('io')
 h('4183f802');z('plan.invalid');h('4183f902');z('plan.invalid')
 h('4183f801');z('plan.journal');h('4183f901');z('plan.bundle')
 movd(0x72c,0);h('c3')
 L('plan.match');h('4183f801');nz('io');h('4183f901');nz('io');movd(0x72c,1);h('c3')
 L('plan.mismatch');h('4183f801');nz('io');h('4183f901');nz('io');movd(0x72c,2);h('c3')
 L('plan.invalid');movd(0x72c,3);h('c3')
 L('plan.journal');h('4585c9');nz('io');movd(0x72c,4);h('c3')
 L('plan.bundle');h('4585c0');nz('io');movd(0x72c,5);h('c3')
 # Retry intent contains exact independently acquired journal, both pinned
 # directories, canonical name and classifier-adjacent metadata. Never read
 # the expected proof from bundle. Recompute on both complete passes.
 L('plan.token');addr('rax',0x800);h('49898700060000');load(0x6f0);store(0x674)
 addr('rdi',0x400);h('31c0 b91d000000 f348ab')
 call('auth.prefix');call('auth.name');h('4885c0');nz('uncertain');call('auth.shape');h('85c0');z('uncertain')
 h('4983bf9000000001');nz('uncertain');h('4981bfb0000000e8000000');nz('uncertain')
 h('498b8788000000 49898768060000')
 h('bf05000000 498bb700060000 ba00080a00 4531d2');sc(257);h('4885c0');neg('uncertain');store(0x660)
 call('auth.held');h('85c0');z('uncertain');call('auth.read');h('85c0');z('uncertain')
 addr('rsi',0x400);addr('rdi',0x500);h('b968000000 f3a6');nz('uncertain')
 addr('rsi',0x568);addr('rdi',0x468);h('b980000000 f3a4')
 call('auth.check');h('85c0');z('uncertain');load(0x660);h('89c7');sc(3);h('4885c0');nz('io')
 # Canonical 504-byte PZWPLAN1 commitment. Little endian fixed fields.
 addr('rdi',0xa200);h('31c0 b93f000000 f348ab')
 h('48b8'+b'PZWPLAN1'.hex()+' 49898700a20000')
 for src,dst in ((0x638,0xa208),(0x648,0xa210),(0x650,0xa218),(0x658,0xa220)):
  h('498b87'+u(src).hex()+' 498987'+u(dst).hex())
 load(0x6f0);store(0xa228);h('89c1');addr('rsi',0x800);addr('rdi',0xa230);h('f3a4')
 addr('rsi',0x400);addr('rdi',0xa270);h('b9e8000000 f3a4')
 addr('rsi',0xb000);addr('rdi',0xa358);h('b9a0000000 f3a4')
 addr('rdi',0xa200);h('bef8010000');addr('rdx',0xa400);svc(2);h('85c0');nz('io');h('c3')
 L('append');h('498bbff8060000 f3a4 4989bff8060000 c3')
 # snapshot: 2 x 80 bytes, no atime (reads may alter atime), dev/ino/
 # nlink/mode/uid/gid, size, mtime, ctime. Absent is all-zero record;
 # present marker=1, then exact stat fields. No symlink following.
 L('snapshot');h('4989fc 31c0 b914000000 f348ab')
 for fd in (4,5):
  h('bf'+u(fd).hex());addr('rsi',0x800);addr('rdx',0x80);h('41ba00010000');sc(262)
  h('4883f8fe');z('snap.absent.'+str(fd));h('4885c0');nz('uncertain')
  h('41c7042401000000 498d7c2404');addr('rsi',0x80);h('b924000000 f3a4');addr('rsi',0xb0);h('b908000000 f3a4');addr('rsi',0xd8);h('b920000000 f3a4')
  L('snap.absent.'+str(fd));h('4983c450')
 h('c3')
 # Sealed native memfd; write_all exact length, seal and verify mask 15.
 L('seal');h('4989f4 4189d5');j('488d3d','mem.name');h('be03000000');sc(319);h('4885c0');neg('seal.bad')
 h('4189c6 4489f7 4c89e6 4489ea');svc(1);h('4c39e8');nz('seal.close')
 h('4489f7 be09040000 ba0f000000');sc(72);h('4885c0');nz('seal.close')
 h('4489f7 be0a040000 31d2');sc(72);h('83f80f');nz('seal.close');h('4489f0 c3')
 L('seal.close');h('4489f7');sc(3)
 L('seal.bad');h('b8ffffffff c3')
 # Invoke exact sealed child. Fresh internal pipe; stdout borrowed solely by parent.
 L('invoke');call('auth.dirs');h('85c0');z('uncertain')
 addr('rdi',0x690);h('be00000800');sc(293);h('4885c0');nz('io')
 sc(57);h('4885c0');neg('io');z('child');store(0x688)
 load(0x694);h('89c7');sc(3);h('4885c0');nz('kill.child')
 movd(0x6a8,0)
 L('invoke.read');load(0x690);h('89c7 498bb7b0060000 418b8fa8060000 4801ce 418b97a4060000 29ca');z('kill.child')
 sc(0);h('4883f8fc');z('invoke.read');h('4885c0');neg('kill.child');z('invoke.eof')
 h('410187a8060000');go('invoke.read')
 L('invoke.eof');load(0x690);h('89c7');sc(3);h('4885c0');nz('kill.child')
 L('wait.child');load(0x688);h('89c7');addr('rsi',0x698);h('31d2 4531d2');sc(61);h('4883f8fc');z('wait.child');h('413b8788060000');nz('io')
 movd(0x688,0);load(0x698);h('85c0');z('invoke.ok')
 # Only scanner semantic cap/invalid-name can propagate on first scan.
 h('4183bfa006000000');nz('io');h('4183bf0807000000');nz('uncertain')
 h('3d00020000');z('cap');h('3d00090000');z('invalid');go('io')
 L('invoke.ok');h('c3')
 L('kill.child');load(0x688);h('85c0');z('io');h('89c7 be09000000');sc(62)
 L('kill.wait');load(0x688);h('89c7');addr('rsi',0x698);h('31d2 4531d2');sc(61);h('4883f8fc');z('kill.wait');go('io')
 L('child');h('bf01000000 be09000000 31d2 4531d2 4531c0');sc(157);h('4885c0');nz('child.fail')
 sc(110);h('413b878c060000');nz('child.fail')
 for off in (0x720,0x724):load(off);h('89c7');sc(3);h('4885c0');nz('child.fail')
 load(0x694);h('89c7 be01000000 31d2');sc(292);h('83f801');nz('child.fail')
 for off in (0x690,0x694):load(off);h('89c7');sc(3)
 load(0x6a0);h('85c0');nz('child.class')
 j('488d05','name.scan');h('498987b8060000');load(0x680);go('child.exec')
 L('child.class');j('488d05','name.class');h('498987b8060000');addr('rax',0x800);h('498987c0060000');load(0x684)
 L('child.exec');h('89c7');j('488d35','empty');addr('rdx',0x6b8);h('4d8d97d8060000 41b800100000');sc(322)
 L('child.fail');h('bf7f000000');go('exit')
 L('usage');h('bf01000000');go('exit')
 L('cap');h('bf02000000');go('exit')
 L('io');h('bf03000000');go('exit')
 L('uncertain');h('bf08000000');go('exit')
 L('invalid');h('bf09000000')
 L('exit');sc(60);h('0f0b')
 for n,b in [('report.start',b'{"snapshot":"leased-observed-stable","policy":"PZWPLAN1","entries":['),('report.end',b']}\n'),('comma',b','),('entry.start',b'{"name":"'),('entry.mid',b'",'),('class.template',b'{"journal":0,"bundle":0,"pair":0}\n'),('mem.name',b'pz-inventory-child\0'),('name.scan',b'inventory-names\0'),('name.class',b'inventory-classify\0'),('empty',b'\0')]:L(n);a.b.extend(b)
 for n,b in [('action.prefix',b',"action":"'),('token.prefix',b'","token":"'),('token.end',b'"}'),('token.null.text',b'","token":null}'),('hex.table',b'0123456789abcdef')]:L(n);a.b.extend(b)
 for i,label in enumerate(('hold-absent','retry-resync','preserve-mismatch','preserve-invalid','preserve-journal','require-authority')):
  L('action.text.'+str(i));a.b.extend(label.encode())
 AK.authority(a)
 AN.lease(a,False)
 for name,b in apps.items():L('elf.'+name);a.b.extend(b)
 return a.finish(),rs
def evidence():
 for n,b in AN.evidence().items():assert (ROOT/'r28an/fixtures'/n).read_bytes()==b,n
 apps={n:(ROOT/'r28al/fixtures'/('inventory-'+n+'.elf')).read_bytes() for n in ('names','classify')}
 cat,cs,_=W.parse_base();n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha_component=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha_component=(id,v,b,size,al,k)
 assert sha_component is not None
 code,rs=planner(apps);comps=[(0,0,code,len(code),16,0),cs[2],sha_component]
 elf=W.linked(comps,rs)
 return {'recovery-plan.elf':elf,'recovery-plan.pzs':W.wire(cat,comps,rs),'recovery-plan.hex':(elf.hex(' ')+'\n').encode()}
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  q=out/n;q.write_bytes(b);q.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),A.sha(b))
if __name__=='__main__':build(Path(sys.argv[1]))
