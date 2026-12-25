"""Literal native state manager; external layout and fixups only."""
import hashlib, importlib.util, pathlib, struct, sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
import catalog as C
A=C.A
s=importlib.util.spec_from_file_location('_kh',ROOT/'r23kh/layout.py');KH=importlib.util.module_from_spec(s);s.loader.exec_module(KH)
I,imm=KH.Image,KH.imm
MAGIC=b'PZDBAC02';STATE='.pz-dbes-active-v1';PENDING='.pz-dbes-active-pending-v1';N=176;BODY=144
def layout(probe=None):
 assert probe in (None,'created','written','file-synced','before-rename','after-rename','after-sync','fail-file-sync','fail-parent-sync')
 profiles={1:A.bundle()[2:],2:C.bundle()[2:]};a=I();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sysc(n):h('b8'+imm(n)+' 0f05')
 def zero(label='bad'):h('4885c0');nz(label)
 def neg(label='bad'):h('4885c0');j('0f88',label)
 UID,PARENT,MODE,DFD,FD,COUNT,SIZE,FMODE,READLEN,EXISTS,OUTFD,REC,OLDSIZE,TVER=range(0,56,4)
 ST,PRE,ROOTST,PARENTST,STATEST,DIRFDS,DIGEST,MASK,KEY,OLDRAW,OLD,NEW,INNER,OUTER,ARGV,ENV,DENTS,BUF=64,208,352,496,640,800,960,1000,1024,1088,1280,1472,1664,1888,2016,2048,4096,16384
 def put(o):h('41898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def edi(o):h('418bbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 def rdi(o):h('498dbc24'+imm(o))
 def set(o,n):h('41c78424'+imm(o)+imm(n))
 def cmp(o,n):h('4181bc24'+imm(o)+imm(n))
 def own(off,label='bad'):get(UID);h('413b8424'+imm(off+28));nz(label)
 def stat(fd,off=ST,label='bad'):edi(fd);rsi(off);sysc(5);zero(label)
 def dircheck(fd,off=ST,label='bad',mode=0o700):stat(fd,off,label);own(off,label);cmp(off+24,0o40000|mode);nz(label)
 def opendir(fd,label,out,err='bad',mode=0o700):
  edi(fd);j('488d35',label);h('ba00000b00 4531d2');sysc(257);neg(err);put(out);dircheck(out,label=err,mode=mode)
 def lookup(label,off):
  edi(PARENT);j('488d35',label);h('498d9424'+imm(off)+' 41ba00010000');sysc(262)
 def same(x,y,offsets=(0,8,16,24,48)):
  for o in offsets:getq(x+o);h('493b8424'+imm(y+o));nz('bad')
 def regular(off,mode,size=None):
  own(off);cmp(off+24,0o100000|mode);nz('bad');h('4983bc24'+imm(off+16)+'01');nz('bad')
  if size is not None:getq(off+48);h('483d'+imm(size));nz('bad')
 def mark(name):
  if probe==name:sysc(39);h('89c7 be13000000');sysc(62);zero()
 def close(fd):edi(fd);sysc(3);zero()
 def sync(fd):edi(fd);sysc(74);zero()
 def ack(off,n):rsi(off);h('ba'+imm(n)+' bf01000000');go('emit')
 # Exact command, private authority. FD4 is independently provisioned sealed key.
 h('4989e7 4881ec00000800 4989e4 fc 4c89e7 31c0 b900020000 f348ab');h('49833f02');nz('bad')
 cmds=['status','activate','upgrade','rollback','core-version','core-catalog','core-build','core-inspect']
 for i,cmd in enumerate(cmds):
  h('498b7710');j('488d3d','arg.'+cmd);h('b9'+imm(len(cmd)+1)+' f3a6');nz('next.'+cmd);set(MODE,i);go('authority');L('next.'+cmd)
 go('bad');L('authority')
 for fd in range(5):h('bf'+imm(fd)+' be01000000 31d2');sysc(72);neg()
 h('bf05000000 beffffffff 31d2');sysc(436);zero();sysc(107);put(UID)
 # Disable dumps and block SIGPIPE. Require 4 immutability seals and exact regular 32-byte key.
 h('bf04000000 be00000000 31d2 4531d2 4531c0');sysc(157);zero()
 h('bf04000000 be0a040000 31d2');sysc(72);neg();h('83e00f 83f80f');nz('bad')
 h('bf04000000');rsi(ST);sysc(5);zero();get(ST+24);h('2500f00000 3d00800000');nz('bad');getq(ST+48);h('4883f820');nz('bad')
 L('key.read');h('bf04000000');rsi(KEY);h('ba20000000 4531d2');sysc(17);h('4883f8fc');z('key.read');h('4883f820');nz('bad')
 h('bf04000000');sysc(3);zero()
 h('bf03000000');j('488d35','dot');h('ba00000b00 4531d2');sysc(257);h('4883f804');nz('bad');put(PARENT);dircheck(PARENT,PARENTST)
 edi(PARENT);h('be06000000');sysc(73);zero()
 h('49c78424'+imm(MASK)+imm(0x1000)+' 31ff');rsi(MASK);h('31d2 41ba08000000');sysc(14);zero()
 h('bf3f000000');sysc(95)
 # Read legacy or v2 authenticated committed record from the SAME state name.
 lookup('state',STATEST);h('4883f8fe');z('old.done');zero();set(EXISTS,1);regular(STATEST,0o600)
 getq(STATEST+48);h('4883f878');z('old.size');h('483d'+imm(N));nz('bad')
 L('old.size');put(OLDSIZE)
 edi(PARENT);j('488d35','state');h('ba00080a00 4531d2');sysc(257);neg();put(FD);stat(FD);same(STATEST,ST)
 L('old.read');edi(FD);rsi(OLDRAW);get(OLDSIZE);h('89c2 4531d2');sysc(17);h('4883f8fc');z('old.read');h('413b8424'+imm(OLDSIZE));nz('bad');close(FD)
 set(REC,OLDRAW);cmp(OLDSIZE,120);nz('old.v2');call('auth1');rsi(OLDRAW);rdi(OLD);h('b958000000 f3a4');go('old.done')
 L('old.v2');call('auth2');rsi(OLDRAW);rdi(OLD);h('b9'+imm(N)+' f3a4')
 L('old.done');cmp(MODE,4);j('0f83','launch.core');cmp(MODE,0);nz('mutation')
 cmp(EXISTS,0);z('status.empty');getq(OLD+16);h('4885c0');z('status.emit');set(REC,OLD);call('target')
 L('status.emit');rsi(OLDRAW);get(OLDSIZE);h('89c2 bf01000000');go('emit')
 L('status.empty');j('488d35','empty');h('ba06000000 bf01000000');go('emit')
 L('mutation')
 L('token.read');get(READLEN);h('498db404'+imm(NEW)+' ba'+imm(N+1)+' 29c2 31ff 31c0 0f05 4883f8fc');z('token.read');h('4885c0');neg();z('token.end');h('41018424'+imm(READLEN));cmp(READLEN,N);j('0f87','bad');go('token.read')
 L('token.end');cmp(READLEN,N);nz('bad');set(REC,NEW);call('auth2')
 getq(OLD+8);h('4883c001');j('0f80','bad');h('493b8424'+imm(NEW+8));nz('bad')
 cmp(MODE,1);nz('not.activate');getq(OLD+16);h('4885c0');nz('bad');getq(NEW+16);h('4885c0');z('bad');getq(NEW+88);h('4885c0');nz('bad');call('target');go('pending.check')
 L('not.activate');cmp(MODE,2);nz('rollback')
 getq(OLD+16);h('4883f801');nz('bad');getq(NEW+16);h('4883f802');nz('bad');getq(NEW+88);h('4883f801');nz('bad');same(OLD+40,NEW+96,(0,8))
 # On upgrade validate intact current and successor. Release temporary FDs before second tree.
 set(REC,OLD);call('target');h('bf05000000 beffffffff 31d2');sysc(436);zero();set(REC,NEW);call('target');go('pending.check')
 L('rollback');getq(OLD+16);h('4885c0');z('bad');getq(NEW+88);h('4885c0');nz('bad')
 getq(OLD+88);h('4885c0');z('rollback.inactive')
 getq(NEW+16);h('4883f801');nz('bad');same(OLD+96,NEW+40,(0,8));call('target');go('pending.check')
 L('rollback.inactive');getq(NEW+16);h('4885c0');nz('bad')
 # Safe scratch cleanup only after authenticated transition. Never remove release.
 L('pending.check');lookup('pending',PRE);h('4883f8fe');z('create');zero();regular(PRE,0o600);getq(PRE+48);h('483d'+imm(N));j('0f87','bad')
 edi(PARENT);j('488d35','pending');h('31d2');sysc(263);zero();sync(PARENT)
 L('create');edi(PARENT);j('488d35','pending');h('bac1000a00 41ba80010000');sysc(257);neg();put(OUTFD);mark('created')
 rsi(NEW);h('ba'+imm(N));edi(OUTFD);call('write');mark('written')
 if probe=='fail-file-sync':h('bfffffffff');sysc(74);zero()
 else:sync(OUTFD)
 mark('file-synced');stat(OUTFD,PRE);regular(PRE,0o600,N);close(OUTFD)
 lookup('pending',ST);zero();same(PRE,ST)
 # Old name remains absent or same inode. Under cooperative private parent.
 lookup('state',ST);cmp(EXISTS,0);nz('state.present');h('4883f8fe');nz('bad');go('rename')
 L('state.present');zero();same(STATEST,ST)
 L('rename');mark('before-rename');edi(PARENT);j('488d35','pending');get(PARENT);h('89c2');j('4c8d15','state');h('4531c0');cmp(EXISTS,0);nz('rename.commit');h('41b801000000');L('rename.commit');sysc(316);zero()
 mark('after-rename');lookup('state',ST);zero();same(PRE,ST)
 if probe=='fail-parent-sync':h('bfffffffff');sysc(74);zero()
 else:sync(PARENT)
 mark('after-sync');ack(NEW,N)
 # Admit only authenticated active state and exact published tree, then execute
 # a sealed copy of the exact Core ELF with fixed command and empty environment.
 L('launch.core');cmp(EXISTS,1);nz('bad');getq(OLD+16);h('4885c0');z('bad');set(REC,OLD);call('target')
 for version,(dirs,files) in profiles.items():
  cmp(TVER,version);nz('core.read.next.'+str(version));core='r25g/pz-core';idx=list(files).index(core);_,n,m,d=files[core]
  get(DIRFDS+4*dirs.index(core.rpartition('/')[0]));put(DFD);set(FMODE,0o100000|m);set(SIZE,n);j('4c8d2d','file.'+str(version)+'.'+str(idx));call('read')
  rdi(BUF);h('be'+imm(n)+' 498d9424'+imm(DIGEST));call('sha');zero();rsi(DIGEST);j('488d3d','hash.'+str(version)+'.'+str(idx));h('b920000000 f3a6');nz('bad');close(FD);go('core.seal')
  L('core.read.next.'+str(version))
 go('bad')
 L('core.seal')
 j('488d3d','memcore');h('be13000000');sysc(319);neg();put(OUTFD)
 edi(OUTFD);rsi(BUF);get(SIZE);h('89c2');call('write')
 edi(OUTFD);h('be40010000');sysc(91);zero()
 edi(OUTFD);h('be09040000 ba3f000000');sysc(72);zero();edi(OUTFD);h('be0a040000 31d2');sysc(72);h('83f83f');nz('bad')
 # Construct fixed argv on zeroed stack; descriptor 3 becomes CLOEXEC memfd.
 j('488d05','core.name');h('49898424'+imm(ARGV))
 for i,cmd in enumerate(cmds[4:],4):
  cmp(MODE,i);nz('core.next.'+cmd);j('488d05','core.'+cmd);h('49898424'+imm(ARGV+8));go('core.exec');L('core.next.'+cmd)
 go('bad');L('core.exec');edi(OUTFD);h('be03000000 ba00000800');sysc(292);h('4883f803');nz('bad')
 h('bf04000000 beffffffff 31d2');sysc(436);zero()
 # execveat: FD3 (CLOEXEC), empty path, argv, empty env, AT_EMPTY_PATH.
 h('bf03000000');j('488d35','null');h('498d9424'+imm(ARGV)+' 4d8d9424'+imm(ENV)+' 41b800100000');sysc(322);go('bad')
 # HMAC oracle-compatible fixed 32-byte key; body length differs by version.
 def hmaccheck(body):
  for off in range(0,64,8):
   for dst,pad in ((INNER,0x36),(OUTER,0x5c)):
    h('48b8'+bytes([pad]*8).hex())
    if off<32:h('49338424'+imm(KEY+off))
    h('49898424'+imm(dst+off))
  get(REC);h('498d3404');rdi(INNER+64);h('b9'+imm(body)+' f3a4')
  rdi(INNER);h('be'+imm(64+body)+' 498d9424'+imm(OUTER+64));call('sha');zero()
  rdi(OUTER);h('be60000000 498d9424'+imm(DIGEST));call('sha');zero()
  get(REC);h('498d1c04 31d2')
  for off in range(0,32,8):getq(DIGEST+off);h('483383'+imm(body+off)+' 4809c2')
  h('4885d2');nz('bad');h('c3')
 def prefix(magic):
  get(REC);h('498d3404');j('488d3d',magic);h('b908000000 f3a6');nz('bad')
  get(REC);h('498d1c04 488b4308 4885c0');j('0f8e','bad')
  for o,po in ((24,0),(32,8)):getq(PARENTST+po);h('483b43'+f'{o:02x}');nz('bad')
 L('auth1');prefix('magic1');h('488b4308 83e001 483b4310');nz('bad')
 h('48837b1000');nz('auth1.active');h('488b4328 480b4330');nz('bad');go('auth1.pin')
 L('auth1.active');h('48837b3000');z('bad')
 L('auth1.pin');h('488d7338');j('488d3d','pin.1');h('b920000000 f3a6');nz('bad');hmaccheck(88)
 def slot(tag,ido,dev,ino,hasho,allowed):
  # Exactly canonical ID, zero inactive tuple, or matching fixed pin and nonzero inode.
  h('488b83'+imm(ido)+' 4885c0');nz(tag+'.active')
  h('488b83'+imm(dev)+' 480b83'+imm(ino));nz('bad')
  h('488db3'+imm(hasho));j('488d3d','zero32');h('b920000000 f3a6');nz('bad');go(tag+'.done')
  L(tag+'.active');h('4883bb'+imm(ino)+'00');z('bad')
  for v in allowed:
   h('4883bb'+imm(ido)+f'{v:02x}');nz(tag+'.next.'+str(v));h('488db3'+imm(hasho));j('488d3d','pin.'+str(v));h('b920000000 f3a6');nz('bad');go(tag+'.done');L(tag+'.next.'+str(v))
  go('bad');L(tag+'.done')
 L('auth2');prefix('magic2');slot('current',16,40,48,56,(1,2));slot('previous',88,96,104,112,(1,))
 h('48837b5800');z('auth2.mac');h('48837b1002');nz('bad')
 L('auth2.mac');hmaccheck(144)
 L('target');get(REC);h('498d1c04 488b4310 4883f801');z('target.1');h('4883f802');nz('bad');go('target.2')
 for version in profiles:
  L('target.'+str(version));set(TVER,version);lookup('dest.'+str(version),ROOTST);zero();own(ROOTST);cmp(ROOTST+24,0o40700);nz('bad')
  get(REC);h('498d1c04')
  for o,st in ((40,0),(48,8)):getq(ROOTST+st);h('483b43'+f'{o:02x}');nz('bad')
  opendir(PARENT,'dest.'+str(version),DIRFDS);same(ROOTST,ST,(0,8,24));call('verify.'+str(version));lookup('dest.'+str(version),ST);zero();same(ROOTST,ST,(0,8,24));h('c3')
 L('emit');call('write');h('31ff');go('exit')
 L('write');h('4189ff 4989f5 4189d6');L('write.loop');h('4585f6');z('write.done');h('4489ff 4c89ee 4489f2');sysc(1);h('4883f8fc');z('write.loop');h('4885c0');j('0f8e','bad');h('4901c5 4129c6');go('write.loop')
 L('write.done');h('c3')
 L('bad');h('bf01000000');L('exit');sysc(60);h('0f0b')
 for version,(dirs,files) in profiles.items():
  suffix=str(version)+'.'
  L('verify.'+str(version))
  for i,p in enumerate(dirs):
   if i:opendir(DIRFDS+4*dirs.index(p.rpartition('/')[0]),'dir.'+suffix+str(i),DIRFDS+4*i,'bad',mode=0o755)
   count=sum(x.rpartition('/')[0]==p for x in dirs[1:])+sum(x.rpartition('/')[0]==p for x in files)
   get(DIRFDS+4*i);put(DFD);set(COUNT,count);call('count')
  for i,(p,(_,n,m,d)) in enumerate(files.items()):
   get(DIRFDS+4*dirs.index(p.rpartition('/')[0]));put(DFD);set(FMODE,0o100000|m);set(SIZE,n);j('4c8d2d','file.'+suffix+str(i));call('read')
   rdi(BUF);get(SIZE);h('89c6 498d9424'+imm(DIGEST));call('sha');zero('bad');rsi(DIGEST);j('488d3d','hash.'+suffix+str(i));h('b920000000 f3a6');nz('bad');close(FD)
  h('c3')
 L('read');edi(DFD);h('4c89ee 498d9424'+imm(PRE)+' 41ba00010000');sysc(262);zero('bad');own(PRE,'bad')
 get(FMODE);h('413b8424'+imm(PRE+24));nz('bad');h('4983bc24'+imm(PRE+16)+'01');nz('bad');get(SIZE);h('493b8424'+imm(PRE+48));nz('bad')
 edi(DFD);h('4c89ee ba00080a00 4531d2');sysc(257);neg('bad');put(FD);stat(FD,label='bad')
 for off in (0,8,16,24,48):getq(PRE+off);h('493b8424'+imm(ST+off));nz('bad')
 L('pread');edi(FD);rsi(BUF);get(SIZE);h('89c2 4531d2');sysc(17);h('4883f8fc');z('pread');h('413b8424'+imm(SIZE));nz('bad');h('c3')
 L('count');edi(DFD);rsi(DENTS);h('ba00200000');sysc(217);h('4883f8fc');z('count');neg('bad');h('4885c0');z('count.end')
 h('4989c0');rsi(DENTS);h('4989f1');L('count.record');h('4983f818');j('0f82','bad');h('410fb74110 83f818');j('0f82','bad');h('4c39c0');j('0f87','bad')
 h('418079132e');nz('count.entry');h('4180791400');z('count.next');h('418079142e');nz('count.entry');h('4180791500');z('count.next')
 L('count.entry');cmp(COUNT,0);z('bad');h('41ff8c24'+imm(COUNT))
 L('count.next');h('4901c1 4929c0');nz('count.record');go('count')
 L('count.end');cmp(COUNT,0);nz('bad');h('c3')

 L('sha');a.b.extend(C.sha_body())
 for label,b in [('dot',b'.'),('state',STATE.encode()),('pending',PENDING.encode()),('dest.1',A.DEST.encode()),('dest.2',C.DEST.encode()),('magic1',b'PZDBAC01'),('magic2',MAGIC),('pin.1',bytes.fromhex(A.CHASH)),('pin.2',bytes.fromhex(C.CHASH)),('zero32',bytes(32)),('empty',b'EMPTY\n'),('null',b''),('memcore',b'pz-dbes-core'),('core.name',b'pz-core')]:
  L(label);a.b.extend(b+b'\0')
 for cmd in cmds:L('arg.'+cmd);a.b.extend(cmd.encode()+b'\0')
 for cmd in cmds[4:]:L('core.'+cmd);a.b.extend(cmd[5:].encode()+b'\0')
 for version,(dirs,files) in profiles.items():
  suffix=str(version)+'.'
  for i,p in enumerate(dirs[1:],1):L('dir.'+suffix+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0')
  for i,(p,(_,n,m,d)) in enumerate(files.items()):L('file.'+suffix+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0');L('hash.'+suffix+str(i));a.b.extend(bytes.fromhex(d))
 return KH.elf(a.finish()) if hasattr(KH,'elf') else _elf(a.finish())
def _elf(code):
 size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'dbes-transition';b=layout(sys.argv[2] if len(sys.argv)>2 else None);p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
