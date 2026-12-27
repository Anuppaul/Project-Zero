"""Literal native supervised resync envelope admission and guarded no-replace publication."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('prior_inspector',ROOT/'r28ba/layout.py')
AS=importlib.util.module_from_spec(spec);spec.loader.exec_module(AS)
A,W,u=AS.A,AS.W,AS.u
AZ=AS.AS
def verifier():
 a=W.Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);jb=lambda x:j('0f82',x);ja=lambda x:j('0f87',x);jae=lambda x:j('0f83',x);jbe=lambda x:j('0f86',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def sc(n):h('b8'+u(n).hex()+' 0f05')
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 def addr(reg,off):h({'rsi':'498db7','rdi':'498dbf','rdx':'498d97','rax':'498d87'}[reg]+u(off).hex())
 def load(off):h('418b87'+u(off).hex())
 def store(off):h('418987'+u(off).hex())
 def cmpd(off,v):h('4181bf'+u(off,v).hex())
 # R28-AY receipt validation at +800, canonical inner JSON at +c00,
 # expected context +1000, outer status/length +1080..+1098,
 # outer input +1100 (1489-byte cap), final JSON +1800.
 # SHA-256 scratch +560 inner, +580 outer.
 h('48833c240a');nz('usage')
 h('4989e0 4c8b642410 4c8b6c2418 4c8b742420 488b5c2428 4881ec00300000 4989e7 fc 4c89ff 31c0 b900060000 f348ab')
 h('49899f00100000')
 # Publication basename argv9; new held FD7 distinct from all historical dirs.
 h('498b7050 4989b700200000 31c9')
 L('destination.name');h('0fb606 85c0');z('destination.end');h('83f940');jae('usage');call('name.char');h('85c0');z('usage');h('48ffc6 ffc1');go('destination.name')
 L('destination.end');h('85c9');z('usage')
 # Expected historical stored-envelope body SHA-256, then exact unsigned decimal device/inode.
 h('498b7030');addr('rdi',0x1050);h('b920000000')
 L('expected.hash');h('0fb606');call('nibble');h('c0e004 88c2 48ffc6 0fb606');call('nibble');h('08d0 aa 48ffc6 ffc9');nz('expected.hash');h('803e00');nz('usage')
 for argv,off in ((0x38,0x1070),(0x40,0x1078)):
  h('498b70'+f'{argv:02x}');call('parse64');h('498987'+u(off).hex())
 h('498b7048');call('parse64');h('483dffff0000');ja('usage');store(0x1080)
 h('498bb700100000 31c9')
 L('storename');h('0fb606 85c0');z('storename.end');h('83f940');jae('usage');call('name.char');h('85c0');z('usage');h('48ffc6 ffc1');go('storename')
 L('storename.end');h('85c9');z('usage');h('41898f08100000')
 h('4d89a750020000 4d89af58020000 4c89e6 31c9')
 L('arg.name');h('0fb606 85c0');z('arg.name.end');h('83f940');jae('usage')
 call('name.char');h('85c0');z('usage');h('48ffc6 ffc1');go('arg.name')
 L('arg.name.end');h('85c9');z('usage');h('41898f20020000')
 h('4c89ee');addr('rdi',0x200);h('b920000000')
 L('arg.hex');h('0fb606');call('nibble');h('c0e004 88c2 48ffc6 0fb606');call('nibble');h('08d0 aa 48ffc6 ffc9');nz('arg.hex');h('803e00');nz('usage')
 # Decimal canonical unsigned 16-bit raw Linux waitpid status, no leading zeros.
 h('4c89f6 0fb606 83e830 83f809');ja('usage');h('85c0');nz('wait.parse')
 h('807e0100');nz('usage');go('wait.end')
 L('wait.parse');h('48ffc6 0fb616 85d2');z('wait.end');h('83ea30 83fa09');ja('usage')
 h('6bc00a 01d0 3dffff0000');ja('usage');go('wait.parse')
 L('wait.end');store(0x224)
 # Explicit blocking regular/pipe input and pipe output.
 for fd in (0,1):
  h('bf'+u(fd).hex()+' be03000000 31d2');sc(72);h('4885c0');neg('usage')
  h('a900082000');nz('usage');h('83e003 83f803');z('usage')
  h('83f8'+('01' if fd==0 else '00'));z('usage')
  h('bf'+u(fd).hex());addr('rsi',0x100);sc(5);h('4885c0');nz('usage')
  load(0x118);h('2500f00000 3d00100000');z('sink.ok.'+str(fd))
  if fd==0:h('3d00800000');z('sink.ok.0')
  go('usage');L('sink.ok.'+str(fd))
 sc(107);store(0x228)
 for fd,off in ((4,0x230),(5,0x240)):
  h('bf'+u(fd).hex());call('dir.stat');h('85c0');z('usage')
  for src,dst in ((0x100,off),(0x108,off+8)):
   h('498b87'+u(src).hex()+' 498987'+u(dst).hex())
 h('498b8730020000 493b8740020000');nz('dirs.distinct')
 h('498b8738020000 493b8748020000');z('usage')
 L('dirs.distinct')
 h('bf06000000');call('dir.stat');h('85c0');z('usage')
 for src,dst in ((0x100,0x1010),(0x108,0x1018)):
  h('498b87'+u(src).hex()+' 498987'+u(dst).hex())
 for off in (0x230,0x240):
  h('498b8710100000 493b87'+u(off).hex());nz('store.distinct.'+str(off))
  h('498b8718100000 493b87'+u(off+8).hex());z('usage')
  L('store.distinct.'+str(off))
 h('bf07000000');call('dir.stat');h('85c0');z('usage')
 for src,dst in ((0x100,0x2010),(0x108,0x2018)):
  h('498b87'+u(src).hex()+' 498987'+u(dst).hex())
 for off in (0x230,0x240,0x1010):
  h('498b8710200000 493b87'+u(off).hex());nz('dest.distinct.'+str(off))
  h('498b8718200000 493b87'+u(off+8).hex());z('usage')
  L('dest.distinct.'+str(off))
 h('bf08000000 beffffffff 31d2');sc(436);h('4885c0');nz('io')
 for fd in (2,3):h('bf'+u(fd).hex());sc(3)
 h('49c7878002000001000000 bf0d000000');addr('rsi',0x280);h('31d2 41ba08000000');sc(13);h('4885c0');nz('io')
 # Read bounded entire PZRSSUP1 envelope through EOF.
 h('4531e4')
 L('read');h('31ff 4b8db42700110000 bad1050000 4429e2');z('bad');sc(0)
 h('4883f8fc');z('read');h('4885c0');neg('io');z('eof');h('4101c4');go('read')
 L('eof');h('4181fcd1010000');jb('bad')
 h('4589a79c100000')
 h('48b8'+b'PZRSSUP1'.hex()+' 49398700110000');nz('bad')
 for off,v in ((0x1108,1),(0x110c,96),(0x1118,336)):cmpd(off,v);nz('bad')
 load(0x111c);h('85c0');z('bad');h('3d00040000');ja('bad');store(0x1090)
 h('05d0010000 413b879c100000');nz('bad')
 # Exact pinned executables, outer digest, and supported child waits.
 j('488d35','image.pins');addr('rdi',0x1120);h('b940000000 f3a6');nz('bad')
 load(0x1090);h('05b0010000');store(0x1098);h('89c6');addr('rdi',0x1100);addr('rdx',0x580);svc(1);h('85c0');nz('io')
 load(0x1098);h('498dbc0700110000');addr('rsi',0x580);h('b920000000 f3a6');nz('bad')
 load(0x1110);store(0x1088);h('85c0');z('outer.success')
 for v in (3,7,8,9,10,13):h('3d'+u(v<<8).hex());z('outer.nonsuccess')
 go('bad')
 L('outer.success');cmpd(0x1114,0);nz('bad');cmpd(0x1080,0);nz('mismatch');go('outer.wait.ok')
 L('outer.nonsuccess');cmpd(0x1114,2560);nz('bad');cmpd(0x1080,2560);nz('mismatch')
 L('outer.wait.ok');load(0x1114);store(0x108c)
 # Copy exact embedded receipt to separately checked fixed record buffer.
 addr('rsi',0x1160);addr('rdi',0x800);h('b950010000 f3a4')
 h('48b8'+b'PZRSOUT1'.hex()+' 49398700080000');nz('bad')
 for off,v in ((0x808,1),(0x80c,336)):cmpd(off,v);nz('bad')
 addr('rdi',0x800);h('be30010000');addr('rdx',0x560);svc(1);h('85c0');nz('io')
 addr('rsi',0x560);addr('rdi',0x930);h('b920000000 f3a6');nz('bad')
 # Validate independent names (not merely matching caller strings).
 for tag,off,base in (('recovery',0x828,0x8b0),('stored',0x82c,0x8f0)):
  load(off);h('85c0');z('bad');h('83f840');ja('bad');h('4189c4');addr('rsi',base);h('31c9')
  L(tag+'.name');h('4439e1');z(tag+'.padding');h('0fb606');call('name.char');h('85c0');z('bad');h('48ffc6 ffc1');go(tag+'.name')
  L(tag+'.padding');h('83f940');z(tag+'.end');h('803e00');nz('bad');h('48ffc6 ffc1');go(tag+'.padding')
  L(tag+'.end')
 for i,(off1,off2) in enumerate(((0x830,0x840),(0x830,0x850),(0x840,0x850))):
  h('498b87'+u(off1).hex()+' 493b87'+u(off2).hex());nz('distinct.'+str(i))
  h('498b87'+u(off1+8).hex()+' 493b87'+u(off2+8).hex());z('bad');L('distinct.'+str(i))
 load(0x824);h('3dffff0000');ja('bad')
 # Exact full, zero or four partial positive sync stage combinations.
 load(0x810);h('85c0');z('success');h('83f80a');z('nonsuccess');h('83f808');z('uncertain')
 for v in (3,7,9,13):h('83f8'+f'{v:02x}');z('nonstart')
 go('bad')
 L('success');cmpd(0x824,0);nz('bad');go('full')
 L('nonsuccess');cmpd(0x824,2560);nz('bad')
 L('full')
 for off,v in zip((0x814,0x818,0x81c,0x820),(1,2,2,2)):cmpd(off,v);nz('bad')
 go('admitted')
 L('nonstart')
 for off in (0x814,0x818,0x81c,0x820):cmpd(off,0);nz('bad')
 go('context')
 L('uncertain');cmpd(0x814,0);z('nonstart');cmpd(0x814,1);nz('bad')
 for i,t in enumerate(((1,0,0),(1,1,0),(2,1,1),(2,2,1))):
  for off,v in zip((0x818,0x81c,0x820),t):cmpd(off,v);nz('phase.next.'+str(i))
  go('admitted');L('phase.next.'+str(i))
 go('bad')
 L('admitted');cmpd(0x824,0);z('admitted.device');cmpd(0x824,2560);nz('bad')
 L('admitted.device');h('498b8760080000 493b8750080000');nz('bad')
 L('context')
 # Match explicit expected name/token/historical status/stored name/hash/identity
 # plus independently observed raw wait status of the resync process itself.
 for rec,exp,base,ptr in ((0x828,0x220,0x8b0,0x250),(0x82c,0x1008,0x8f0,0x1000)):
  load(rec);h('413b87'+u(exp).hex());nz('mismatch');h('89c1 498bb7'+u(ptr).hex());addr('rdi',base);h('f3a6');nz('mismatch')
 for rec,exp,size in ((0x870,0x200,32),(0x890,0x1050,32),(0x860,0x1070,16),(0x830,0x230,32),(0x850,0x1010,16)):
  addr('rsi',rec);addr('rdi',exp);h('b9'+u(size).hex()+' f3a6');nz('mismatch')
 load(0x824);h('413b8724020000');nz('mismatch')
 load(0x810);h('c1e008 413b8788100000');nz('bad')
 for fd,off in ((4,0x230),(5,0x240),(6,0x1010)):
  h('bf'+u(fd).hex());call('dir.stat');h('85c0');z('mismatch')
  for src,dst in ((0x100,off),(0x108,off+8)):
   h('498b87'+u(src).hex()+' 493b87'+u(dst).hex());nz('mismatch')
 # Canonical JSON report. Consistency, not provenance.
 addr('rax',0xc00);h('49898700050000')
 def fixed(label,b):j('488d35','out.'+label);h('b9'+u(len(b)).hex());call('append')
 fragments=[('prefix',b'{"verification":"resync-outcome-consistent","status":'),('admitted',b',"admitted":'),('attempted',b',"attempted":'),('completed',b',"completed":'),('checked',b',"checked":'),('historical',b',"historical_wait_status":'),('actual',b',"resync_wait_status":'),('name',b',"name":"'),('stored',b'","stored_name":"'),('dev',b'","expected_device":'),('ino',b',"expected_inode":'),('token',b',"token":"'),('body',b'","envelope_body_sha256":"'),('hash',b'","record_body_sha256":"'),('end',b'"}\n')]
 for (label,b),off in zip(fragments[:7],(0x810,0x814,0x818,0x81c,0x820,0x824,0x1088)):
  fixed(label,b);load(off);call('number')
 for idx,base,off in ((7,0x8b0,0x828),(8,0x8f0,0x82c)):
  fixed(*fragments[idx]);addr('rsi',base);h('418b8f'+u(off).hex());call('append')
 for idx,off in ((9,0x860),(10,0x868)):
  fixed(*fragments[idx]);h('498b87'+u(off).hex());call('number')
 for idx,off in ((11,0x870),(12,0x890),(13,0x930)):
  fixed(*fragments[idx]);addr('rsi',off);call('hex32')
 fixed(*fragments[14])
 # Exact generated canonical line, no trusting JSON parsing or supplied JSON.
 addr('rsi',0xc00);h('498b9700050000 4829f2 413b9790100000');nz('bad')
 h('89d1');addr('rdi',0x12b0);h('f3a6');nz('bad')
 # All admission complete before any output lookup or staging.
 # +2000 basename, +2010 directory ID, +2024 tmp fd,
 # +2028 inode dev/ino, +2038 expected links, +2040 metadata,
 # +2200 exact bounded reread scratch.
 call('output.dir');h('85c0');z('mismatch')
 call('pub.named');h('4885c0');z('duplicate');h('4883f8fe');nz('io')
 h('bf07000000');j('488d35','dot');h('ba02004d00 41ba80010000');sc(257)
 h('4885c0');neg('io');store(0x2024);h('89c7 be80010000');sc(91);h('4885c0');nz('io')
 call('pub.held');h('4885c0');nz('io');call('pub.shape');h('85c0');z('io')
 h('4983bf1001000000');nz('io');h('4983bf3001000000');nz('io')
 h('498b8700010000 493b8710200000');nz('io')
 for src,dst in ((0x100,0x2028),(0x108,0x2030)):
  h('498b87'+u(src).hex()+' 498987'+u(dst).hex())
 h('418bbf24200000');addr('rsi',0x1100);h('418b979c100000');sc(1);h('413b879c100000');nz('io')
 call('pub.held');h('4885c0');nz('io');call('pub.identity');h('85c0');z('io')
 addr('rsi',0x148);addr('rdi',0x2040);h('b930000000 f3a4')
 call('pub.check');h('85c0');z('io')
 h('418bbf24200000');sc(74);h('4885c0');nz('io')
 call('pub.check');h('85c0');z('io')
 # Commit by atomic no-replace link. No unlink, rename or alternate path.
 h('418bbf24200000');j('488d35','empty');h('ba07000000 4d8b9700200000 41b800100000');sc(265)
 h('4883f8ef');z('duplicate');h('4885c0');nz('io')
 h('41c7873820000001000000')
 # Link changes ctime legitimately; require same atime/mtime and pin new ctime.
 call('pub.held');h('4885c0');nz('pub.uncertain');call('pub.identity');h('85c0');z('pub.uncertain')
 addr('rsi',0x148);addr('rdi',0x2040);h('b920000000 f3a6');nz('pub.uncertain')
 addr('rsi',0x168);addr('rdi',0x2060);h('b910000000 f3a4')
 call('pub.check');h('85c0');z('pub.uncertain')
 h('418bbf24200000');sc(74);h('4885c0');nz('pub.uncertain')
 call('pub.check');h('85c0');z('pub.uncertain')
 h('bf07000000');sc(74);h('4885c0');nz('pub.uncertain')
 call('pub.check');h('85c0');z('pub.uncertain')
 # Report outer verification plus independently reconstructed inner report.
 addr('rax',0x1800);h('49898700050000')
 outer=[('outer.prefix',b'{"inspection":"supervised-resync-consistent","supervisor_wait_status":'),('outer.verifier',b',"verifier_wait_status":'),('outer.hash',b',"supervised_body_sha256":"'),('outer.receipt',b'","receipt":'),('outer.end',b'}\n')]
 fixed(*outer[0]);load(0x1080);call('number')
 fixed(*outer[1]);load(0x108c);call('number')
 fixed(*outer[2]);addr('rsi',0x580);call('hex32')
 fixed(*outer[3]);addr('rsi',0xc00);load(0x1090);h('ffc8 89c1');call('append')
 fixed(*outer[4]);addr('rsi',0x1800);h('498b9700050000 4829f2 41899708050000 bf01000000');sc(1);h('413b8708050000');nz('delivery')
 load(0x810);h('85c0');z('ok');h('bf0a000000');go('exit')
 L('ok');h('31ff');go('exit')
 L('number');addr('rdi',0x54f);h('b90a000000')
 L('number.loop');h('31d2 48f7f1 80c230 48ffcf 8817 4885c0');nz('number.loop')
 h('4889fe');addr('rax',0x54f);h('4829f0 89c1');call('append');h('c3')
 L('append');h('498bbf00050000 f3a4 4989bf00050000 c3')
 L('digit');h('0430 498bbf00050000 aa 4989bf00050000 c3')
 L('hex32');h('498bbf00050000 b920000000');j('488d1d','hex.table')
 L('hex.loop');h('ac 0fb6d0 89d0 c1e804 83e20f 8a0403 aa 8a0413 aa ffc9');nz('hex.loop');h('4989bf00050000 c3')
 # EAX char, ECX index. Return 1 valid, 0 invalid.
 L('name.char');h('3c30');jb('name.punct');h('3c39');jbe('char.ok')
 h('3c41');jb('name.punct');h('3c5a');jbe('char.ok')
 h('3c61');jb('name.punct');h('3c7a');jbe('char.ok')
 L('name.punct');h('85c9');z('char.bad')
 for c in ('2d','2e','5f'):h('3c'+c);z('char.ok')
 L('char.bad');h('31c0 c3')
 L('char.ok');h('b801000000 c3')
 L('nibble');h('83e830 83f809');jbe('nibble.ok');h('83e827 83f80a');jb('usage');h('83f80f');ja('usage')
 L('nibble.ok');h('c3')
 L('dir.stat');h('be03000000 31d2');sc(72);h('4885c0');neg('char.bad');h('a903002000');nz('char.bad')
 addr('rsi',0x100);sc(5);h('4885c0');nz('char.bad')
 load(0x118);h('89c2 2500f00000 3d00400000');nz('char.bad');h('f7c212000000');nz('char.bad')
 load(0x11c);h('413b8728020000');nz('char.bad');go('char.ok')
 # Strict decimal u64 parser. No leading zero, signs or overflow.
 L('parse64');h('0fb606 83e830 83f809');ja('usage');h('85c0');nz('parse64.more')
 h('807e0100');nz('usage');h('c3')
 L('parse64.more');h('b90a000000')
 L('parse64.loop');h('48ffc6 440fb60e 4585c9');z('parse64.end')
 h('4183e930 4183f909');ja('usage')
 h('48f7e1 4885d2');nz('usage');h('4c01c8');jb('usage');go('parse64.loop')
 L('parse64.end');h('c3')
 # Recheck all four held directory identities plus regular inode,
 # mode, owner, size, link count, exact bytes and stable timestamps.
 L('output.dir')
 for fd,off in ((4,0x230),(5,0x240),(6,0x1010),(7,0x2010)):
  h('bf'+u(fd).hex());call('dir.stat');h('85c0');z('char.bad')
  for src,dst in ((0x100,off),(0x108,off+8)):
   h('498b87'+u(src).hex()+' 493b87'+u(dst).hex());nz('char.bad')
 go('char.ok')
 L('pub.held');h('418bbf24200000');addr('rsi',0x100);sc(5);h('c3')
 L('pub.named');h('bf07000000 498bb700200000');addr('rdx',0x100);h('41ba00010000');sc(262);h('c3')
 L('pub.shape');cmpd(0x118,0x8180);nz('char.bad');load(0x11c);h('413b8728020000');nz('char.bad');go('char.ok')
 L('pub.identity');call('pub.shape');h('85c0');z('char.bad')
 for src,dst in ((0x100,0x2028),(0x108,0x2030),(0x110,0x2038),(0x130,0x109c)):
  h('498b87'+u(src).hex())
  if src in (0x110,0x130):h('418b97'+u(dst).hex()+' 4839d0')
  else:h('493b87'+u(dst).hex())
  nz('char.bad')
 go('char.ok')
 L('pub.times');addr('rsi',0x148);addr('rdi',0x2040);h('b930000000 f3a6');nz('char.bad');go('char.ok')
 L('pub.check');call('output.dir');h('85c0');z('char.bad')
 call('pub.held');h('4885c0');nz('char.bad');call('pub.identity');h('85c0');z('char.bad');call('pub.times');h('85c0');z('char.bad')
 h('418bbf24200000');addr('rsi',0x2200);h('bad1050000 4531d2');sc(17)
 h('413b879c100000');nz('char.bad');addr('rsi',0x2200);addr('rdi',0x1100);h('418b8f9c100000 f3a6');nz('char.bad')
 call('pub.held');h('4885c0');nz('char.bad');call('pub.identity');h('85c0');z('char.bad');call('pub.times');h('85c0');z('char.bad')
 cmpd(0x2038,0);z('pub.dirs')
 call('pub.named');h('4885c0');nz('char.bad');call('pub.identity');h('85c0');z('char.bad');call('pub.times');h('85c0');z('char.bad')
 L('pub.dirs');call('output.dir');h('c3')
 L('duplicate');h('bf07000000');go('exit')
 L('pub.uncertain');h('bf08000000');go('exit')
 L('delivery');h('bf0e000000');go('exit')
 L('usage');h('bf01000000');go('exit')
 L('io');h('bf03000000');go('exit')
 L('bad');h('bf09000000');go('exit')
 L('mismatch');h('bf0d000000')
 L('exit');sc(60);h('0f0b')
 for label,b in fragments+outer:L('out.'+label);a.b.extend(b)
 L('dot');a.b.extend(b'.\0');L('empty');a.b.extend(b'\0')
 L('image.pins');a.b.extend(b''.join(bytes.fromhex(AZ.PINS[n][1]) for n in ('recover','verify')))
 L('hex.table');a.b.extend(b'0123456789abcdef')
 return a.finish(),rs
def evidence():
 for n,b in AS.evidence().items():assert (ROOT/'r28ba/fixtures'/n).read_bytes()==b,n
 cat,cs,_=W.parse_base();n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha=(id,v,b,size,al,k)
 assert sha is not None
 code,rs=verifier();comps=[(0,0,code,len(code),16,0),sha]
 elf=W.linked(comps,rs)
 return {'supervised-resync-publish.elf':elf,'supervised-resync-publish.pzs':W.wire(cat,comps,rs),'supervised-resync-publish.hex':(elf.hex(' ')+'\n').encode()}
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  q=out/n;q.write_bytes(b);q.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),A.sha(b))
if __name__=='__main__':build(Path(sys.argv[1]))
