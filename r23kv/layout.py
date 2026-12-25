"""Literal x86-64 transaction/sync coordinator; layout and pinned reuse only."""
import hashlib,importlib.util,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('_ku_layout',ROOT/'r23ku/layout.py');KU=importlib.util.module_from_spec(spec);spec.loader.exec_module(KU)
Image=KU.Image;imm=KU.imm
def layout(probe=None):
 allowed={None,'work-created','marker-written','marker-durable','child-complete','stage-synced','work-synced','stage-renamed','source-synced','destination-synced','retired','retired-synced','marker-removed','retired-removed','recovery-renamed','recovery-synced','fail-marker-sync','fail-file-sync','fail-stage-sync','fail-source-sync','fail-destination-sync','fail-recovery-sync','fail-retired-sync','child-partial','seed-sealed'}|{f'file-{i}' for i in range(1,34)}|{f'dir-{i}' for i in range(1,9)}
 assert probe in allowed
 ku=KU.pinned('r23ku/stage-native',53123,'205af3a7d7bf6c76e1bf2228352b95ea89232871af4f8ba3c270b94436c2725f')
 if probe=='child-partial':
  # External test-only instrumentation of KU's existing partial-1 probe:
  # redirect its one-byte-write refusal branch to a SIGSTOP checkpoint then back.
  x=bytearray(KU.layout('partial-1'))
  needle=bytes.fromhex('4c89f6 ba01000000 b801000000 0f05 e9')
  assert x.count(needle)==1
  at=x.index(needle)+len(needle);target=at+4+struct.unpack_from('<i',x,at)[0]
  end=len(x);struct.pack_into('<i',x,at,end-at-4)
  x.extend(bytes.fromhex('b827000000 0f05 89c7 be13000000 b83e000000 0f05 e9'))
  x.extend(struct.pack('<i',target-len(x)-4))
  struct.pack_into('<QQ',x,96,len(x),len(x));ku=bytes(x)
 *_,dt,ft=KU.constants()
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);bad=lambda op='0f85':j(op,'bad');go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 PID,TIMER,EXE,PARENT,WORK,STAGE,DIAG,OUT,CHILD,PFD,UID,MODE,DC,FC,CUR,MARKFD,NAME_LEN=range(0,68,4)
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
 # argc=2 and exact create/recover argument, checked before modifying stack.
 h('48833c2402');bad();h('488b442410 813863726561');nz('arg.recover')
 h('81780361746500');bad();h('b801000000');go('arg.ok')
 L('arg.recover');h('81387265636f');bad();h('81780476657200');bad();h('b802000000')
 L('arg.ok');h('4189c6 4881ec00100000 4989e4 fc 4c89e7 31c0 b900020000 f348ab 4589b424'+imm(MODE))
 for fd in range(4):h('bf'+imm(fd)+' be01000000 31d2');syscall(72);neg()
 h('bf03000000 be02000000 ba01000000');syscall(72);zero()
 h('bf04000000 beffffffff 31d2');syscall(436);zero()
 syscall(107);save(UID)
 # Reopen authorized fd3 as actual directory for fsync/flock; no ancestor path lookup.
 h('bf03000000');j('488d35','dot');h('ba00000b00 4531d2');syscall(257);neg();save(PARENT);dircheck(PARENT)
 edi(PARENT);h('be06000000');syscall(73);zero() # LOCK_EX|LOCK_NB
 h('bf3f000000');syscall(95)
 set64(MASK,0x1000);h('31ff');rsi(MASK);h('31d2 41ba08000000');syscall(14);zero()
 get(MODE);h('83f802');z('recover')
 # Exclusive transaction directory. Marker is synchronized before child stage work.
 edi(PARENT);j('488d35','work');h('bac0010000');syscall(258);zero();mark('work-created')
 opendir(PARENT,'work',WORK);recids()
 rdi(MARK+40);h('be10000000 31d2');syscall(318);h('4883f810');bad()
 edi(WORK);j('488d35','marker');h('bac2000a00 41ba80010000');syscall(257);neg();save(MARKFD)
 edi(MARKFD);rsi(MARK);h('ba40000000');syscall(1);h('4883f840');bad();mark('marker-written')
 fail_sync('fail-marker-sync');sync(MARKFD);sync(WORK);sync(PARENT);mark('marker-durable')
 # Native KU child into transaction directory, stdout/stderr captured.
 syscall(39);save(PID)
 h('bf01000000 be00080800');syscall(283);neg();save(TIMER)
 set64(ITS+16,30);edi(TIMER);h('31f6 498d9424'+imm(ITS)+' 4531d2');syscall(286);zero()
 for label,o in [('outname',OUT),('diagname',DIAG)]:
  j('488d3d',label);h('be0b000000');syscall(319);neg();save(o)
 j('488d3d','kuname');h('be13000000');syscall(319);neg();save(EXE)
 j('4c8d2d','ku');h('41be'+imm(len(ku)))
 L('execwrite');h('4585f6');z('execseal');edi(EXE);h('4c89ee 4489f2');syscall(1);h('4883f8fc');z('execwrite');h('4885c0');bad('0f8e');h('4901c5 4129c6');go('execwrite')
 L('execseal');edi(EXE);h('be40010000');syscall(91);zero()
 edi(EXE);h('be09040000 ba3f000000');syscall(72);zero();edi(EXE);h('be0a040000 31d2');syscall(72);h('83f83f');bad()
 mark('seed-sealed');ptr(ARGV,'argku');call('run');close(EXE)
 stat(DIAG);h('4983bc24'+imm(ST+48)+'00');bad()
 stat(OUT);h('4983bc24'+imm(ST+48)+'2b');bad()
 edi(OUT);rsi(NAME);h('ba2b000000 4531d2');syscall(17);h('4883f82b');bad()
 rdi(NAME);j('488d35','stageprefix');h('b90a000000 f3a6');bad()
 h('41b80a000000')
 L('name.loop');h('430fb68404'+imm(NAME)+' 3c30');bad('0f82');h('3c39');j('0f86','name.next');h('3c61');bad('0f82');h('3c66');bad('0f87')
 L('name.next');h('41ffc0 4183f82a');nz('name.loop')
 h('4180bc24'+imm(NAME+42)+'0a');bad();h('41c68424'+imm(NAME+42)+'00');mark('child-complete')
 # Open verified stage root and fixed eight directory FDs.
 edi(WORK);rsi(NAME);h('ba00000b00 4531d2');syscall(257);neg();save(STAGE);save(DIRFDS);dircheck(STAGE)
 j('4c8d2d','dir.table')
 L('dir.open');get(DC);h('83f808');z('file.start')
 h('418b4500 418bbc84'+imm(DIRFDS)+' 498d7504 ba00000b00 4531d2');syscall(257);neg()
 h('41ff8424'+imm(DC)+' 418b8c24'+imm(DC)+' 4189848c'+imm(DIRFDS));save(CUR);dircheck(CUR);h('4983c51c');go('dir.open')
 L('file.start');j('4c8d2d','file.table')
 L('file.sync');get(FC);h('83f821');z('dir.sync')
 # exact metadata before fsync (KU independently verified bytes).
 h('418b4500 418bbc84'+imm(DIRFDS)+' 498d7514 ba00080a00 4531d2');syscall(257);neg();save(CUR)
 stat(CUR);own();h('418b4510 0d00800000 413b8424'+imm(ST+24));bad()
 h('4983bc24'+imm(ST+16)+'01');bad();h('418b450c 493b8424'+imm(ST+48));bad();fail_sync('fail-file-sync');sync(CUR);close(CUR);h('41ff8424'+imm(FC))
 if probe and probe.startswith('file-'):
  get(FC);h('83f8'+f'{int(probe.split("-")[1]):02x}');nz('probe.file.next');mark(probe);L('probe.file.next')
 h('4983c554');go('file.sync')
 # Sync deepest children first, then stage root and source workspace.
 L('dir.sync');get(DC);h('85c0');z('stage.sync')
 h('418bbc84'+imm(DIRFDS));syscall(74);zero()
 if probe and probe.startswith('dir-'):
  get(DC);h('83f8'+f'{int(probe.split("-")[1]):02x}');nz('probe.dir.next');mark(probe);L('probe.dir.next')
 h('41ff8c24'+imm(DC));go('dir.sync')
 L('stage.sync');fail_sync('fail-stage-sync');sync(STAGE);mark('stage-synced');sync(WORK);mark('work-synced')
 # Timer still live before private-stage transfer. No active publication.
 get(TIMER);save(POLL);set32(POLL+4,1);rdi(POLL);h('be01000000 31d2');syscall(7);zero()
 same_identity(STAGE,WORK,'ctx',NAME)
 rename(WORK,'ctx',NAME,PARENT,'ctx',NAME);mark('stage-renamed')
 same_identity(STAGE,PARENT,'ctx',NAME);fail_sync('fail-source-sync');sync(WORK);mark('source-synced');fail_sync('fail-destination-sync');sync(PARENT);mark('destination-synced')
 # Retire workspace name before marker removal, so crash during cleanup cannot block fresh work.
 same_identity(WORK,PARENT,'label','work');alt('retiredprefix',15)
 rename(PARENT,'label','work',PARENT,'ctx',ALT);mark('retired');fail_sync('fail-retired-sync');sync(PARENT);mark('retired-synced')
 same_identity(WORK,PARENT,'ctx',ALT);same_identity(MARKFD,WORK,'label','marker')
 edi(WORK);j('488d35','marker');h('31d2');syscall(263);zero();mark('marker-removed');sync(WORK)
 edi(PARENT);rsi(ALT);h('ba00020000');syscall(263);zero();mark('retired-removed');sync(PARENT)
 h('41c68424'+imm(NAME+42)+'0a');ack(NAME,43)
 # Explicit recover: no workspace -> clean. Valid identity marker -> quarantine entire tree; never delete.
 L('recover');edi(PARENT);j('488d35','work');h('ba00000b00 4531d2');syscall(257);h('4883f8fe');z('clean');neg();save(WORK);dircheck(WORK);recids()
 edi(WORK);j('488d35','marker');h('ba00080a00 4531d2');syscall(257);neg();save(MARKFD)
 stat(MARKFD);own();mode(0o100600);h('4983bc24'+imm(ST+16)+'01');bad();h('4983bc24'+imm(ST+48)+'40');bad()
 edi(MARKFD);rsi(READMARK);h('ba40000000 4531d2');syscall(17);h('4883f840');bad()
 rdi(MARK);rsi(READMARK);h('b928000000 f3a6');bad();h('4983bc24'+imm(READMARK+56)+'00');bad()
 # Copy nonce only after identity matches.
 rsi(READMARK+40);rdi(MARK+40);h('b910000000 f3a4')
 same_identity(WORK,PARENT,'label','work');same_identity(MARKFD,WORK,'label','marker');alt('quarantineprefix',18)
 rename(PARENT,'label','work',PARENT,'ctx',ALT);mark('recovery-renamed');fail_sync('fail-recovery-sync');sync(PARENT);mark('recovery-synced')
 get(NAME_LEN);h('41c68404'+imm(ALT)+'0a 41ff8424'+imm(NAME_LEN));ack(ALT)
 L('clean');h('bf01000000');j('488d35','cleantext');h('ba06000000');syscall(1);h('4883f806');bad();h('31ff');go('exit')
 L('bad');h('bf01000000');L('exit');syscall(60);h('0f0b')
 # KU child: parent death protection, standard FD3 is workspace, stdout/stderr captured.
 L('run');syscall(57);neg();z('child');save(CHILD);edi(CHILD);h('31f6');syscall(434);h('4885c0');j('0f88','killchild');save(PFD)
 get(TIMER);save(POLL);set32(POLL+4,1);get(PFD);save(POLL+8);set32(POLL+12,1)
 L('poll');rdi(POLL);h('be02000000 baffffffff');syscall(7);h('4883f8fc');z('poll');h('4885c0');j('0f8e','killchild')
 h('664183bc24'+imm(POLL+6)+'00');nz('killchild');h('6641f78424'+imm(POLL+14)+'0100');z('killchild')
 L('wait');edi(CHILD);rsi(STATUS);h('31d2 4531d2');syscall(61);h('4883f8fc');z('wait');h('413b8424'+imm(CHILD));bad();close(PFD);h('4183bc24'+imm(STATUS)+'00');bad();h('c3')
 L('killchild');edi(CHILD);h('be09000000');syscall(62)
 L('reap');edi(CHILD);rsi(STATUS);h('31d2 4531d2');syscall(61);h('4883f8fc');z('reap');go('bad')
 L('child');h('bf01000000 be09000000 31d2 4531d2 4531c0');syscall(157);h('4885c0');nz('child.bad');syscall(110);h('413b8424'+imm(PID));nz('child.bad')
 for o,fd in [(WORK,3),(OUT,1),(DIAG,2)]:
  edi(o);h('be'+imm(fd));syscall(33);h('4883f8'+f'{fd:02x}');nz('child.bad')
 edi(EXE);j('488d35','empty');h('498d9424'+imm(ARGV)+' 4d8d9424'+imm(ENV)+' 41b800100000');syscall(322)
 L('child.bad');h('bf01000000');syscall(60);h('0f0b')
 for label,b in [('ku',ku),('dir.table',dt),('file.table',ft),('magic',b'PZKI001\0'),('dot',b'.'),('work',b'.pz-ki-work'),('marker',b'.pz-ki-owner'),('stageprefix',b'.pz-stage-'),('retiredprefix',b'.pz-ki-retired-'),('quarantineprefix',b'.pz-ki-quarantine-'),('hex',b'0123456789abcdef'),('kuname',b'pz-kv-ku'),('outname',b'pz-kv-out'),('diagname',b'pz-kv-diag'),('argku',b'stage-native'),('cleantext',b'clean\n'),('empty',b'')]:
  L(label);a.b.extend(b+b'\0')
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'sync-stage-native';b=layout(sys.argv[2] if len(sys.argv)>2 else None);p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
