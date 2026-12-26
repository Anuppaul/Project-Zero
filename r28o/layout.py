"""Literal x86-64 host-overlay verification and sealed source snapshot.
Derived from frozen R28-L exact-tree instruction patterns; external byte layout only.
"""
import hashlib,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r28n'))
import overlay_catalog as P
sys.path.pop(0)
sys.path.insert(0,str(ROOT/'r24a'))
from byte_layout import Image as I,imm,elf
sys.path.pop(0)
SOURCES=('host/transport.py','host/host_gate.py','host/author.py','host/server.py')
DISPATCHER='r28l/dbes-control-run'
SELECTORS=('verify','manifest','snapshot')
def snapshot_header(files):
 total=sum(files[n][1] for n in SOURCES)
 return struct.pack('<8sII32s32s',b'PZHOSR01',len(SOURCES),total,bytes.fromhex(P.MHASH),bytes.fromhex(files[DISPATCHER][3]))+b''.join(struct.pack('<II32s',i+1,files[n][1],bytes.fromhex(files[n][3])) for i,n in enumerate(SOURCES))
def layout(probe=None):
 assert probe in (None,'after-tree','after-first-source','after-snapshot-seal')
 _,_,dirs,files=P.bundle();dm=P.modes()
 header=snapshot_header(files);total=len(header)+sum(files[n][1] for n in SOURCES)
 assert len(header)==240 and total==30144
 a=I();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 def zero():h('4885c0');nz('bad')
 def neg():h('4885c0');j('0f88','bad')
 UID,MODE,PARENT,DFD,FD,SIZE,FMODE,COUNT,SNAPSHOT=range(0,36,4)
 ST,PRE,PARENTST,AUTHST=128,272,416,560
 DIRFDS,DIRSTAT,DIGEST,MASK,DENTS,BUF,BUNDLE=768,832,1536,1568,4096,16384,65536
 assert AUTHST+144<=DIRFDS and DIRSTAT+len(dirs)*144<=DIGEST
 assert BUF+max(v[1] for v in files.values())<BUNDLE and BUNDLE+total<0x80000
 def put(o):h('41898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def edi(o):h('418bbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 def rdi(o):h('498dbc24'+imm(o))
 def setv(o,n):h('41c78424'+imm(o)+imm(n))
 def cmpv(o,n):h('4181bc24'+imm(o)+imm(n))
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
 # Fixed selector, caller private parent FD3 only.
 h('4989e7 4881ec00000800 4989e4 fc 4c89e7 31c0 b900020000 f348ab')
 h('49833f02');nz('bad')
 for i,name in enumerate(SELECTORS):
  h('498b7710');j('488d3d','arg.'+name);h('b9'+imm(len(name)+1)+' f3a6')
  nz('next.'+name);setv(MODE,i);go('authority');L('next.'+name)
 go('bad');L('authority')
 for fd in range(4):
  h('bf'+imm(fd)+' be01000000 31d2');sc(72);neg()
 h('bf04000000 beffffffff 31d2');sc(436);zero()
 sc(107);put(UID)
 h('49c78424'+imm(MASK)+imm(0x1000)+' 31ff');rsi(MASK);h('31d2 41ba08000000');sc(14);zero()
 stat_const(3,AUTHST);directory(AUTHST)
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
 # Exact data outputs only. Source snapshot second-reads every selected
 # member, assembles fixed header and records, seals nonexec memfd, and
 # emits only after every selected digest and final directory binding pass.
 cmpv(MODE,0);nz('not.verify')
 call('control.recheck')
 j('488d35','verified');h('ba'+imm(len('VERIFIED '+P.MHASH+'\n'))+' bf01000000');go('emit')
 L('not.verify');cmpv(MODE,1);nz('snapshot')
 hashed_member('MANIFEST.json');call('control.recheck')
 rsi(BUF);get(SIZE);h('89c2 bf01000000');go('emit')
 L('snapshot');j('488d35','header');rdi(BUNDLE);h('b9'+imm(len(header))+' f3a4')
 off=len(header)
 for i,p in enumerate(SOURCES):
  hashed_member(p);rsi(BUF);rdi(BUNDLE+off);h('b9'+imm(files[p][1])+' f3a4');off+=files[p][1]
  if i==0:mark('after-first-source')
 assert off==total
 j('488d3d','memsnapshot');h('be0b000000');sc(319);neg();put(SNAPSHOT)
 edi(SNAPSHOT);rsi(BUNDLE);h('ba'+imm(total));call('write')
 edi(SNAPSHOT);h('be09040000 ba3f000000');sc(72);zero()
 edi(SNAPSHOT);h('be0a040000 31d2');sc(72);h('83f83f');nz('bad')
 mark('after-snapshot-seal');call('control.recheck')
 edi(SNAPSHOT);rsi(BUNDLE);h('ba'+imm(total)+' 4531d2');sc(17);h('483d'+imm(total));nz('bad')
 close(SNAPSHOT);rsi(BUNDLE);h('ba'+imm(total)+' bf01000000');go('emit')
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
 for label,b in (('dot',b'.'),('stage',P.STAGE.encode()),('dest',P.DEST.encode()),('memsnapshot',b'pz-sealed-host-sources'),('verified',('VERIFIED '+P.MHASH+'\n').encode())):
  L(label);a.b.extend(b+b'\0')
 L('header');a.b.extend(header)
 for name in SELECTORS:L('arg.'+name);a.b.extend(name.encode()+b'\0')
 for i,p in enumerate(dirs[1:],1):L('dir.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0')
 for i,(p,(_,n,m,d)) in enumerate(files.items()):
  L('file.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0');L('hash.'+str(i));a.b.extend(bytes.fromhex(d))
 return elf(a.finish())
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R
 probe=sys.argv[2] if len(sys.argv)>2 else None
 name='dbes-host-overlay-admit' if probe is None else 'dbes-host-overlay-admit-'+probe
 b=layout(probe);(out/name).write_bytes(b);(out/name).chmod(0o755);(out/(name+'.hex')).write_text(b.hex(' ')+'\n')
 print(len(b),hashlib.sha256(b).hexdigest())
