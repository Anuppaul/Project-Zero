"""Literal x86-64 instructions, relative layout and exact pinned binary copies."""
import hashlib,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
PINS=[
 ('admit','r23e/admit-release',4272,'f91cd2b92d0b6cf1ba376b3bf81535c6724db70ff75d491f67c437371fbf8c19'),
 ('consume','r23e/consume-release',4272,'6bf872c58fd62894abcdc21662231bbf509c3cb5b6a3d3ffa20c3cf631261f34'),
 ('decode','r23ke/gunzip-native',3533,'973176f6f8220c64ee235e7bc2798eaaa2c3ddac255a5d0a703ab49a54c28069'),
 ('index','r23kf/ustar-native',12099,'bc297da865bae92bbe766f8331ed294e69354df4bc1f62e95a9bc0cd6845ed5c')]
def imm(n):return struct.pack('<I',n&0xffffffff).hex()
class Image:
 def __init__(self):self.b=bytearray();self.labels={};self.fixes=[]
 def h(self,s):self.b.extend(bytes.fromhex(s))
 def label(self,s):assert s not in self.labels;self.labels[s]=len(self.b)
 def rel(self,op,s):self.h(op);self.fixes.append((len(self.b),s));self.h('00000000')
 def finish(self):
  for p,s in self.fixes:struct.pack_into('<i',self.b,p,self.labels[s]-p-4)
  return bytes(self.b)
