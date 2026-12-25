"""KU: literal KH coordinator variant; separate pinned KT FD verifier, signed tools unchanged."""
import hashlib,json,pathlib,struct,sys,tarfile
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
def imm(n):return struct.pack('<I',n&0xffffffff).hex()
class Image:
 def __init__(self):self.b=bytearray();self.labels={};self.fixes=[]
 def h(self,s):self.b.extend(bytes.fromhex(s))
 def label(self,s):assert s not in self.labels;self.labels[s]=len(self.b)
 def rel(self,op,s):self.h(op);self.fixes.append((len(self.b),s));self.h('00000000')
 def finish(self):
  for p,s in self.fixes:struct.pack_into('<i',self.b,p,self.labels[s]-p-4)
  return bytes(self.b)
def pinned(path,n,d):
 b=(ROOT/path).read_bytes();assert (len(b),hashlib.sha256(b).hexdigest())==(n,d);return b
def constants():
 kg=pinned('r23kg/admit-index-native',28982,'9250a843e00192c8b65c33cac5bb5d4d5b7befabe3ac43fa48c5f93db43b5938')
 v=pinned('r23b/verify-profile',4877,'467aa8a2784e2f769ce98f0af1f31524740b2cd83e75a44240a1d18fe923535d')
 l=pinned('r23c/launch-static',3065,'a64cd8b59d5227157433d0abc47a5c5fe5a9a8237779fbc1183f409acb2c719a')
 ix=pinned('r23kf/run/index.tsv',1040,'7c8764e7e81a32db5b50f307e78013e2b853a702e40d58dbb3d1d8d0c67bb06f')
 cat=pinned('r23a/profile.json',10116,'313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f')
 with tarfile.open(ROOT/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz') as t:sha=t.extractfile('lib/sha256.bin').read()
 assert len(sha)==965 and hashlib.sha256(sha).hexdigest()=='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000'
 dirs=['','profile','tools','profile/bin','profile/data','profile/lib','profile/licenses','profile/reference','profile/tools']
 dt=bytearray()
 for p in dirs[1:]:
  parent,_,name=p.rpartition('/');dt+=struct.pack('<I24s',dirs.index(parent),name.encode())
 entries={e['path']:e for e in json.loads(cat)['entries']};entries['profile.json']=dict(size=len(cat),mode=0o644)
 ft=bytearray()
 for row in ix.decode().splitlines()[1:]:
  name,off,n,m=row.split('\t');off=int(off);n=int(n);m=int(m,8)
  assert (n,m)==(entries[name]['size'],entries[name]['mode']) and 0<=off<off+n<=194560
  parent,_,base=('profile/'+name).rpartition('/');assert len(base.encode())<64
  ft+=struct.pack('<IIIII64s',dirs.index(parent),0,off,n,m,base.encode())
 for kind,name,data in ((1,'verify-profile',v),(2,'launch-static',l)):ft+=struct.pack('<IIIII64s',2,kind,0,len(data),0o755,name.encode())
 assert len(dt)==8*28 and len(ft)==33*84
 return kg,v,l,ix,sha,dt,ft
def layout(probe=None):
 # Fault probes are separate test-only builds; production has no checkpoints.
 allowed={None,'after-root','after-dirs','before-verifier','cleanup-residue','verifier-fail','stop-before-verifier','stop-verifier-sealed','stop-verifier-child'}|{f'file-{i}' for i in range(1,34)}|{f'partial-{i}' for i in range(1,34)}|{f'dir-{i}' for i in range(1,9)}
 assert probe in allowed
 kg,v,l,ix,sha,dt,ft=constants();fdv=pinned('r23kt/verify-profile-fd',6605,'d806e1fce8fc4ba5010dab2eeea5fed971a9ab61ce1ab002199971653d6a5d83');a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);bad=lambda op='0f85':j(op,'bad');go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 PID,TIMER,EXE,IN,OUT,CHILD,PFD,SA,SB,TAR,DIAG,UID,ROOTFD,CREATED,DC,FC,FILEFD,ERR,COLL=range(0,76,4)
 ST,ST2,MSG,IOV,CMSG,RECEIPT,ARGV,ENV,POLL,STATUS,ITS,SIGMASK,NAME,RANDOM,DIGEST,DIRFDS,SRC,MAP,EXPECT,MOD=80,224,368,424,440,504,1544,1576,1584,1600,1608,1640,1648,1700,1720,1760,1800,1808,1816,1820
 BUF=4096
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
 def ctxptr(o,t):h('498d8424'+imm(t));saveq(o)
 def close(o):edi(o);syscall(3);zero()
 def fc(o,op,arg):edi(o);h('be'+imm(op)+' ba'+imm(arg));syscall(72)
 def stat(o,d=ST):edi(o);rsi(d);syscall(5);zero()
 def own():get(UID);h('413b8424'+imm(ST+28));bad()
 def mode(n):h('4181bc24'+imm(ST+24)+imm(n));bad()
 def dircheck(o):stat(o);own();mode(0o40700)
 def msginit(n):
  rdi(MSG);h('31c0 b907000000 f348ab');rdi(CMSG);h('31c0 b908000000 f348ab')
  ctxptr(MSG+16,IOV);set64(MSG+24,1);ctxptr(MSG+32,CMSG);set64(MSG+40,64);ctxptr(IOV,RECEIPT);set64(IOV+8,n)
 def mark(stage):
  if probe==stage:go('bad')
 # Zero stack context, retain authorized FD3, close all other inherited FDs.
 h('4881ec00800000 4989e4 fc 4c89e7 31c0 b900040000 f348ab')
 set32(ROOTFD,-1)
 for fd in range(4):h('bf'+imm(fd)+' be01000000 31d2');syscall(72);neg()
 h('bf03000000 be02000000 ba01000000');syscall(72);zero()
 h('bf04000000 beffffffff 31d2');syscall(436);zero()
 syscall(107);save(UID)
 h('bf03000000');rsi(ST);syscall(5);zero();own();mode(0o40700)
 h('bf3f000000');syscall(95)
 # Block SIGPIPE so a failed acknowledgement goes through cleanup.
 set64(SIGMASK,0x1000);h('31ff');rsi(SIGMASK);h('31d2 41ba08000000');syscall(14);zero()
 syscall(39);save(PID)
 h('bf01000000 be00080800');syscall(283);neg();save(TIMER)
 set64(ITS+16,20);edi(TIMER);h('31f6 498d9424'+imm(ITS)+' 4531d2');syscall(286);zero()
 # KG child code and separate quiet diagnostic memfd.
 j('488d3d','diagname');h('be0b000000');syscall(319);neg();save(DIAG)
 h('bf01000000 be05000800 31d2 4d8d9424'+imm(SA));syscall(53);zero()
 j('488d3d','kgname');j('488d35','kg');h('ba'+imm(len(kg)));call('execmem');save(EXE)
 set32(IN,0);get(SB);save(OUT);ptr(ARGV,'argkg');set64(ARGV+8,0);call('run');close(EXE);close(SB)
 stat(DIAG);h('4983bc24'+imm(ST+48)+'00');bad()
 msginit(1041)
 L('recv');edi(SA);rsi(MSG);h('ba40000040');syscall(47);h('4883f8fc');z('recv')
 h('483d10040000');bad();h('4983bc24'+imm(MSG+40)+'18');bad();h('418bbc24'+imm(MSG+48)+' 81e7ffffffbf');bad()
 h('4983bc24'+imm(CMSG)+'14');bad();h('4183bc24'+imm(CMSG+8)+'01');bad();h('4183bc24'+imm(CMSG+12)+'01');bad()
 get(CMSG+16);h('85c0');bad('0f88');save(TAR)
 rdi(RECEIPT);j('488d35','index');h('b910040000 f3a6');bad()
 fc(TAR,1,0);h('83f801');bad()
 msginit(2)
 L('recv.eof');edi(SA);rsi(MSG);h('ba40000040');syscall(47);h('4883f8fc');z('recv.eof');zero()
 h('4983bc24'+imm(MSG+40)+'00');bad();h('418bbc24'+imm(MSG+48)+' 81e7ffffffbf');bad();close(SA)
 stat(TAR);mode(0o100400);own();h('4983bc24'+imm(ST+16)+'00');bad()
 h('4981bc24'+imm(ST+48)+imm(194560));bad();fc(TAR,1034,0);h('83f83f');bad()
 # Immutable read-only mapping, independently hash exact entire TAR.
 h('31ff be00f80200 ba01000000 41ba02000000 458b8424'+imm(TAR)+' 4531c9');syscall(9);neg();saveq(MAP)
 h('4889c7 be00f80200 498d9424'+imm(DIGEST));call('sha');h('85c0');bad()
 rdi(DIGEST);j('488d35','tardigest');h('b920000000 f3a6');bad()
 # Exclusive random stage name, 16 collision attempts.
 set32(COLL,16)
 L('random');rdi(RANDOM);h('be10000000 31d2');syscall(318);h('4883f8fc');z('random');h('4883f810');bad()
 rdi(NAME);j('488d35','prefix');h('b90a000000 f3a4 4531c0');j('4c8d0d','hex')
 L('hex.loop');h('430fb68404'+imm(RANDOM)+' 89c2 c1e804 83e20f 418a0401 aa 418a0411 aa 41ffc0 4183f810');nz('hex.loop')
 h('31c0 aa')
 h('bf03000000');rsi(NAME);h('ba c0010000');syscall(258);h('4883f8ef');z('collision');zero()
 set32(CREATED,1)
 h('bf03000000');rsi(NAME);h('ba00000b00 4531d2');syscall(257);neg();save(ROOTFD);save(DIRFDS);dircheck(ROOTFD);mark('after-root');go('dirs')
 L('collision');h('41ff8c24'+imm(COLL));nz('random');go('bad')
 # Create eight exact child directories, parent dir index resolved from trusted table.
 L('dirs');j('4c8d2d','dir.table')
 L('dir.loop');get(DC);h('83f808');z('dir.done')
 h('418b4500 418bbc84'+imm(DIRFDS)+' 498d7504 bac0010000');syscall(258);zero()
 h('41ff8424'+imm(DC))
 h('418b4500 418bbc84'+imm(DIRFDS)+' 498d7504 ba00000b00 4531d2');syscall(257);neg()
 h('418b8c24'+imm(DC)+' 4189848c'+imm(DIRFDS));save(FILEFD);dircheck(FILEFD)
 if probe and probe.startswith('dir-'):
  get(DC);h('83f8'+f'{int(probe.split("-")[1]):02x}');z('bad')
 h('4983c51c');go('dir.loop')
 L('dir.done');mark('after-dirs');j('4c8d2d','file.table')
 # Each table record: directory id, source kind, offset, size, mode, name[64].
 L('file.loop');get(FC);h('83f821');z('file.done')
 h('418b4500 418bbc84'+imm(DIRFDS)+' 498d7514 bac2000a00 41ba80010000');syscall(257);neg();save(FILEFD)
 h('41ff8424'+imm(FC))
 h('418b4504 85c0');z('source.tar');h('83f801');z('source.ver');j('4c8d35','launcher');go('source.done')
 L('source.ver');j('4c8d35','verifier');go('source.done')
 L('source.tar');getq(MAP);h('418b5508 4c8d3410')
 L('source.done');h('4d89b424'+imm(SRC)+' 458b7d0c 4589bc24'+imm(EXPECT))
 L('write.file');h('4585ff');z('file.chmod')
 if probe and probe.startswith('partial-'):
  get(FC);h('83f8'+f'{int(probe.split("-")[1]):02x}');nz('write.normal')
  edi(FILEFD);h('4c89f6 ba01000000');syscall(1);go('bad')
  L('write.normal')
 edi(FILEFD);h('4c89f6 4489fa');syscall(1);h('4883f8fc');z('write.file');h('4885c0');bad('0f8e');h('4901c6 4129c7');go('write.file')
 L('file.chmod');edi(FILEFD);h('418b7510');syscall(91);zero()
 stat(FILEFD);own();h('418b4510 0d00800000 413b8424'+imm(ST+24));bad()
 h('4983bc24'+imm(ST+16)+'01');bad();get(EXPECT);h('493b8424'+imm(ST+48));bad()
 edi(FILEFD);h('31f6 31d2');syscall(8);zero()
 rsi(BUF);h('4989f6');get(EXPECT);h('4189c7')
 L('read.file');h('4585ff');z('file.compare');edi(FILEFD);h('4c89f6 4489fa');syscall(0);h('4883f8fc');z('read.file');h('4885c0');bad('0f8e');h('4901c6 4129c7');go('read.file')
 L('file.compare');rdi(BUF);h('498bb424'+imm(SRC)+' 418b8c24'+imm(EXPECT)+' f3a6');bad();close(FILEFD)
 if probe and probe.startswith('file-'):
  get(FC);h('83f8'+f'{int(probe.split("-")[1]):02x}');z('bad')
 h('4983c554');go('file.loop')
 L('file.done');mark('before-verifier')
 if probe=='stop-before-verifier':
  syscall(39);h('89c7 be13000000');syscall(62);zero()
 if probe=='cleanup-residue':
  # Controlled test-only residue: remove permission? create unknown file deliberately;
  # regular cleanup never removes untracked name, root removal must fail.
  edi(ROOTFD);j('488d35','residue');h('bac1000a00 41ba80010000');syscall(257);neg();h('89c7');syscall(3);go('bad')
 # Execute independent embedded KT verifier from sealed code. Original signed B tool remains installed.
 j('488d3d','vername');j('488d35','fdverifier');h('ba'+imm(len(fdv)));call('execmem');save(EXE)
 if probe=='stop-verifier-sealed':
  syscall(39);h('89c7 be13000000');syscall(62);zero()
 set32(IN,0);get(DIAG);save(OUT);ptr(ARGV,'argverify');set64(ARGV+8,0);set64(ARGV+16,0)
 if probe=='verifier-fail':ptr(ARGV+8,'empty')
 call('run');close(EXE);stat(DIAG);h('4983bc24'+imm(ST+48)+'00');bad()
 call('identity');h('85c0');bad()
 # Final sticky deadline check; result is basename followed by LF only.
 get(TIMER);save(POLL);set32(POLL+4,1)
 L('final.poll');rdi(POLL);h('be01000000 31d2');syscall(7);h('4883f8fc');z('final.poll');zero()
 h('41c68424'+imm(NAME+42)+'0a')
 L('ack');h('bf01000000');rsi(NAME);h('ba2b000000');syscall(1);h('4883f8fc');z('ack');h('4883f82b');bad();h('31ff');go('exit')
 # Cleanup: file/dir counters set immediately after exclusive creation, reverse order.
 L('bad');h('4183bc24'+imm(CREATED)+'00');z('refuse')
 h('41c68424'+imm(NAME+42)+'00');set32(ERR,0)
 L('clean.files');get(FC);h('85c0');z('clean.dirs');h('ffc8');save(FC);h('6bc054');j('4c8d2d','file.table');h('4901c5 418b4500 418bbc84'+imm(DIRFDS)+' 498d7514 31d2');syscall(263);h('4885c0');z('clean.files');set32(ERR,1);go('clean.files')
 L('clean.dirs');get(DC);h('85c0');z('clean.root');h('ffc8');save(DC);h('6bc01c');j('4c8d2d','dir.table');h('4901c5 418b4500 418bbc84'+imm(DIRFDS)+' 498d7504 ba00020000');syscall(263);h('4885c0');z('clean.dirs');set32(ERR,1);go('clean.dirs')
 L('clean.root');get(ROOTFD);h('85c0');j('0f88','clean.unlinkroot');call('identity');h('85c0');nz('residue.report')
 L('clean.unlinkroot');h('bf03000000');rsi(NAME);h('ba00020000');syscall(263);h('4885c0');nz('residue.report')
 h('4183bc24'+imm(ERR)+'00');nz('residue.report')
 L('refuse');h('bf01000000');go('exit')
 L('residue.report');h('41c68424'+imm(NAME+42)+'0a bf02000000');rsi(NAME);h('ba2b000000');syscall(1);h('bf02000000');go('exit')
 L('exit');syscall(60);h('0f0b')
 # Compare root fd identity against name; return 0 if dev/ino/mode/owner match.
 L('identity');edi(ROOTFD);rsi(ST);syscall(5);h('4885c0');nz('identity.bad')
 h('bf03000000');rsi(NAME);h('498d9424'+imm(ST2)+' 41ba00010000');syscall(262);h('4885c0');nz('identity.bad')
 for off in (0,8):getq(ST+off);h('493b8424'+imm(ST2+off));nz('identity.bad')
 for base in (ST,ST2):
  h('4181bc24'+imm(base+24)+imm(0o40700));nz('identity.bad');get(UID);h('413b8424'+imm(base+28));nz('identity.bad')
 h('31c0 c3');L('identity.bad');h('b801000000 c3')
 # Executable seed copying and full seals.
 L('execmem');h('4989f5 4189d6 be13000000');syscall(319);neg();h('4189c7')
 L('execwrite');h('4585f6');z('execseal');h('4489ff 4c89ee 4489f2');syscall(1);h('4883f8fc');z('execwrite');h('4885c0');bad('0f8e');h('4901c5 4129c6');go('execwrite')
 L('execseal');h('4489ff be40010000');syscall(91);zero()
 h('4489ff be09040000 ba3f000000');syscall(72);zero();h('4489ff be0a040000 31d2');syscall(72);h('83f83f');bad();h('4489f8 c3')
 # Child run, shared timerfd and pidfd, death signal and distinct child exit path.
 L('run');syscall(57);neg();z('child');save(CHILD);edi(CHILD);h('31f6');syscall(434);h('4885c0');j('0f88','killchild');save(PFD)
 get(TIMER);save(POLL);set32(POLL+4,1);get(PFD);save(POLL+8);set32(POLL+12,1)
 L('poll');rdi(POLL);h('be02000000 baffffffff');syscall(7);h('4883f8fc');z('poll');h('4885c0');j('0f8e','killchild')
 h('664183bc24'+imm(POLL+6)+'00');nz('killchild');h('6641f78424'+imm(POLL+14)+'0100');z('killchild')
 L('wait');edi(CHILD);rsi(STATUS);h('31d2 4531d2');syscall(61);h('4883f8fc');z('wait');h('413b8424'+imm(CHILD));bad();close(PFD);h('4183bc24'+imm(STATUS)+'00');bad();h('c3')
 L('killchild');edi(CHILD);h('be09000000');syscall(62)
 L('reap');edi(CHILD);rsi(STATUS);h('31d2 4531d2');syscall(61);h('4883f8fc');z('reap');go('bad')
 L('child');h('bf01000000 be09000000 31d2 4531d2 4531c0');syscall(157);h('4885c0');nz('child.bad');syscall(110);h('413b8424'+imm(PID));nz('child.bad')
 # KG before root; KT after root receives held profile directory as FD3 (dup2 clears CLOEXEC).
 get(ROOTFD);h('85c0');j('0f88','child.fd.done');edi(DIRFDS+4);h('be03000000');syscall(33);h('4883f803');nz('child.bad')
 if probe=='stop-verifier-child':
  syscall(39);h('89c7 be13000000');syscall(62);h('4885c0');nz('child.bad')
 L('child.fd.done');edi(IN);h('31f6');syscall(33);h('4885c0');nz('child.bad')
 edi(OUT);h('be01000000');syscall(33);h('4883f801');nz('child.bad')
 edi(DIAG);h('be02000000');syscall(33);h('4883f802');nz('child.bad')
 edi(EXE);j('488d35','empty');h('498d9424'+imm(ARGV)+' 4d8d9424'+imm(ENV)+' 41b800100000');syscall(322)
 L('child.bad');h('bf01000000');syscall(60);h('0f0b')
 for label,b in [('kg',kg),('verifier',v),('fdverifier',fdv),('launcher',l),('sha',sha),('index',ix),('dir.table',dt),('file.table',ft),('tardigest',bytes.fromhex('d2d2464c74fe93416ba65ff91fc8aa4332262a61b63e96d27a633dab928c866b'))]:
  L(label);a.b.extend(b)
 for label,b in [('kgname',b'pz-ku-kg'),('vername',b'pz-ku-fd-verifier'),('diagname',b'pz-ku-diag'),('argkg',b'admit-index-native'),('argverify',b'verify-profile-fd'),('profile',b'profile'),('prefix',b'.pz-stage-'),('hex',b'0123456789abcdef'),('residue',b'unknown-residue'),('empty',b'')]:
  L(label);a.b.extend(b+b'\0')
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'stage-native';b=layout(sys.argv[2] if len(sys.argv)>2 else None);p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
