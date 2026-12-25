"""Literal x86-64 install coordinator. Pinned KV and KW native children, layout-only Python."""
import hashlib,importlib.util,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('_kh_layout',ROOT/'r23kh/layout.py');KH=importlib.util.module_from_spec(spec);spec.loader.exec_module(KH)
Image=KH.Image;imm=KH.imm
def layout(probe=None):
 assert probe in (None,'intent','stage','receipt','staged-ack','active','retired','journal-created','fail-intent-sync','fail-receipt-sync','fail-retire-sync','kw-sealed','kv-sealed')
 kv=KH.pinned('r23kv/sync-stage-native',61816,'d9c5cfaba4b0c1a6ac5e2b3a31aa6683a7ff3fe65e3ee94a00da4bd9825ea5cc')
 kw=KH.pinned('r23kw/lifecycle-native',22915,'b1050466d8d3045690dafda0bbc245ecd5944533acaf717c1117001f475d70af')
 parser=KH.pinned('r23kb/state-check',959,'90ea20dfe553932fe87c8ecdd2de11443eca9cd619a7200ed691da87bf17c3c5')[355:]
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);bad=lambda op='0f85':j(op,'bad');go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 PID,TIMER,EXE,PARENT,WORK,STAGE,DIAG,OUT,CHILD,PFD,UID,MODE,DC,FC,CUR,MARKFD,NAME_LEN=range(0,68,4)
 EXPECT,GENARG,RECEIPT,OUTLEN,OLDPTR=768,776,784,788,792
 BUF,OLD,ARGS,ACK=800,1320,1400,1500
 ST,ST2,MARK,READMARK,NAME,ALT,ARGV,ENV,POLL,STATUS,ITS,MASK,DIRFDS=80,224,368,432,496,560,624,648,656,672,680,712,720
 def syscall(n):h('b8'+imm(n)+' 0f05')
 def neg():h('4885c0');bad('0f88')
 def zero():h('4885c0');bad()
 def save(o):h('41898424'+imm(o))
 def saveq(o):h('49898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def edi(o):h('418bbc24'+imm(o))
 def esi(o):h('418bb424'+imm(o))
 def rdi(o):h('498dbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 def set32(o,n):h('41c78424'+imm(o)+imm(n))
 def set64(o,n):h('49c78424'+imm(o)+imm(n))
 def ptr(o,label):j('488d05',label);saveq(o)
 def close(o):edi(o);syscall(3);zero()
 def stat(o,d=ST):edi(o);rsi(d);syscall(5);zero()
 def own():get(UID);h('413b8424'+imm(ST+28));bad()
 def mode(n):h('4181bc24'+imm(ST+24)+imm(n));bad()
 def dircheck(o):stat(o);own();mode(0o40700)
 def sync(o):edi(o);syscall(74);zero()
 def mark(p):
  if probe==p:
   syscall(39);h('89c7 be13000000');syscall(62);zero()
 def fail_sync(label):
  if probe==label:h('bfffffffff');syscall(74);zero()
 def opendir(fd,label,dest):
  edi(fd);j('488d35',label);h('ba00000b00 4531d2');syscall(257);neg();save(dest);dircheck(dest)
 def recids():
  # First 40 bytes record bind to parent and workspace device/inode.
  j('488d05','magic');h('488b00');saveq(MARK)
  stat(PARENT)
  for x,y in [(0,8),(8,16)]:getq(ST+x);saveq(MARK+y)
  stat(WORK)
  for x,y in [(0,24),(8,32)]:getq(ST+x);saveq(MARK+y)
 def same_identity(fd,dirfd,nametype,name):
  stat(fd)
  edi(dirfd)
  if nametype=='ctx':rsi(name)
  else:j('488d35',name)
  h('498d9424'+imm(ST2)+' 41ba00010000');syscall(262);zero()
  for off in (0,8):getq(ST+off);h('493b8424'+imm(ST2+off));bad()
  # Mode and owner checked for dirs/marker separately and on both stat results.
  get(ST+24);h('413b8424'+imm(ST2+24));bad();get(ST+28);h('413b8424'+imm(ST2+28));bad()
 def alt(prefix,n):
  rdi(ALT);j('488d35',prefix);h('b9'+imm(n)+' f3a4 4531c0');j('4c8d0d','hex')
  L(prefix+'.loop');h('430fb68404'+imm(MARK+40)+' 89c2 c1e804 83e20f 418a0401 aa 418a0411 aa 41ffc0 4183f810');nz(prefix+'.loop')
  h('31c0 aa');set32(NAME_LEN,n+32)
 def rename(olddir,oldtype,old,newdir,newtype,new):
  edi(olddir)
  if oldtype=='ctx':rsi(old)
  else:j('488d35',old)
  h('418b9424'+imm(newdir))
  if newtype=='ctx':h('4d8d9424'+imm(new))
  else:j('4c8d15',new)
  h('41b801000000');syscall(316);zero()
 def ack(ctx,n=None):
  if n is None:get(NAME_LEN);h('89c2')
  else:h('ba'+imm(n))
  h('bf01000000');rsi(ctx);syscall(1)
  if n is None:h('413b8424'+imm(NAME_LEN));bad()
  else:h('483d'+imm(n));bad()
  h('31ff');go('exit')
 def write(fd,ctx,n):
  edi(fd) if fd!=1 else h('bf01000000')
  rsi(ctx);h('ba'+imm(n));syscall(1);h('483d'+imm(n));bad()
 def readfile(label,o,ctx,n,optional=False):
  edi(WORK);j('488d35',label);h('ba00080a00 4531d2');syscall(257)
  if optional:h('4883f8fe');z('no.receipt')
  neg();save(o);stat(o);own();mode(0o100600);h('4983bc24'+imm(ST+16)+'01');bad();h('4983bc24'+imm(ST+48)+f'{n:02x}');bad()
  edi(o);rsi(ctx);h('ba'+imm(n)+' 4531d2');syscall(17);h('483d'+imm(n));bad()
 def createfile(label,o,ctx,n):
  edi(WORK);j('488d35',label);h('bac2000a00 41ba80010000');syscall(257);neg();save(o);write(o,ctx,n);fail_sync('fail-intent-sync' if label=='marker' else 'fail-receipt-sync');sync(o);sync(WORK)
 def childop(kind,op):
  # Fresh sealed executable + capture files for each operation.
  for label,o in [('outname',OUT),('diagname',DIAG)]:
   j('488d3d',label);h('be0b000000');syscall(319);neg();save(o)
  j('488d3d','exename');h('be13000000');syscall(319);neg();save(EXE)
  j('4c8d2d',kind);h('41be'+imm(len(kv if kind=='kv' else kw)));call('seal')
  if op in ('status','create'):mark(kind+'-sealed')
  ptr(ARGS,'argname');offset=8
  if kind=='kw':ptr(ARGS+offset,'dot');offset+=8
  ptr(ARGS+offset,'op.'+op);offset+=8
  if op=='activate':
   getq(GENARG);saveq(ARGS+offset);rsi(NAME);h('4889f0');saveq(ARGS+offset+8);offset+=16
  set64(ARGS+offset,0);call('run');close(EXE)
  stat(DIAG);h('4983bc24'+imm(ST+48)+'00');bad();close(DIAG)
  stat(OUT);getq(ST+48);h('483d00020000');bad('0f87');h('4885c0');bad('0f84');save(OUTLEN)
  edi(OUT);rsi(BUF);get(OUTLEN);h('89c2 4531d2');syscall(17);h('413b8424'+imm(OUTLEN));bad();close(OUT)
 def state():
  rsi(BUF);get(OUTLEN);h('89c2');call('parse.state')
 def emit(label,n):
  h('bf01000000');j('488d35',label);h('ba'+imm(n));syscall(1);h('483d'+imm(n));bad()
 def emitstate():
  # Prefix pointer and length selected in OLDPTR/DC. One bounded acknowledgement write.
  rdi(ACK);getq(OLDPTR);h('4889c6');get(DC);h('89c1 f3a4')
  rsi(BUF);get(OUTLEN);h('89c1 f3a4');get(DC);h('41038424'+imm(OUTLEN));save(NAME_LEN)
  h('bf01000000');rsi(ACK);get(NAME_LEN);h('89c2');syscall(1);h('413b8424'+imm(NAME_LEN));bad()
 def retire(prefix,n):
  same_identity(WORK,PARENT,'label','work');same_identity(MARKFD,WORK,'label','marker');alt(prefix,n)
  rename(PARENT,'label','work',PARENT,'ctx',ALT);fail_sync('fail-retire-sync');sync(PARENT);mark('retired')
 # Parse exact install/recover mode and canonical nonnegative generation before touching parent.
 h('4989e5 4881ec00100000 4989e4 fc 4c89e7 31c0 b900020000 f348ab')
 h('49837d0002');z('arg.recover');h('49837d0003');bad()
 h('498b4510 8138696e7374');bad();h('81780374616c6c');bad();h('80780700');bad()
 set32(MODE,1);h('498b4518');saveq(GENARG);h('4889c6 4531c0 803e00');bad('0f84')
 h('803e30');nz('arg.digit');h('807e0100');bad()
 L('arg.digit');h('0fb606 84c0');z('arg.done');h('83e830 83f809');bad('0f87');h('4d6bc00a');bad('0f80');h('4901c0');bad('0f80');h('48ffc6');go('arg.digit')
 L('arg.done');h('49b9feffffffffffff7f 4d39c8');bad('0f87');h('4d898424'+imm(EXPECT));go('arg.ok')
 L('arg.recover');h('498b4510 81387265636f');bad();h('81780476657200');bad();set32(MODE,2)
 L('arg.ok')
 for fd in range(4):h('bf'+imm(fd)+' be01000000 31d2');syscall(72);neg()
 h('bf03000000 be02000000 ba01000000');syscall(72);zero()
 h('bf04000000 beffffffff 31d2');syscall(436);zero()
 syscall(107);save(UID);h('bf03000000');j('488d35','dot');h('ba00000b00 4531d2');syscall(257);neg();save(PARENT);dircheck(PARENT)
 h('bf3f000000');syscall(95)
 # Reset SIGCHLD and block SIGPIPE. Parent deadline bounds child waits, not filesystem or output.
 h('bf11000000');rsi(ACK);h('31d2 41ba08000000');syscall(13);zero()
 set64(MASK,0x1000);h('31ff');rsi(MASK);h('31d2 41ba08000000');syscall(14);zero()
 syscall(39);save(PID);h('bf01000000 be00080800');syscall(283);neg();save(TIMER)
 set64(ITS+16,60);edi(TIMER);h('31f6 498d9424'+imm(ITS)+' 4531d2');syscall(286);zero()
 get(MODE);h('83f802');z('recover')
 childop('kw','status');state();h('493b8424'+imm(EXPECT));bad()
 # Save old current (or zero for empty state).
 h('4885d2');z('old.empty');h('4889d6');rdi(OLD);h('b92a000000 f3a4');L('old.empty')
 edi(PARENT);j('488d35','work');h('bac0010000');syscall(258);zero();mark('journal-created')
 opendir(PARENT,'work',WORK);edi(WORK);h('be06000000');syscall(73);zero();recids()
 rdi(MARK+40);h('be10000000 31d2');syscall(318);h('4883f810');bad()
 getq(EXPECT);saveq(MARK+56);createfile('marker',MARKFD,MARK,64);sync(PARENT);mark('intent')
 childop('kv','create');h('4183bc24'+imm(OUTLEN)+'2b');bad()
 rsi(BUF);rdi(NAME);h('b92b000000 f3a4');call('name.check');mark('stage')
 createfile('receipt',RECEIPT,NAME,43);mark('receipt')
 # Single atomic <= PIPE_BUF staged acknowledgement. NAME remains NUL terminated for exec argv afterwards.
 rdi(ACK);j('488d35','staged.text');h('b907000000 f3a4');rsi(NAME);h('b92b000000 f3a4');write(1,ACK,50);mark('staged-ack')
 h('41c68424'+imm(NAME+42)+'00');childop('kw','activate');state();h('49898c24'+imm(OLDPTR));h('48ffc8 493b8424'+imm(EXPECT));bad()
 h('4885d2');z('bad');h('4889d6');rdi(NAME);h('b92a000000 f3a6');bad()
 h('498b8c24'+imm(OLDPTR));h('4180bc24'+imm(OLD)+'00');nz('previous.exists');h('4885c9');bad();go('active.checked')
 L('previous.exists');h('4885c9');z('bad');h('4889ce');rdi(OLD);h('b92a000000 f3a6');bad()
 L('active.checked');mark('active');retire('doneprefix',12);ptr(OLDPTR,'active.text');set32(DC,7);emitstate();go('success')
 # Recovery validates intent + optional receipt; never calls activation.
 L('recover');edi(PARENT);j('488d35','work');h('ba00000b00 4531d2');syscall(257);h('4883f8fe');z('clean');neg();save(WORK);dircheck(WORK)
 edi(WORK);h('be06000000');syscall(73);zero();recids();readfile('marker',MARKFD,READMARK,64)
 rdi(MARK);rsi(READMARK);h('b928000000 f3a6');bad()
 rsi(READMARK+40);rdi(MARK+40);h('b918000000 f3a4');getq(MARK+56);h('49b9feffffffffffff7f 4c39c8');bad('0f87');saveq(EXPECT)
 readfile('receipt',RECEIPT,NAME,43,True);call('name.check');set32(FC,1);close(RECEIPT)
 L('no.receipt');childop('kv','recover') # pinned KV guarantees exact clean/quarantine output on success.
 childop('kw','recover');state()
 # Classify observed current, not historical activation or durability.
 get(FC);h('85c0');z('unidentified');state();h('48ffc8'); # generation - 1
 h('493b8424'+imm(EXPECT));nz('notcurrent');h('4885d2');z('notcurrent');h('4889d6');rdi(NAME);h('b92a000000 f3a6');nz('notcurrent')
 ptr(OLDPTR,'recovered.active');set32(DC,17);go('recovered')
 L('notcurrent');ptr(OLDPTR,'recovered.not');set32(DC,22);go('recovered')
 L('unidentified');ptr(OLDPTR,'recovered.unknown');set32(DC,23)
 L('recovered');retire('recoveredprefix',17)
 emitstate();go('success')
 L('clean');emit('cleantext',6);go('success')
 L('success');h('31ff');go('exit')
 L('bad');h('bf01000000');L('exit');syscall(60);h('0f0b')
 L('name.check');rdi(NAME);j('488d35','stageprefix');h('b90a000000 f3a6');bad()
 h('41b80a000000');L('name.loop');h('430fb68404'+imm(NAME)+' 3c30');bad('0f82');h('3c39');j('0f86','name.next');h('3c61');bad('0f82');h('3c66');bad('0f87')
 L('name.next');h('41ffc0 4183f82a');nz('name.loop');h('4180bc24'+imm(NAME+42)+'0a');bad();h('c3')
 L('parse.state');h('83fa30');nz('parse.canonical');rdi(BUF);j('488d35','empty.state');h('b930000000 f3a6');nz('parse.canonical');h('31c0 31d2 31c9 c3')
 L('parse.canonical');rsi(BUF);get(OUTLEN);h('89c2');call('parser');h('4885c0');bad('0f88');h('c3')
 L('seal');h('4585f6');z('sealed');edi(EXE);h('4c89ee 4489f2');syscall(1);h('4883f8fc');z('seal');h('4885c0');bad('0f8e');h('4901c5 4129c6');go('seal')
 L('sealed');edi(EXE);h('be40010000');syscall(91);zero();edi(EXE);h('be09040000 ba3f000000');syscall(72);zero();edi(EXE);h('be0a040000 31d2');syscall(72);h('83f83f');bad();h('c3')
 L('run');syscall(57);neg();z('child');save(CHILD);edi(CHILD);h('31f6');syscall(434);h('4885c0');j('0f88','killchild');save(PFD)
 get(TIMER);save(POLL);set32(POLL+4,1);get(PFD);save(POLL+8);set32(POLL+12,1)
 L('poll');rdi(POLL);h('be02000000 baffffffff');syscall(7);h('4883f8fc');z('poll');h('4885c0');j('0f8e','killchild')
 h('664183bc24'+imm(POLL+6)+'00');nz('killchild');h('6641f78424'+imm(POLL+14)+'0100');z('killchild')
 L('wait');edi(CHILD);rsi(STATUS);h('31d2 4531d2');syscall(61);h('4883f8fc');z('wait');h('413b8424'+imm(CHILD));bad();close(PFD);h('4183bc24'+imm(STATUS)+'00');bad();h('c3')
 L('killchild');edi(CHILD);h('be09000000');syscall(62)
 L('reap');edi(CHILD);rsi(STATUS);h('31d2 4531d2');syscall(61);h('4883f8fc');z('reap');go('bad')
 L('child');h('bf01000000 be09000000 31d2 4531d2 4531c0');syscall(157);h('4885c0');nz('child.bad');syscall(110);h('413b8424'+imm(PID));nz('child.bad')
 for o,fd in [(PARENT,3),(OUT,1),(DIAG,2)]:
  edi(o);h('be'+imm(fd));syscall(33);h('4883f8'+f'{fd:02x}');nz('child.bad')
 edi(PARENT);syscall(81);h('4885c0');nz('child.bad')
 edi(EXE);j('488d35','empty');h('498d9424'+imm(ARGS)+' 4d8d9424'+imm(ENV)+' 41b800100000');syscall(322)
 L('child.bad');h('bf01000000');syscall(60);h('0f0b')
 L('parser');a.b.extend(parser)
 for label,b in [('kv',kv),('kw',kw),('magic',b'PZKJ001\0'),('dot',b'.'),('work',b'.pz-kj-install'),('marker',b'.pz-kj-intent'),('receipt',b'.pz-kj-staged'),('stageprefix',b'.pz-stage-'),('doneprefix',b'.pz-kj-done-'),('recoveredprefix',b'.pz-kj-recovered-'),('hex',b'0123456789abcdef'),('exename',b'pz-kx-native'),('outname',b'pz-kx-out'),('diagname',b'pz-kx-diag'),('argname',b'install-native'),('cleantext',b'CLEAN\n'),('empty',b''),('op.status',b'status'),('op.activate',b'activate'),('op.recover',b'recover'),('op.create',b'create'),('staged.text',b'STAGED '),('active.text',b'ACTIVE '),('recovered.active',b'RECOVERED ACTIVE '),('recovered.not',b'RECOVERED NOT_CURRENT '),('recovered.unknown',b'RECOVERED UNIDENTIFIED '),('empty.state',b'{"current":null,"generation":0,"previous":null}\n')]:
  L(label);a.b.extend(b+b'\0')
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'install-native';b=layout(sys.argv[2] if len(sys.argv)>2 else None);p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
