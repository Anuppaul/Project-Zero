"""Literal native PZWSUP01 admission and explicit no-replace publication."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('prior_supervisor',ROOT/'r28as/layout.py')
AS=importlib.util.module_from_spec(spec);spec.loader.exec_module(AS)
A,W,u=AS.A,AS.W,AS.u
def verifier():
 a=W.Image();h,L,j=a.h,a.label,a.rel;rs=[]
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);jb=lambda x:j('0f82',x);ja=lambda x:j('0f87',x);jae=lambda x:j('0f83',x);jbe=lambda x:j('0f86',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def sc(n):h('b8'+u(n).hex()+' 0f05')
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 def addr(reg,off):h({'rsi':'498db7','rdi':'498dbf','rdx':'498d97','rax':'498d87'}[reg]+u(off).hex())
 def load(off):h('418b87'+u(off).hex())
 def store(off):h('418987'+u(off).hex())
 def cmpd(off,v):h('4181bf'+u(off,v).hex())
 # +0 inner receipt, +100 stat, +200 expected token,
 # +220 name length, +224 observed raw wait status, +228 euid,
 # +230..+248 directory identities, +250 name ptr, +258 token ptr,
 # +260 receipt digest, +280 sigaction, +300 canonical inner JSON,
 # +500 cursor, +540 decimal scratch, +560 outer digest, +800 envelope
 # (849 byte cap), +c00 final JSON.
 h('48833c2405');nz('usage')
 h('4c8b642410 4c8b6c2418 4c8b742420 488b5c2428 4881ec00200000 4989e7 fc 4c89ff 31c0 b900040000 f348ab')
 h('49899f00100000 4889de 31c9')
 L('outname');h('0fb606 85c0');z('outname.end');h('83f940');jae('usage');call('name.char');h('85c0');z('usage');h('48ffc6 ffc1');go('outname')
 L('outname.end');h('85c9');z('usage')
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
 # Explicit read input, write output. Blocking regular/pipe input only;
 # blocking pipe/FIFO output only; don't alter caller flags.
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
  h('498b8710100000 493b87'+u(off).hex());nz('out.distinct.'+str(off))
  h('498b8718100000 493b87'+u(off+8).hex());z('usage')
  L('out.distinct.'+str(off))
 h('bf07000000 beffffffff 31d2');sc(436);h('4885c0');nz('io')
 for fd in (2,3):h('bf'+u(fd).hex());sc(3)
 h('49c7878002000001000000 bf0d000000');addr('rsi',0x280);h('31d2 41ba08000000');sc(13);h('4885c0');nz('io')
 # Exact bounded envelope input through EOF, cap 849 (one trailing probe).
 h('4531e4')
 L('read');h('31ff 4b8db42700080000 ba51030000 4429e2');z('bad');sc(0)
 h('4883f8fc');z('read');h('4885c0');neg('io');z('eof');h('4101c4');go('read')
 L('eof');h('4589a720100000');h('4181fc51010000');jb('bad')
 h('48b8'+b'PZWSUP01'.hex()+' 49398700080000');nz('bad')
 for off,v in ((0x808,1),(0x80c,96),(0x818,208)):cmpd(off,v);nz('bad')
 load(0x81c);h('85c0');z('bad');h('3d00020000');ja('bad')
 h('0550010000 4439e0');nz('bad')
 # Outer digest authenticates no origin; exact body integrity and pinned image IDs.
 addr('rdi',0x800);h('4489e6 83ee20');addr('rdx',0x560);svc(1);h('85c0');nz('io')
 load(0x81c);h('498db40730090000');addr('rdi',0x560);h('b920000000 f3a6');nz('bad')
 j('488d35','image.pins');addr('rdi',0x820);h('b940000000 f3a6');nz('bad')
 addr('rsi',0x860);addr('rdi',0);h('b9d0000000 f3a4')
 h('48b8'+b'PZWOUT01'.hex()+' 493907');nz('bad')
 for off,v in ((8,1),(12,208),(44,0)):cmpd(off,v);nz('bad')
 # independently rehash all committed fields.
 addr('rdi',0);h('beb0000000');addr('rdx',0x260);svc(1);h('85c0');nz('io')
 addr('rsi',0x260);addr('rdi',176);h('b920000000 f3a6');nz('bad')
 # Validate receipt's own canonical name and zero padding, independent of argv.
 load(40);h('85c0');z('bad');h('83f840');ja('bad');h('4189c4');addr('rsi',80);h('31c9')
 L('record.name');h('4439e1');z('record.padding');h('0fb606');call('name.char');h('85c0');z('bad');h('48ffc6 ffc1');go('record.name')
 L('record.padding');h('83f940');z('record.name.end');h('803e00');nz('bad');h('48ffc6 ffc1');go('record.padding')
 L('record.name.end')
 # Distinct identities and exact phase/status semantics.
 h('498b4730 493b4740');nz('record.distinct');h('498b4738 493b4748');z('bad')
 L('record.distinct');load(16);h('85c0');z('success');h('83f808');z('uncertain')
 for v in (3,9,12,13):h('83f8'+f'{v:02x}');z('nonstart')
 go('bad')
 L('success')
 for off,v in ((20,1),(24,4),(28,4),(32,4),(36,1)):cmpd(off,v);nz('bad')
 go('context')
 L('nonstart')
 for off in (20,24,28,32,36):cmpd(off,0);nz('bad')
 go('context')
 L('uncertain');cmpd(20,1);nz('bad');cmpd(36,0);nz('bad')
 load(24);h('85c0');z('bad');h('83f804');ja('bad')
 # EAX attempted, ECX completed, EDX checked.
 h('418b4f1c 418b5720 39c1');z('completed')
 h('ffc8 39c1');nz('bad');h('39ca');nz('bad');go('context')
 L('completed');h('83f804');nz('check.failed');h('39c2');z('context')
 L('check.failed');h('ffc8 39c2');nz('bad')
 L('context')
 # Internal agreement: producer raw wait must equal record status <<8;
 # independent verifier must return exactly 0 / 10 according to producer.
 load(16);h('c1e008 413b8710080000');nz('bad');h('85c0');nz('pair.nonzero')
 cmpd(0x814,0);nz('bad');go('pair.ok')
 L('pair.nonzero');cmpd(0x814,2560);nz('bad')
 L('pair.ok')
 # Bounded canonical JSON. Not an authenticated result: "consistent".
 addr('rax',0x300);h('49898700050000')
 def fixed(label,b):j('488d35','out.'+label);h('b9'+u(len(b)).hex());call('append')
 fragments=[('prefix',b'{"verification":"consistent","status":'),('admitted',b',"admitted":'),('attempted',b',"attempted":'),('completed',b',"completed":'),('checked',b',"checked":'),('final',b',"final":'),('name',b',"name":"'),('token',b'","token":"'),('hash',b'","record_body_sha256":"'),('end',b'"}\n')]
 fixed(*fragments[0]);load(16);h('83f80a');jb('status.one')
 h('498bbf00050000 c60731 48ffc7 4989bf00050000 83e80a')
 L('status.one');call('digit')
 for (label,b),off in zip(fragments[1:6],(20,24,28,32,36)):
  fixed(label,b);load(off);call('digit')
 fixed(*fragments[6]);addr('rsi',80);h('418b4f28');call('append')
 fixed(*fragments[7]);addr('rsi',144);call('hex32')
 fixed(*fragments[8]);addr('rsi',176);call('hex32')
 fixed(*fragments[9])
 # Reconstruct exact AR JSON byte for byte, not generic permissive parsing.
 addr('rsi',0x300);h('498b8f00050000 4829f1 413b8f1c080000');nz('bad')
 addr('rdi',0x930);h('f3a6');nz('bad')
 L('external.context')
 # Context match: exact caller name/token, raw wait status normal exit,
 # and actual explicit directory inode identities independently fetched.
 load(40);h('413b8720020000');nz('mismatch');h('89c1 498bb750020000');addr('rdi',80);h('f3a6');nz('mismatch')
 addr('rsi',0x200);addr('rdi',144);h('b920000000 f3a6');nz('mismatch')
 load(0x814);h('413b8724020000');nz('mismatch')
 addr('rsi',0x230);addr('rdi',48);h('b920000000 f3a6');nz('mismatch')
 for fd,off in ((4,0x230),(5,0x240)):
  h('bf'+u(fd).hex());call('dir.stat');h('85c0');z('mismatch')
  for src,dst in ((0x100,off),(0x108,off+8)):
   h('498b87'+u(src).hex()+' 493b87'+u(dst).hex());nz('mismatch')
 # No output-side effects before complete independent admission.
 # +1000 output name, +1010 directory identity, +1020 envelope length,
 # +1024 tmp fd, +1028 inode dev/ino, +1038 expected link count,
 # +1400 reread scratch. Retain all exact input bytes.
 call('output.dir');h('85c0');z('mismatch')
 call('pub.named');h('4885c0');z('duplicate');h('4883f8fe');nz('io')
 h('bf06000000');j('488d35','dot');h('ba02004900 41ba80010000');sc(257)
 h('4885c0');neg('io');store(0x1024);h('89c7 be80010000');sc(91);h('4885c0');nz('io')
 call('pub.held');h('4885c0');nz('io');call('pub.shape');h('85c0');z('io')
 h('4983bf1001000000');nz('io');h('4983bf3001000000');nz('io')
 h('498b8700010000 493b8710100000');nz('io')
 for src,dst in ((0x100,0x1028),(0x108,0x1030)):
  h('498b87'+u(src).hex()+' 498987'+u(dst).hex())
 # Strict single bounded write, no retry on short write.
 h('418bbf24100000');addr('rsi',0x800);h('418b9720100000');sc(1);h('413b8720100000');nz('io')
 call('pub.check');h('85c0');z('io')
 h('418bbf24100000');sc(74);h('4885c0');nz('io')
 call('pub.check');h('85c0');z('io')
 # Namespace commit; no replacement, never unlink even on uncertainty.
 h('418bbf24100000');j('488d35','empty');h('ba06000000 4d8b9700100000 41b800100000');sc(265)
 h('4883f8ef');z('duplicate');h('4885c0');nz('io')
 h('41c7873810000001000000')
 call('pub.check');h('85c0');z('pub.uncertain')
 h('418bbf24100000');sc(74);h('4885c0');nz('pub.uncertain')
 call('pub.check');h('85c0');z('pub.uncertain')
 h('bf06000000');sc(74);h('4885c0');nz('pub.uncertain')
 call('pub.check');h('85c0');z('pub.uncertain')
 # Output independent envelope-consistency report only after all checks.
 addr('rax',0xc00);h('49898700050000')
 outer=[('outer.prefix',b'{"verification":"envelope-consistent","supervisor_wait_status":'),('outer.recover',b',"recovery_wait_status":'),('outer.verify',b',"verifier_wait_status":'),('outer.hash',b',"envelope_body_sha256":"'),('outer.outcome',b'","outcome":'),('outer.end',b'}\n')]
 fixed(*outer[0]);load(0x224);call('number')
 fixed(*outer[1]);load(0x810);call('number')
 fixed(*outer[2]);load(0x814);call('number')
 fixed(*outer[3]);addr('rsi',0x560);call('hex32')
 fixed(*outer[4]);addr('rsi',0x300);h('418b8f1c080000 ffc9');call('append')
 fixed(*outer[5]);addr('rsi',0xc00);h('498b9700050000 4829f2 41899708050000 bf01000000');sc(1);h('413b8708050000');nz('delivery')

 load(16);h('85c0');z('ok');h('bf0a000000');go('exit')
 L('ok');h('31ff');go('exit')
 # EAX unsigned decimal, at most 5 digits for admitted raw statuses.
 L('number');addr('rdi',0x54f);h('b90a000000')
 L('number.loop');h('31d2 f7f1 80c230 48ffcf 8817 85c0');nz('number.loop')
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
 # Check output authority, exact shape, held/named identity and bytes.
 L('output.dir');h('bf06000000');call('dir.stat');h('85c0');z('char.bad')
 for src,dst in ((0x100,0x1010),(0x108,0x1018)):
  h('498b87'+u(src).hex()+' 493b87'+u(dst).hex());nz('char.bad')
 go('char.ok')
 L('pub.held');h('418bbf24100000');addr('rsi',0x100);sc(5);h('c3')
 L('pub.named');h('bf06000000 498bb700100000');addr('rdx',0x100);h('41ba00010000');sc(262);h('c3')
 L('pub.shape');cmpd(0x118,0x8180);nz('char.bad');load(0x11c);h('413b8728020000');nz('char.bad');go('char.ok')
 L('pub.identity');call('pub.shape');h('85c0');z('char.bad')
 for src,dst in ((0x100,0x1028),(0x108,0x1030),(0x110,0x1038),(0x130,0x1020)):
  h('498b87'+u(src).hex())
  if src in (0x110,0x130):h('418b97'+u(dst).hex()+' 4839d0')
  else:h('493b87'+u(dst).hex())
  nz('char.bad')
 go('char.ok')
 L('pub.check');call('output.dir');h('85c0');z('char.bad')
 call('pub.held');h('4885c0');nz('char.bad');call('pub.identity');h('85c0');z('char.bad')
 h('418bbf24100000');addr('rsi',0x1400);h('ba51030000 4531d2');sc(17)
 h('413b8720100000');nz('char.bad');addr('rsi',0x1400);addr('rdi',0x800);h('418b8f20100000 f3a6');nz('char.bad')
 call('pub.held');h('4885c0');nz('char.bad');call('pub.identity');h('85c0');z('char.bad')
 cmpd(0x1038,0);z('char.ok')
 call('pub.named');h('4885c0');nz('char.bad');call('pub.identity');h('c3')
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
 L('image.pins');a.b.extend(b''.join(bytes.fromhex(AS.PINS[n][1]) for n in ('recover','verify')))
 L('hex.table');a.b.extend(b'0123456789abcdef')
 return a.finish(),rs
def evidence():
 for n,b in AS.evidence().items():assert (ROOT/'r28as/fixtures'/n).read_bytes()==b,n
 cat,cs,_=W.parse_base();n=struct.unpack_from('<I',cat,12)[0];pos=24+56*n;sha=None
 for i in range(n):
  id,v,size,al,k,r=struct.unpack_from('<6I',cat,24+56*i);b=cat[pos:pos+size];pos+=size
  if id==1:sha=(id,v,b,size,al,k)
 assert sha is not None
 code,rs=verifier();comps=[(0,0,code,len(code),16,0),sha]
 elf=W.linked(comps,rs)
 return {'envelope-publish.elf':elf,'envelope-publish.pzs':W.wire(cat,comps,rs),'envelope-publish.hex':(elf.hex(' ')+'\n').encode()}
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  q=out/n;q.write_bytes(b);q.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),A.sha(b))
if __name__=='__main__':build(Path(sys.argv[1]))