def layout(probe=None):
 assert probe in (None,"admit","consume","decode","index")
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);bad=lambda op='0f85':j(op,'bad');go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 PID,TIMER,EXE,IN,OUT,CHILD,PFD,SA,SB,SNAP,GZ,TAR,IDX=0,8,16,24,32,40,48,56,60,64,68,72,76
 ST,MSG,IOV,CMSG,BUF,ARGV,ENV,POLL,STATUS,ITS,OPT,OPTLEN=80,224,280,296,360,1400,1424,1432,1448,1456,1490,1494
 def syscall(n):h('b8'+imm(n)+' 0f05')
 def checkneg():h('4885c0');bad('0f88')
 def checkzero():h('4885c0');bad()
 def store(off):h('41898424'+imm(off))
 def get(off):h('418b8424'+imm(off))
 def edi(off):h('418bbc24'+imm(off))
 def esi(off):h('418bb424'+imm(off))
 def rsi(off):h('498db424'+imm(off))
 def rdi(off):h('498dbc24'+imm(off))
 def set32(off,n):h('41c78424'+imm(off)+imm(n))
 def set64(off,n):h('49c78424'+imm(off)+imm(n))
 def ptr(off,label):j('488d05',label);h('49898424'+imm(off))
 def ctxptr(off,target):h('498d8424'+imm(target)+' 49898424'+imm(off))
 def close(off):edi(off);syscall(3);checkzero()
 def fcntl(off,op,arg):edi(off);h('be'+imm(op)+' ba'+imm(arg));syscall(72)
 def fstat(off):edi(off);rsi(ST);syscall(5);checkzero()
 def size_mode(off,n):
  fstat(off)
  h('4981bc24'+imm(ST+48)+imm(n));bad()
  h('4181bc24'+imm(ST+24)+imm(0o100400));bad()
  h('4983bc24'+imm(ST+16)+'00');bad()
  fcntl(off,1034,0);h('83f83f');bad()
 def rewind(off):edi(off);h('31f6 31d2');syscall(8);checkzero()
 def mkdata(off,label):j('488d3d',label);h('be0b000000');syscall(319);checkneg();store(off)
 def seal(off,n):
  edi(off);h('be00010000');syscall(91);checkzero()
  fcntl(off,1033,63);checkzero();size_mode(off,n);rewind(off)
 def stage(label,n,inp,out,selector=False):
  if probe:set32(1500,int(label==probe))
  j('488d3d',label+'.name');j('488d35',label+'.blob');h('ba'+imm(n));call('execmem');store(EXE)
  if inp is None:set32(IN,0)
  else:get(inp);store(IN)
  get(out);store(OUT)
  if selector:ptr(ARGV+8,'one')
  else:set64(ARGV+8,0)
  call('run');close(EXE)
 def msginit(n,control):
  # zero 56-byte message and 64-byte ancillary area; explicit native ABI fields.
  rdi(MSG);h('31c0 b907000000 f348ab')
  rdi(CMSG);h('31c0 b908000000 f348ab')
  ctxptr(MSG+16,IOV);set64(MSG+24,1);ctxptr(MSG+32,CMSG);set64(MSG+40,control)
  ctxptr(IOV,BUF);set64(IOV+8,n)
 # Stack-only state zeroed. Require valid standard FDs; discard all inherited extra FDs.
 h('4881ec00080000 4989e4 fc 4c89e7 31c0 b900010000 f348ab')
 for fd in (0,1,2):h('bf'+imm(fd)+' be01000000 31d2');syscall(72);checkneg()
 h('bf03000000 beffffffff 31d2');syscall(436);checkzero()
 # Output is a connected Unix SOCK_SEQPACKET socket (SO_DOMAIN and SO_TYPE).
 for opt,want in ((39,1),(3,5)):
  set32(OPTLEN,4);h('bf01000000 be01000000 ba'+imm(opt));h('4d8d9424'+imm(OPT)+' 4d8d8424'+imm(OPTLEN));syscall(55);checkzero()
  h('4183bc24'+imm(OPT)+' '+f'{want:02x}');bad()
 syscall(39);store(PID)
 # One monotonic timer, no reset, ten seconds. Sticky completion checked during child waits and before handoff.
 h('bf01000000 be00080800');syscall(283);checkneg();store(TIMER)
 set64(ITS+16,10)
 edi(TIMER);h('31f6 498d9424'+imm(ITS)+' 4531d2');syscall(286);checkzero()
 ptr(ARGV,'arg0');set64(ARGV+16,0)
 # Private socket, child admission result via one SCM_RIGHTS packet.
 h('bf01000000 be05000800 31d2 4d8d9424'+imm(SA));syscall(53);checkzero()
 stage('admit',4272,None,SB);close(SB)
 msginit(2,64)
 L('recv');edi(SA);rsi(MSG);h('ba40000040');syscall(47);h('4883f8fc');z('recv');h('4883f801');bad()
 h('4180bc24'+imm(BUF)+'5a');bad()
 h('4983bc24'+imm(MSG+40)+'18');bad()
 h('418bbc24'+imm(MSG+48)+' 81e7ffffffbf');bad() # AND sets ZF; only CMSG_CLOEXEC permitted
 h('4983bc24'+imm(CMSG)+'14');bad()
 h('4183bc24'+imm(CMSG+8)+'01');bad()
 h('4183bc24'+imm(CMSG+12)+'01');bad()
 get(CMSG+16);h('85c0');bad('0f88');store(SNAP)
 fcntl(SNAP,1,0);h('83f801');bad()
 # EOF and no second packet/ancillary data.
 msginit(2,64)
 L('recv.eof');edi(SA);rsi(MSG);h('ba40000040');syscall(47);h('4883f8fc');z('recv.eof');checkzero()
 h('4983bc24'+imm(MSG+40)+'00');bad()
 h('418bbc24'+imm(MSG+48)+' 81e7ffffffbf');bad()
 close(SA);size_mode(SNAP,59326);rewind(SNAP)
 # Consume exact signed archive index 1, seal compressed bytes before decoding.
 mkdata(GZ,'gzip.name');stage('consume',4272,SNAP,GZ,True);seal(GZ,41012);close(SNAP)
 mkdata(TAR,'tar.name');stage('decode',3533,GZ,TAR);seal(TAR,194560);close(GZ)
 mkdata(IDX,'receipt.name');stage('index',12099,TAR,IDX);seal(IDX,1040);rewind(TAR)
 # Exact index comparison to independent pinned receipt; exact sealed TAR is transferred.
 edi(IDX);rsi(BUF);h('ba10040000 4531d2');syscall(17);h('483d10040000');bad()
 rdi(BUF);j('488d35','expected');h('b910040000 f3a6');bad();close(IDX)
 # Final deadline check, nonblocking atomic sendmsg, MSG_NOSIGNAL.
 edi(TIMER);h('498dbc24'+imm(POLL));get(TIMER);store(POLL);set32(POLL+4,1)
 L('deadline');rdi(POLL);h('be01000000 31d2');syscall(7);h('4883f8fc');z('deadline');checkzero()
 # msginit zeroes only metadata, does not change buffer; exact index remains.
 msginit(1040,24);set64(CMSG,20);set32(CMSG+8,1);set32(CMSG+12,1);get(TAR);store(CMSG+16)
 L('send');h('bf01000000');rsi(MSG);h('ba40400000');syscall(46);h('4883f8fc');z('send')
 h('483d10040000');bad();h('31ff');go('exit')
 L('bad');h('bf01000000');L('exit');syscall(60);h('0f0b')
 # execmem(name, bytes, len): create executable memfd, write all, chmod, full seal, exact length.
 L('execmem');h('4989f5 4189d6 be13000000');syscall(319);checkneg();h('4189c7')
 L('execwrite');h('4585f6');z('execseal');h('4489ff 4c89ee 4489f2');syscall(1);h('4883f8fc');z('execwrite')
 h('4885c0');bad('0f8e');h('4901c5 4129c6');go('execwrite')
 L('execseal');h('4489ff be40010000');syscall(91);checkzero()
 h('4489ff be09040000 ba3f000000');syscall(72);checkzero()
 h('4489ff be0a040000 31d2');syscall(72);h('83f83f');bad();h('4489f8 c3')
 # run(): fork, child death signal/parent identity, dup2, execveat with empty env.
 L('run');syscall(57);checkneg();z('child');store(CHILD)
 edi(CHILD);h('31f6');syscall(434);h('4885c0');j('0f88','killchild');store(PFD)
 get(TIMER);store(POLL);set32(POLL+4,1);get(PFD);store(POLL+8);set32(POLL+12,1)
 L('poll');rdi(POLL);h('be02000000 baffffffff');syscall(7);h('4883f8fc');z('poll')
 h('4885c0');j('0f8e','killchild')
 h('664183bc24'+imm(POLL+6)+'00');nz('killchild')
 h('6641f78424'+imm(POLL+14)+'0100');z('killchild')
 L('wait');edi(CHILD);rsi(STATUS);h('31d2 4531d2');syscall(61);h('4883f8fc');z('wait')
 h('413b8424'+imm(CHILD));bad();close(PFD)
 h('4183bc24'+imm(STATUS)+'00');bad();h('c3')
 L('killchild');edi(CHILD);h('be09000000');syscall(62)
 L('reap');edi(CHILD);rsi(STATUS);h('31d2 4531d2');syscall(61);h('4883f8fc');z('reap');go('bad')
 L('child');h('bf01000000 be09000000 31d2 4531d2 4531c0');syscall(157);checkzero()
 syscall(110);h('413b8424'+imm(PID));bad()
 edi(IN);h('31f6');syscall(33);checkzero()
 edi(OUT);h('be01000000');syscall(33);h('4883f801');bad()
 if probe:
  h('4183bc24'+imm(1500)+'01');nz('probe.resume')
  syscall(39);h('89c7 be13000000');syscall(62);checkzero()
  L('probe.resume')
 edi(EXE);j('488d35','empty');h('498d9424'+imm(ARGV)+' 4d8d9424'+imm(ENV)+' 41b800100000');syscall(322);go('bad')
 for label,path,n,digest in PINS:
  b=(ROOT/path).read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==digest
  L(label+'.name');a.b.extend(('pz-kg-'+label+'\0').encode());L(label+'.blob');a.b.extend(b)
 for label,value in [('gzip.name','pz-kg-gzip'),('tar.name','pz-kg-tar'),('receipt.name','pz-kg-receipt'),('arg0','pz-component'),('one','1'),('empty','')]:
  L(label);a.b.extend(value.encode()+b'\0')
 receipt=(ROOT/'r23kf/run/index.tsv').read_bytes();assert len(receipt)==1040 and hashlib.sha256(receipt).hexdigest()=='7c8764e7e81a32db5b50f307e78013e2b853a702e40d58dbb3d1d8d0c67bb06f'
 L('expected');a.b.extend(receipt)
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'admit-index-native';b=layout(sys.argv[2] if len(sys.argv)>2 else None);p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
