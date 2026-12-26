"""Literal native detached control archive admission, extraction and publication. Layout only."""
import hashlib,importlib.util,pathlib,struct,sys
from catalog import R,ROOT,DEST,STAGE,N,D,CHASH,DHASH,bundle,components,modes,archive_sha_body
sys.path.insert(0,str(ROOT/'r24a'))
from byte_layout import Image as I,imm
def layout(probe=None):
 comp,plain,dirs,files=bundle();gun,sha=components();dm=modes()
 allowed={None,'stage-created','files-complete','verified','stage-synced','before-rename','after-rename','after-parent-sync','fail-file-sync','fail-stage-sync','fail-publish-sync','input-admitted','input-sealed','decoder-complete','expanded-admitted'}|{f'file-{i+1}' for i in range(len(files))}
 assert probe in allowed
 a=I();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sysc(n):h('b8'+imm(n)+' 0f05')
 def zero():h('4885c0');nz('bad')
 def neg():h('4885c0');j('0f88','bad')
 UID,PARENT,ROOTFD,MODE,INPUT,EXE,OUT,ERR,CHILD,PID,PFD,TIMER,CUR,READLEN,FOUND=range(0,60,4)
 DIRFDS,ST,ROOTST,TMPST,ARGV,ENV,POLL,STATUS,ITS,MASK,DIGEST,BUF,DECODE=64,256,400,544,688,704,720,736,744,784,800,4096,1048576
 DFD,FD,COUNT,SIZE,FMODE,PRE,DENTS=856,860,864,868,872,TMPST,983040
 assert DIRFDS+4*len(dirs)<=ST and BUF+max(N+1,max(v[1] for v in files.values()))<=DENTS and DENTS+8192<=DECODE and DECODE+D<0x200000
 def put(o):h('41898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def edi(o):h('418bbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 def rdi(o):h('498dbc24'+imm(o))
 def set(o,n):h('41c78424'+imm(o)+imm(n))
 def cmp(o,n):h('4181bc24'+imm(o)+imm(n))
 def ptr(o,label):j('488d05',label);h('49898424'+imm(o))
 def stat(fd,off=ST):edi(fd);rsi(off);sysc(5);zero()
 def own(off=ST):get(UID);h('413b8424'+imm(off+28));nz('bad')
 def dircheck(fd,off=ST,mode=0o700):stat(fd,off);own(off);cmp(off+24,0o40000|mode);nz('bad')
 def sync(fd):edi(fd);sysc(74);zero()
 def lock(fd,exclusive):edi(fd);h('be'+imm(6 if exclusive else 5));sysc(73);zero()
 def close(fd):edi(fd);sysc(3);zero()
 def mark(name):
  if probe==name:sysc(39);h('89c7 be13000000');sysc(62);zero()
 def failsync(name):
  if probe==name:h('bfffffffff');sysc(74);zero()
 def mkdir(fd,label,mode=0o700):edi(fd);j('488d35',label);h('ba'+imm(mode));sysc(258);zero()
 def opendir(fd,label,out,root=False,mode=0o700):
  if root:h('bf03000000')
  else:edi(fd)
  j('488d35',label);h('ba00000b00 4531d2');sysc(257);neg();put(out);dircheck(out,mode=mode)
 def absent(label):
  edi(PARENT);j('488d35',label);h('498d9424'+imm(TMPST)+' 41ba00010000');sysc(262);h('4883f8fe');nz('bad')
 def hashcheck(off,n,label):
  rdi(off);h('be'+imm(n)+' 498d9424'+imm(DIGEST));call('archive.sha');zero()
  rsi(DIGEST);j('488d3d',label);h('b920000000 f3a6');nz('bad')
 def mem(label,flags,out):j('488d3d',label);h('be'+imm(flags));sysc(319);neg();put(out)
 def write_fd(fd,n,label=None,ctx=None):
  edi(fd)
  if label:j('4c8d2d',label)
  else:h('4d8dac24'+imm(ctx))
  h('41be'+imm(n));call('write')
 def seal(fd):
  edi(fd);h('be09040000 ba3f000000');sysc(72);zero();edi(fd);h('be0a040000 31d2');sysc(72);h('83f83f');nz('bad')
 def childimage(label,n):
  mem('memexe',0x13,EXE);write_fd(EXE,n,label=label);edi(EXE);h('be40010000');sysc(91);zero();seal(EXE);ptr(ARGV,'arg.'+label);call('run');close(EXE)
 def read_exact(fd,off,n):
  edi(fd);rsi(off);h('ba'+imm(n)+' 4531d2');sysc(17);h('483d'+imm(n));nz('bad')
 def capture_size(fd,n):stat(fd);getq(ST+48);h('483d'+imm(n));nz('bad')
 def capture_close():close(OUT);close(ERR)
 def metadata(fd,n,m):
  stat(fd);own();cmp(ST+24,0o100000|m);nz('bad');h('4983bc24'+imm(ST+16)+'01');nz('bad');getq(ST+48);h('483d'+imm(n));nz('bad')
 def fileopen(p,idx,writing=False):
  parent=DIRFDS+4*dirs.index(p.rpartition('/')[0]);edi(parent);j('488d35','file.'+str(idx));h('bac1000a00 41ba80010000' if writing else 'ba00080a00 4531d2');sysc(257);neg();put(CUR)
 def ack(label,value):
  j('4c8d2d',label);h('41be'+imm(len(value))+' bf01000000');call('write');go('success')
 # Exact selector, fixed stage and final names; no caller path besides FD3.
 h('4989e7 4881ec00002000 4989e4 fc 4c89e7 31c0 b980000000 f348ab');h('49833f02');nz('bad')
 for i,cmd in enumerate(('stage','publish','inspect','admit','sync-published')):
  h('498b7710');j('488d3d','arg.'+cmd);h('b9'+imm(len(cmd)+1)+' f3a6');nz('arg.next.'+cmd);set(MODE,i);go('authority');L('arg.next.'+cmd)
 go('bad')
 L('authority')
 for fd in range(4):h('bf'+imm(fd)+' be01000000 31d2');sysc(72);neg()
 h('bf04000000 beffffffff 31d2');sysc(436);zero();sysc(107);put(UID)
 opendir(0,'dot',PARENT,True);edi(PARENT);h('be06000000');sysc(73);zero()
 h('bf00000000');sysc(95)
 h('49c78424'+imm(MASK)+imm(0x1000)+' 31ff');rsi(MASK);h('31d2 41ba08000000');sysc(14);zero()
 # SIGCHLD default; capture children and wait with pidfd/timer.
 h('bf11000000');rsi(832);h('31d2 41ba08000000');sysc(13);zero()
 sysc(39);put(PID);cmp(MODE,1);z('publish');cmp(MODE,2);z('inspect');cmp(MODE,4);z('sync.published')
 cmp(MODE,3);z('input');absent('stage');absent('dest')
 # Input exact EOF before any namespace write; one overflow byte maximum.
 L('input');get(READLEN);h('89c2 498db404'+imm(BUF)+' b8'+imm(N+1)+' 29d0 89c2 31ff 31c0 0f05 4883f8fc');z('input');h('4885c0');neg();z('input.end');h('41018424'+imm(READLEN));cmp(READLEN,N);j('0f87','bad');go('input')
 L('input.end');cmp(READLEN,N);nz('bad');hashcheck(BUF,N,'chash');mark('input-admitted')
 mem('meminput',0x0b,INPUT);write_fd(INPUT,N,ctx=BUF);seal(INPUT);edi(INPUT);h('31f6 31d2');sysc(8);zero();mark('input-sealed')
 childimage('gun',len(gun));mark('decoder-complete');capture_size(OUT,D);capture_size(ERR,0);read_exact(OUT,DECODE,D);capture_close();close(INPUT);set(INPUT,0);hashcheck(DECODE,D,'dhash');mark('expanded-admitted');cmp(MODE,3);z('admit.ack')
 # Only decoded bytes at pinned canonical offsets can reach exclusive file creation.
 mkdir(PARENT,'stage');mark('stage-created');opendir(PARENT,'stage',ROOTFD);lock(ROOTFD,True);get(ROOTFD);put(DIRFDS);dircheck(ROOTFD,ROOTST)
 for i,p in enumerate(dirs[1:],1):
  pp,_,_=p.rpartition('/');mkdir(DIRFDS+4*dirs.index(pp),'dir.'+str(i),dm[p]);opendir(DIRFDS+4*dirs.index(pp),'dir.'+str(i),DIRFDS+4*i,mode=dm[p])
 for i,(p,(off,n,m,d)) in enumerate(files.items()):
  fileopen(p,i,True);write_fd(CUR,n,ctx=DECODE+off);edi(CUR);h('be'+imm(m));sysc(91);zero();metadata(CUR,n,m);failsync('fail-file-sync');sync(CUR);close(CUR);mark('file-'+str(i+1))
 mark('files-complete');call('verify');mark('verified');call('syncdirs');sync(PARENT);mark('stage-synced');call('source.id')
 ack('ack.stage',('STAGED '+STAGE+'\n').encode())
 # Explicit publication, never invoked by stage or inspect; reverify and resync all.
 L('sync.published');absent('stage');opendir(PARENT,'dest',ROOTFD);lock(ROOTFD,True);get(ROOTFD);put(DIRFDS);dircheck(ROOTFD,ROOTST);call('open.dirs');go('publish.verify')
 L('publish');absent('dest');opendir(PARENT,'stage',ROOTFD);lock(ROOTFD,True);get(ROOTFD);put(DIRFDS);dircheck(ROOTFD,ROOTST);call('open.dirs');L('publish.verify');call('verify');mark('verified')
 for i,(p,(off,n,m,d)) in enumerate(files.items()):
  fileopen(p,i);metadata(CUR,n,m);failsync('fail-file-sync');sync(CUR);close(CUR)
 call('syncdirs');cmp(MODE,4);z('resync.ack');call('source.id');mark('before-rename')
 edi(PARENT);j('488d35','stage');h('418b9424'+imm(PARENT));j('4c8d15','dest');h('41b801000000');sysc(316);zero();mark('after-rename')
 edi(PARENT);j('488d35','dest');h('498d9424'+imm(TMPST)+' 41ba00010000');sysc(262);zero();call('identity');failsync('fail-publish-sync');sync(PARENT);mark('after-parent-sync')
 ack('ack.publish',('PUBLISHED '+DEST+'\n').encode())
 L('resync.ack');edi(PARENT);j('488d35','dest');h('498d9424'+imm(TMPST)+' 41ba00010000');sysc(262);zero();call('identity');sync(PARENT);ack('ack.synced',('SYNCED '+DEST+'\n').encode())
 # Pair-local read-only inspect: both present ambiguous; invalid residue refuses.
 L('inspect');edi(PARENT);j('488d35','stage');h('498d9424'+imm(TMPST)+' 41ba00010000');sysc(262);h('4883f8fe');z('inspect.dest');zero();set(FOUND,1)
 L('inspect.dest');edi(PARENT);j('488d35','dest');h('498d9424'+imm(TMPST)+' 41ba00010000');sysc(262);h('4883f8fe');z('inspect.stage');zero();cmp(FOUND,0);nz('bad')
 opendir(PARENT,'dest',ROOTFD);lock(ROOTFD,False);get(ROOTFD);put(DIRFDS);call('open.dirs');call('verify');ack('ack.obs.dest',('OBSERVED_PUBLISHED '+DEST+'\n').encode())
 L('inspect.stage');cmp(FOUND,0);z('inspect.empty');opendir(PARENT,'stage',ROOTFD);lock(ROOTFD,False);get(ROOTFD);put(DIRFDS);call('open.dirs');call('verify');ack('ack.obs.stage',('OBSERVED_STAGE '+STAGE+'\n').encode())
 L('inspect.empty');ack('ack.empty',b'EMPTY\n')
 L('admit.ack');ack('ack.admit',('ADMITTED '+CHASH+'\n').encode())
 L('open.dirs')
 for i,p in enumerate(dirs[1:],1):opendir(DIRFDS+4*dirs.index(p.rpartition('/')[0]),'dir.'+str(i),DIRFDS+4*i,mode=dm[p])
 h('c3')
 L('syncdirs');failsync('fail-stage-sync')
 for i in reversed(range(len(dirs))):sync(DIRFDS+4*i)
 h('c3')
 L('verify')
 for i,p in enumerate(dirs):
  count=sum(x.rpartition('/')[0]==p for x in dirs[1:])+sum(x.rpartition('/')[0]==p for x in files)
  get(DIRFDS+4*i);put(DFD);set(COUNT,count);call('count')
 for i,(p,(_,n,m,d)) in enumerate(files.items()):
  get(DIRFDS+4*dirs.index(p.rpartition('/')[0]));put(DFD);set(FMODE,0o100000|m);set(SIZE,n)
  j('4c8d2d','file.'+str(i));call('read')
  rdi(BUF);get(SIZE);h('89c6 498d9424'+imm(DIGEST));call('sha');zero()
  rsi(DIGEST);j('488d3d','hash.'+str(i));h('b920000000 f3a6');nz('bad');stat(FD);call('same.file');edi(FD);sysc(3);zero()
 h('c3')
 L('read');edi(DFD);h('4c89ee 498d9424'+imm(PRE)+' 41ba00010000');sysc(262);zero();own(PRE)
 get(FMODE);h('413b8424'+imm(PRE+24));nz('bad');h('4983bc24'+imm(PRE+16)+'01');nz('bad');get(SIZE);h('493b8424'+imm(PRE+48));nz('bad')
 edi(DFD);h('4c89ee ba00080a00 4531d2');sysc(257);neg();put(FD);stat(FD)
 call('same.file')
 L('pread');edi(FD);rsi(BUF);get(SIZE);h('89c2 4531d2');sysc(17);h('4883f8fc');z('pread');h('413b8424'+imm(SIZE));nz('bad');h('c3')
 L('same.file')
 for off in (0,8,16,24,48,88,96,104,112):getq(PRE+off);h('493b8424'+imm(ST+off));nz('bad')
 h('c3')
 L('count');edi(DFD);rsi(DENTS);h('ba00200000');sysc(217);h('4883f8fc');z('count');neg();h('4885c0');z('count.end')
 h('4989c0');rsi(DENTS);h('4989f1');L('count.record');h('4983f818');j('0f82','bad');h('410fb74110 83f818');j('0f82','bad');h('4c39c0');j('0f87','bad')
 h('418079132e');nz('count.entry');h('4180791400');z('count.next');h('418079142e');nz('count.entry');h('4180791500');z('count.next')
 L('count.entry');cmp(COUNT,0);z('bad');h('41ff8c24'+imm(COUNT))
 L('count.next');h('4901c1 4929c0');nz('count.record');go('count')
 L('count.end');cmp(COUNT,0);nz('bad');h('c3')
 L('source.id');edi(PARENT);j('488d35','stage');h('498d9424'+imm(TMPST)+' 41ba00010000');sysc(262);zero()
 L('identity')
 for off in (0,8,24):getq(ROOTST+off);h('493b8424'+imm(TMPST+off));nz('bad')
 h('c3')
 # Sealed native child; output/diagnostics capture, timerfd + pidfd, parent death guard.
 L('run');mem('memout',0x0b,OUT);mem('memerr',0x0b,ERR)
 h('bf01000000 be00080800');sysc(283);neg();put(TIMER);h('49c78424'+imm(ITS+16)+imm(30));edi(TIMER);h('31f6 498d9424'+imm(ITS)+' 4531d2');sysc(286);zero()
 sysc(57);neg();z('child');put(CHILD);edi(CHILD);h('31f6');sysc(434);h('4885c0');j('0f88','kill');put(PFD)
 get(TIMER);put(POLL);set(POLL+4,1);get(PFD);put(POLL+8);set(POLL+12,1)
 L('poll');rdi(POLL);h('be02000000 baffffffff');sysc(7);h('4883f8fc');z('poll');h('4885c0');j('0f8e','kill');h('664183bc24'+imm(POLL+6)+'00');nz('kill');h('6641f78424'+imm(POLL+14)+'0100');z('kill')
 L('wait');edi(CHILD);rsi(STATUS);h('31d2 4531d2');sysc(61);h('4883f8fc');z('wait');h('413b8424'+imm(CHILD));nz('bad');close(PFD);close(TIMER);cmp(STATUS,0);nz('bad');h('c3')
 L('kill');edi(CHILD);h('be09000000');sysc(62)
 L('reap');edi(CHILD);rsi(STATUS);h('31d2 4531d2');sysc(61);h('4883f8fc');z('reap');go('bad')
 L('child');h('bf01000000 be09000000 31d2 4531d2 4531c0');sysc(157);zero();sysc(110);h('413b8424'+imm(PID));nz('bad')
 for o,fd in ((INPUT,0),(OUT,1),(ERR,2)):
  edi(o);h('be'+imm(fd));sysc(33);h('4883f8'+f'{fd:02x}');nz('bad')
 cmp(ROOTFD,0);nz('child.root');h('bf03000000');sysc(3);zero();go('child.exec');L('child.root');edi(ROOTFD);h('be03000000');sysc(33);h('4883f803');nz('bad')
 L('child.exec');edi(EXE);j('488d35','empty');h('498d9424'+imm(ARGV)+' 4d8d9424'+imm(ENV)+' 41b800100000');sysc(322);go('bad')
 # Write all from r13/r14d; fd retained in r15d across syscalls.
 L('write');h('4189ff');L('write.loop');h('4585f6');z('write.done');h('4489ff 4c89ee 4489f2');sysc(1);h('4883f8fc');z('write.loop');h('4885c0');j('0f8e','bad');h('4901c5 4129c6');go('write.loop')
 L('write.done');h('c3')
 L('success');h('31ff');go('exit');L('bad');h('bf01000000');L('exit');sysc(60);h('0f0b')
 for label,b in [('arg.stage',b'stage'),('arg.publish',b'publish'),('arg.inspect',b'inspect'),('arg.gun',b'gunzip-native'),('arg.admit',b'admit'),('arg.sync-published',b'sync-published'),('ack.synced',('SYNCED '+DEST+'\n').encode()),('ack.admit',('ADMITTED '+CHASH+'\n').encode()),('dot',b'.'),('stage',STAGE.encode()),('dest',DEST.encode()),('meminput',b'pz-dbes-input'),('memexe',b'pz-dbes-exe'),('memout',b'pz-dbes-out'),('memerr',b'pz-dbes-err'),('empty',b''),('ack.stage',('STAGED '+STAGE+'\n').encode()),('ack.publish',('PUBLISHED '+DEST+'\n').encode()),('ack.obs.stage',('OBSERVED_STAGE '+STAGE+'\n').encode()),('ack.obs.dest',('OBSERVED_PUBLISHED '+DEST+'\n').encode()),('ack.empty',b'EMPTY\n'),('chash',bytes.fromhex(CHASH)),('dhash',bytes.fromhex(DHASH))]:
  L(label);a.b.extend(b+b'\0')
 for i,p in enumerate(dirs[1:],1):L('dir.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0')
 for i,(p,(_,n,m,d)) in enumerate(files.items()):L('file.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0');L('hash.'+str(i));a.b.extend(bytes.fromhex(d))
 for label,b in [('gun',gun),('sha',sha),('archive.sha',archive_sha_body())]:L(label);a.b.extend(b)
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'dbes-control-deploy';b=layout(sys.argv[2] if len(sys.argv)>2 else None);p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
