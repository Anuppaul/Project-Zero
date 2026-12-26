"""Literal native host-tool gateway: fixed selectors, SHA pinned sealed execution."""
import hashlib,importlib.util,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
def load(p,n):
 s=importlib.util.spec_from_file_location(n,ROOT/p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
K=load('r24a/byte_layout.py','_layout');I,imm=K.Image,K.imm
import tarfile
KIT=ROOT/'r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz'
CURRENT='361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105'
def inputs():
 assert hashlib.sha256(KIT.read_bytes()).hexdigest()=='0b8394461586c39d83f431b81268009c33bacd1f274c1e0f10ce3226968c021b'
 with tarfile.open(KIT) as t:
  files={}
  for p in TOOLS.values():
   b=t.extractfile(p).read();files[p]=(0,len(b),t.getmember(p).mode,hashlib.sha256(b).hexdigest())
  cat=t.extractfile('catalogs/catalog.pzc').read()
 assert hashlib.sha256(cat).hexdigest()==CURRENT
 n=struct.unpack_from('<I',cat,12)[0];b=cat[24+56*n:24+56*n+965]
 assert hashlib.sha256(b).hexdigest()=='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000'
 return files,b
CATALOG='b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c'
TOOLS={'core':'bin/pz-core','sdk':'bin/pz-sdk'}
COMMANDS={'inspect':('core',['inspect']), 'patch':('core',['patch']), 'receive':('core',['receive','candidate']), 'build':('sdk',[CATALOG]), 'build-v2':('sdk',[CURRENT])}
def layout(probe=None):
 assert probe in (None,'before-read','after-seal')
 files,sha_body=inputs();a=I();h,L,j=a.h,a.label,a.rel
 z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);go=lambda t:j('e9',t);call=lambda t:j('e8',t)
 def sc(n):h('b8'+imm(n)+' 0f05')
 def zero():h('4885c0');nz('bad')
 def neg():h('4885c0');j('0f88','bad')
 UID,ROOTFD,OUTFD,DIR,FD,EXE,MODE,SIZE=range(0,32,4)
 ST,PRE,DIGEST,ARGV,ENV,BUF=64,208,352,400,432,4096
 def put(o):h('41898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def edi(o):h('418bbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 def rdi(o):h('498dbc24'+imm(o))
 def cmp(o,n):h('4181bc24'+imm(o)+imm(n))
 def set(o,n):h('41c78424'+imm(o)+imm(n))
 def stat(fd,off=ST):edi(fd);rsi(off);sc(5);zero()
 def owner(off):get(UID);h('413b8424'+imm(off+28));nz('bad')
 def dcheck(fd,mode):stat(fd);owner(ST);cmp(ST+24,0o40000|mode);nz('bad')
 def same(x,y):
  for o in (0,8,16,24,48):getq(x+o);h('493b8424'+imm(y+o));nz('bad')
 def close(fd):edi(fd);sc(3);zero()
 def mark(p):
  if p==probe:sc(39);h('89c7 be13000000');sc(62);zero()
 h('4989e7 4881ec00000200 4989e4 fc 4c89e7 31c0 b980000000 f348ab')
 h('49833f03');z('args');h('49833f04');nz('bad')
 L('args')
 for i,(cmd,(tool,args)) in enumerate(COMMANDS.items()):
  h('498b7710');j('488d3d','cmd.'+cmd);h('b9'+imm(len(cmd)+1)+' f3a6');nz('next.'+cmd)
  h('49833f'+('04' if cmd in ('receive',) else '03'));nz('bad');set(MODE,i);go('selected');L('next.'+cmd)
 go('bad');L('selected')
 for fd in range(3):h('bf'+imm(fd)+' be01000000 31d2');sc(72);neg()
 sc(107);put(UID)
 h('498b7718');call('fd.parse');put(ROOTFD);dcheck(ROOTFD,0o700)
 for src,dst in ((0,480),(8,488)):getq(ST+src);h('49898424'+imm(dst))
 h('49833f04');nz('select.tool');h('498b7720');call('fd.parse');put(OUTFD);get(ROOTFD);h('413b8424'+imm(OUTFD));z('bad');dcheck(OUTFD,0o700);getq(ST);h('493b8424'+imm(480));nz('out.distinct');getq(ST+8);h('493b8424'+imm(488));z('bad');L('out.distinct');edi(OUTFD);sc(81);zero()
 L('select.tool')
 for i,cmd in enumerate(COMMANDS):
  cmp(MODE,i);z('tool.'+cmd)
 go('bad')
 for cmd,(tool,args) in COMMANDS.items():
  path=TOOLS[tool];directory,name=path.split('/');_,n,m,d=files[path];assert m==0o755
  L('tool.'+cmd)
  edi(ROOTFD);j('488d35','dir.'+tool);h('ba00000b00 4531d2');sc(257);neg();put(DIR);dcheck(DIR,0o700)
  edi(DIR);j('488d35','file.'+tool);h('498d9424'+imm(PRE)+' 41ba00010000');sc(262);zero();owner(PRE);cmp(PRE+24,0o100755);nz('bad');h('4983bc24'+imm(PRE+16)+'01');nz('bad');getq(PRE+48);h('483d'+imm(n));nz('bad')
  edi(DIR);j('488d35','file.'+tool);h('ba00080a00 4531d2');sc(257);neg();put(FD);stat(FD);same(PRE,ST);mark('before-read')
  L('read.'+cmd);edi(FD);rsi(BUF);h('ba'+imm(n)+' 4531d2');sc(17);h('4883f8fc');z('read.'+cmd);h('483d'+imm(n));nz('bad');close(FD);close(DIR)
  rdi(BUF);h('be'+imm(n)+' 498d9424'+imm(DIGEST));call('sha');zero();rsi(DIGEST);j('488d3d','hash.'+tool);h('b920000000 f3a6');nz('bad')
  set(SIZE,n)
  for k,label in enumerate(['name.'+tool]+['arg.'+x for x in args]):
   j('488d05',label);h('49898424'+imm(ARGV+8*k))
  go('seal')
 L('seal');j('488d3d','mem');h('be13000000');sc(319);neg();put(EXE)
 edi(EXE);rsi(BUF);get(SIZE);h('89c2');call('write')
 edi(EXE);h('be40010000');sc(91);zero();edi(EXE);h('be09040000 ba3f000000');sc(72);zero();edi(EXE);h('be0a040000 31d2');sc(72);h('83f83f');nz('bad');mark('after-seal')
 cmp(EXE,3);z('exec');edi(EXE);h('be03000000 ba00000800');sc(292);h('4883f803');nz('bad')
 L('exec');h('bf04000000 beffffffff 31d2');sc(436);zero()
 h('bf03000000');j('488d35','null');h('498d9424'+imm(ARGV)+' 4d8d9424'+imm(ENV)+' 41b800100000');sc(322);go('bad')
 # Strict decimal, no leading zero; signed-int bounded descriptor >=3.
 L('fd.parse');h('803e30');z('bad');h('31c0')
 L('fd.digit');h('0fb60e 85c9');z('fd.end');h('83e930 83f909');j('0f87','bad');h('6bc00a');j('0f80','bad');h('01c8');j('0f80','bad');h('48ffc6');go('fd.digit')
 L('fd.end');h('83f803');j('0f82','bad');h('c3')
 L('write');h('4189ff 4989f5 4189d6');L('write.loop');h('4585f6');z('write.done');h('4489ff 4c89ee 4489f2');sc(1);h('4883f8fc');z('write.loop');h('4885c0');j('0f8e','bad');h('4901c5 4129c6');go('write.loop');L('write.done');h('c3')
 L('bad');h('bf01000000');sc(60);h('0f0b')
 L('sha');a.b.extend(sha_body)
 for tool,path in TOOLS.items():
  parent,name=path.split('/')
  for label,b in [('dir.'+tool,parent.encode()),('file.'+tool,name.encode()),('name.'+tool,name.encode()),('hash.'+tool,bytes.fromhex(files[path][3]))]:L(label);a.b.extend(b+b'\0')
 for cmd in COMMANDS:L('cmd.'+cmd);a.b.extend(cmd.encode()+b'\0')
 for arg in sorted({x for _,args in COMMANDS.values() for x in args}):L('arg.'+arg);a.b.extend(arg.encode()+b'\0')
 for label,b in [('mem',b'pz-dbes-host-tool'),('null',b'')]:L(label);a.b.extend(b+b'\0')
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'dbes-host-gate';b=layout(sys.argv[2] if len(sys.argv)>2 else None);p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())

