"""Literal x86-64 detached verified administrative dispatch; external byte layout only."""
import hashlib, importlib.util, pathlib, struct, sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r28k'))
spec=importlib.util.spec_from_file_location('_control_catalog',ROOT/'r28k/catalog.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
sys.path.pop(0)
sys.path.insert(0,str(ROOT/'r24a'))
from byte_layout import Image as I,imm,elf
sys.path.pop(0)
RC2='payloads/project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64.tar.gz'
CURRENT='payloads/project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64.tar.gz'
# Selector -> (exact installed native executable, exact argv[1], largest
# required caller fd, optional embedded archive input). No arbitrary argv.
COMMANDS={}
for prefix,tool,payload,cmds in (
 ('rc2','native/dbes-deploy-rc2',RC2,('admit','stage','publish','inspect')),
 ('current','native/dbes-deploy',CURRENT,('admit','stage','publish','inspect','sync-published')),
 ('recovery','native/dbes-recovery',None,('inventory','retain','restore')),
 ('transition','native/dbes-transition-11',None,('status','activate','upgrade','rollback','core-version','core-catalog','core-build','core-inspect','keyring-status','keyring-bootstrap','keyring-update','anchor-status')),
 ('author','author/dbes-author-lease',None,('build-v1','build-v2','inspect','patch','receive','check-output','active-state','authority-snapshot','catalog-v1','catalog-v2','abi-core.md','abi-r23a-ABI.md','abi-r23a-DEPENDENCIES.md','abi-r26a.md','abi-r26b.md','abi-r26c.md','abi-r26d.md','abi-r26e.md','abi-r26f.md','abi-r26g.md','abi-catalog-inventory','abi-services'))):
 for cmd in cmds:
  last=6 if prefix=='author' and cmd in ('receive','check-output') else 5 if prefix in ('transition','author') else 4
  COMMANDS[prefix+'-'+cmd]=(tool,cmd,last,payload if cmd in ('admit','stage') else None)
SELECTORS={'verify':(None,None,3,None),'manifest':(None,None,3,None),**COMMANDS}

def layout(probe=None):
 assert probe in (None,'after-tree','after-tool-seal','after-payload-seal')
 _,_,dirs,files=P.bundle();dm=P.modes()
 assert set(v[0] for v in COMMANDS.values())<=set(files) and all(files[n][2]==0o755 for n in {v[0] for v in COMMANDS.values()})
 a=I();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 def zero():h('4885c0');nz('bad')
 def neg():h('4885c0');j('0f88','bad')
 UID,MODE,LAST,PARENT,DFD,FD,SIZE,FMODE,COUNT,OUTCUR,OUTNEXT,DEPTH,EXE,INPUT=range(0,56,4)
 ST,PRE,PARENTST,CURST,NEXTST,AUTHST=128,272,416,560,704,848
 DIRFDS,DIRSTAT,DIGEST,MASK,ARGV,ENV,DENTS,BUF=1472,1536,2304,2336,2400,2424,4096,16384
 assert AUTHST+4*144<=DIRFDS and DIRSTAT+len(dirs)*144<=DIGEST
 assert BUF+max(v[1] for v in files.values())<0x80000
 def put(o):h('41898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def edi(o):h('418bbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 def rdi(o):h('498dbc24'+imm(o))
 def setv(o,n):h('41c78424'+imm(o)+imm(n))
 def cmpv(o,n):h('4181bc24'+imm(o)+imm(n))
 def inc(o):h('41ff8424'+imm(o))
 def ptr(o,label):j('488d05',label);h('49898424'+imm(o))
 def stat(fd,off=ST):edi(fd);rsi(off);sc(5);zero()
 def stat_const(fd,off):h('bf'+imm(fd));rsi(off);sc(5);zero()
 def own(off):get(UID);h('413b8424'+imm(off+28));nz('bad')
 def directory(off,mode=0o700):own(off);cmpv(off+24,0o40000|mode);nz('bad')
 def same(x,y,offsets=(0,8,16,24,48,88,96,104,112)):
  for o in offsets:getq(x+o);h('493b8424'+imm(y+o));nz('bad')
 def close(fd):edi(fd);sc(3);zero()
 def lock(fd):edi(fd);h('be05000000');sc(73);zero()
 def mark(name):
  if probe==name:sc(39);h('89c7 be13000000');sc(62);zero()
 def opendir(fd,label,out,off,mode=0o700):
  edi(fd);j('488d35',label);h('ba00000b00 4531d2');sc(257);neg();put(out);stat(out,off);directory(off,mode)
 def lookup(fd,label,off):
  edi(fd);j('488d35',label);h('498d9424'+imm(off)+' 41ba00010000');sc(262)
 def absent(fd,label):
  lookup(fd,label,ST);h('4883f8fe');nz('bad')
 def hashed_member(p):
  idx=list(files).index(p);_,n,m,d=files[p]
  get(DIRFDS+4*dirs.index(p.rpartition('/')[0]));put(DFD);setv(FMODE,0o100000|m);setv(SIZE,n)
  j('4c8d2d','file.'+str(idx));call('read')
  rdi(BUF);h('be'+imm(n)+' 498d9424'+imm(DIGEST));call('sha');zero()
  rsi(DIGEST);j('488d3d','hash.'+str(idx));h('b920000000 f3a6');nz('bad')
  stat(FD);call('same.file');close(FD)
 def memseal(label,flags,out,executable):
  j('488d3d',label);h('be'+imm(flags));sc(319);neg();put(out)
  edi(out);rsi(BUF);get(SIZE);h('89c2');call('write')
  if executable:edi(out);h('be40010000');sc(91);zero()
  edi(out);h('be09040000 ba3f000000');sc(72);zero()
  edi(out);h('be0a040000 31d2');sc(72);h('83f83f');nz('bad')
 # Exact selector and no additional argv. Static ELF entry, bounded stack.
 h('4989e7 4881ec00000800 4989e4 fc 4c89e7 31c0 b900020000 f348ab')
 h('49833f02');nz('bad')
 for i,(name,(_,_,last,_)) in enumerate(SELECTORS.items()):
  h('498b7710');j('488d3d','arg.'+name);h('b9'+imm(len(name)+1)+' f3a6')
  nz('next.'+name);setv(MODE,i);setv(LAST,last);go('authority');L('next.'+name)
 go('bad');L('authority')
 # Exact required FDs. Drop unrelated inherited capabilities before
 # opening private descriptions for the control parent / installed root.
 for fd in range(7):
  if fd>=4:cmpv(LAST,fd);j('0f82','skip.auth.'+str(fd))
  h('bf'+imm(fd)+' be01000000 31d2');sc(72);neg()
  if fd>=4:L('skip.auth.'+str(fd))
 get(LAST);h('8d7801 beffffffff 31d2');sc(436);zero()
 sc(107);put(UID)
 h('49c78424'+imm(MASK)+imm(0x1000)+' 31ff');rsi(MASK);h('31d2 41ba08000000');sc(14);zero()
 # Verify actual caller-owned private directory descriptors.
 for fd in range(3,7):
  cmpv(LAST,fd);j('0f82','skip.stat.'+str(fd))
  off=AUTHST+(fd-3)*144;stat_const(fd,off);directory(off)
  L('skip.stat.'+str(fd))
 # Every pair must be disjoint in both directions, anchored by descriptor
 # identity rather than lexical path. Bounded climb to filesystem root.
 for x in range(3,7):
  for y in range(3,7):
   if x==y:continue
   tag=f'pair.{x}.{y}';cmpv(LAST,max(x,y));j('0f82',tag+'.done')
   h('bf'+imm(x));j('488d35','dot');h('ba00000b00 4531d2');sc(257);neg();put(OUTCUR);setv(DEPTH,0)
   L(tag+'.loop');stat(OUTCUR,CURST)
   off=AUTHST+(y-3)*144
   getq(CURST);h('493b8424'+imm(off));nz(tag+'.different')
   getq(CURST+8);h('493b8424'+imm(off+8));z('bad')
   L(tag+'.different')
   edi(OUTCUR);j('488d35','dotdot');h('ba00000b00 4531d2');sc(257);neg();put(OUTNEXT);stat(OUTNEXT,NEXTST)
   getq(CURST);h('493b8424'+imm(NEXTST));nz(tag+'.advance')
   getq(CURST+8);h('493b8424'+imm(NEXTST+8));nz(tag+'.advance')
   close(OUTCUR);close(OUTNEXT);go(tag+'.done')
   L(tag+'.advance');close(OUTCUR);get(OUTNEXT);put(OUTCUR);inc(DEPTH);cmpv(DEPTH,256);j('0f83','bad');go(tag+'.loop')
   L(tag+'.done')
 # Control parent lock + final exact root lock; ambiguous stage refuses.
 h('bf03000000');j('488d35','dot');h('ba00000b00 4531d2');sc(257);neg();put(PARENT)
 stat(PARENT,PARENTST);directory(PARENTST);same(AUTHST,PARENTST,(0,8,24));lock(PARENT)
 absent(PARENT,'stage')
 lookup(PARENT,'dest',PRE);zero();directory(PRE)
 opendir(PARENT,'dest',DIRFDS,DIRSTAT);same(PRE,DIRSTAT);lock(DIRFDS)
 for i,p in enumerate(dirs):
  if i:opendir(DIRFDS+4*dirs.index(p.rpartition('/')[0]),'dir.'+str(i),DIRFDS+4*i,DIRSTAT+144*i,dm[p])
  count=sum(x.rpartition('/')[0]==p for x in dirs[1:])+sum(x.rpartition('/')[0]==p for x in files)
  get(DIRFDS+4*i);put(DFD);setv(COUNT,count);call('count')
 for p in files:hashed_member(p)
 call('control.recheck');mark('after-tree')
 # No generic file or program selector: only exact verification and
 # manifest data or the fixed upstream command map.
 cmpv(MODE,0);nz('not.verify')
 j('488d35','verified');h('ba'+imm(len('VERIFIED '+P.MHASH+'\n'))+' bf01000000');go('emit')
 L('not.verify');cmpv(MODE,1);nz('select.tool')
 hashed_member('MANIFEST.json');call('control.recheck')
 rsi(BUF);get(SIZE);h('89c2 bf01000000');go('emit')
 L('select.tool')
 for i,(name,(tool,cmd,last,payload)) in enumerate(SELECTORS.items()):
  if tool is None:continue
  cmpv(MODE,i);nz('tool.next.'+name)
  ptr(ARGV,'tool.'+tool);ptr(ARGV+8,'command.'+cmd)
  setv(COUNT,0 if payload is None else 1 if payload==RC2 else 2)
  go('tool.read.'+tool)
  L('tool.next.'+name)
 go('bad')
 for tool in sorted({v[0] for v in COMMANDS.values()}):
  L('tool.read.'+tool);hashed_member(tool);go('seal.tool')
 L('seal.tool');memseal('memtool',0x13,EXE,True);mark('after-tool-seal')
 cmpv(COUNT,0);z('dispatch');cmpv(COUNT,1);nz('payload.current')
 hashed_member(RC2);go('seal.payload')
 L('payload.current');hashed_member(CURRENT)
 L('seal.payload');memseal('meminput',0x0b,INPUT,False);mark('after-payload-seal')
 edi(INPUT);h('31f6 31d2');sc(8);zero()
 edi(INPUT);h('31f6 31d2');sc(292);zero()
 L('dispatch');call('control.recheck')
 # Control FDs remain locked through verification/sealing/exec boundary.
 # Downstream pinned tools retain their own existing lifecycle/lease ABI.
 h('bf03000000 beffffffff ba04000000');sc(436);zero()
 h('bf04000000 be03000000 31d2');sc(292);h('4883f803');nz('bad')
 cmpv(LAST,5);j('0f82','exec')
 h('bf05000000 be04000000 31d2');sc(292);h('4883f804');nz('bad')
 cmpv(LAST,6);j('0f82','exec')
 h('bf06000000 be05000000 31d2');sc(292);h('4883f805');nz('bad')
 L('exec');edi(EXE);j('488d35','null');h('498d9424'+imm(ARGV)+' 4d8d9424'+imm(ENV)+' 41b800100000');sc(322);go('bad')
 # Check exact directory inode, mode and timestamps on anchored FDs and
 # parent-relative name lookups; ensure no ambiguous staged tree appeared.
 L('control.recheck');stat(PARENT);same(PARENTST,ST,(0,8,24));absent(PARENT,'stage')
 lookup(PARENT,'dest',ST);zero();same(DIRSTAT,ST)
 for i,p in enumerate(dirs):
  off=DIRSTAT+144*i;stat(DIRFDS+4*i);same(off,ST)
  if i:lookup(DIRFDS+4*dirs.index(p.rpartition('/')[0]),'dir.'+str(i),ST);zero();same(off,ST)
 h('c3')
 # Exact file verifier from the frozen R28-K admission model.
 L('read');edi(DFD);h('4c89ee 498d9424'+imm(PRE)+' 41ba00010000');sc(262);zero();own(PRE)
 get(FMODE);h('413b8424'+imm(PRE+24));nz('bad');h('4983bc24'+imm(PRE+16)+'01');nz('bad');get(SIZE);h('493b8424'+imm(PRE+48));nz('bad')
 edi(DFD);h('4c89ee ba00080a00 4531d2');sc(257);neg();put(FD);stat(FD);call('same.file')
 L('pread');edi(FD);rsi(BUF);get(SIZE);h('89c2 4531d2');sc(17);h('4883f8fc');z('pread');h('413b8424'+imm(SIZE));nz('bad');h('c3')
 L('same.file');same(PRE,ST);h('c3')
 L('count');edi(DFD);rsi(DENTS);h('ba00200000');sc(217);h('4883f8fc');z('count');neg();h('4885c0');z('count.end')
 h('4989c0');rsi(DENTS);h('4989f1')
 L('count.record');h('4983f818');j('0f82','bad');h('410fb74110 83f818');j('0f82','bad');h('4c39c0');j('0f87','bad')
 h('418079132e');nz('count.entry');h('4180791400');z('count.next');h('418079142e');nz('count.entry');h('4180791500');z('count.next')
 L('count.entry');cmpv(COUNT,0);z('bad');h('41ff8c24'+imm(COUNT))
 L('count.next');h('4901c1 4929c0');nz('count.record');go('count')
 L('count.end');cmpv(COUNT,0);nz('bad');h('c3')
 L('emit');call('write');h('31ff');go('exit')
 L('write');h('4189ff 4989f5 4189d6')
 L('write.loop');h('4585f6');z('write.done');h('4489ff 4c89ee 4489f2');sc(1);h('4883f8fc');z('write.loop');h('4885c0');j('0f8e','bad');h('4901c5 4129c6');go('write.loop')
 L('write.done');h('c3')
 L('bad');h('bf01000000');L('exit');sc(60);h('0f0b')
 L('sha');a.b.extend(P.sha_body())
 for label,b in (('dot',b'.'),('dotdot',b'..'),('stage',P.STAGE.encode()),('dest',P.DEST.encode()),('null',b''),('memtool',b'pz-control-sealed-tool'),('meminput',b'pz-control-sealed-payload'),('verified',('VERIFIED '+P.MHASH+'\n').encode())):
  L(label);a.b.extend(b+b'\0')
 for name in SELECTORS:L('arg.'+name);a.b.extend(name.encode()+b'\0')
 for tool in sorted({v[0] for v in COMMANDS.values()}):L('tool.'+tool);a.b.extend(tool.rsplit('/',1)[-1].encode()+b'\0')
 for cmd in sorted({v[1] for v in COMMANDS.values()}):L('command.'+cmd);a.b.extend(cmd.encode()+b'\0')
 for i,p in enumerate(dirs[1:],1):L('dir.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0')
 for i,(p,(_,n,m,d)) in enumerate(files.items()):
  L('file.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0');L('hash.'+str(i));a.b.extend(bytes.fromhex(d))
 return elf(a.finish())
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R
 probe=sys.argv[2] if len(sys.argv)>2 else None
 name='dbes-control-run' if probe is None else 'dbes-control-run-'+probe
 b=layout(probe);(out/name).write_bytes(b);(out/name).chmod(0o755);(out/(name+'.hex')).write_text(b.hex(' ')+'\n')
 print(len(b),hashlib.sha256(b).hexdigest())
