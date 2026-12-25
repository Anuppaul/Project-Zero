"""Native installed-kit verifier: literal x86-64 bytes and pinned SHA-256 function."""
import hashlib,pathlib,struct,sys
from catalog import R,ROOT,KO,catalog,directories,sha,sha_body
I,imm=KO.I,KO.imm
def layout(files=None,self_size=0):
 if files is None:
  files=catalog();probe=layout(files,0);return layout(files,len(probe))
 data={**files,'bin/verify-kit':(None,0o755,'self, external archive pin')}
 dirs=directories(data);assert len(dirs)<32
 a=I();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sysc(n):h('b8'+imm(n)+' 0f05')
 def zero():h('4885c0');nz('bad')
 def neg():h('4885c0');j('0f88','bad')
 UID,DFD,FD,COUNT,MODE,SIZE=0,4,8,12,16,20
 ST,PRE,DIRFDS,DIGEST,MASK,DENTS,BUF=64,208,384,512,544,4096,16384
 def put(o):h('41898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def edi(o):h('418bbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def set(o,n):h('41c78424'+imm(o)+imm(n))
 def cmp(o,n):h('4181bc24'+imm(o)+imm(n))
 def stat(fd,off=ST):edi(fd);rsi(off);sysc(5);zero()
 def own(off):get(UID);h('413b8424'+imm(off+28));nz('bad')
 def opendir(fd,label,out):
  if fd==3:h('bf03000000')
  else:edi(fd)
  j('488d35',label);h('ba00000b00 4531d2');sysc(257);neg();put(out);stat(out);own(ST);cmp(ST+24,0o40700);nz('bad')
 h('48833c2401');nz('bad');h('4881ec00000800 4989e4 fc')
 for fd in range(4):h('bf'+imm(fd)+' be01000000 31d2');sysc(72);neg()
 h('bf04000000 beffffffff 31d2');sysc(436);zero();sysc(107);put(UID)
 h('49c78424'+imm(MASK)+imm(0x1000)+' 31ff');rsi(MASK);h('31d2 41ba08000000');sysc(14);zero()
 for i,p in enumerate(dirs):
  # Root "." reopened from explicit authority; all descendants from pinned parent FD.
  pp,_,base=p.rpartition('/');opendir(3 if not i else DIRFDS+4*dirs.index(pp),'dir.'+str(i),DIRFDS+4*i)
  if i==0:edi(DIRFDS);h('be05000000');sysc(73);zero()
  count=sum(x.rpartition('/')[0]==p for x in dirs[1:])+sum(x.rpartition('/')[0]==p for x in data)
  get(DIRFDS+4*i);put(DFD);set(COUNT,count);call('count')
 for i,(p,(b,m,_)) in enumerate(sorted(data.items())):
  n=self_size if b is None else len(b);assert n<500000
  get(DIRFDS+4*dirs.index(p.rpartition('/')[0]));put(DFD);set(MODE,0o100000|m);set(SIZE,n)
  j('4c8d2d','file.'+str(i));call('read')
  if b is not None:
   h('498dbc24'+imm(BUF));get(SIZE);h('89c6 498d9424'+imm(DIGEST));call('sha');zero()
   rsi(DIGEST);j('488d3d','hash.'+str(i));h('b920000000 f3a6');nz('bad')
  edi(FD);sysc(3);zero()
 j('4c8d2d','ack');h('41be'+imm(len(b'VERIFIED_KIT 1.0.0\n')))
 L('emit');h('4585f6');z('success');h('bf01000000 4c89ee 4489f2');sysc(1);h('4883f8fc');z('emit');h('4885c0');j('0f8e','bad');h('4901c5 4129c6');go('emit')
 L('success');h('31ff');go('exit');L('bad');h('bf01000000');L('exit');sysc(60);h('0f0b')
 # Metadata before and after no-follow nonblocking open; exact bounded regular file.
 L('read');edi(DFD);h('4c89ee 498d9424'+imm(PRE)+' 41ba00010000');sysc(262);zero();own(PRE)
 get(MODE);h('413b8424'+imm(PRE+24));nz('bad');h('4983bc24'+imm(PRE+16)+'01');nz('bad');get(SIZE);h('493b8424'+imm(PRE+48));nz('bad')
 edi(DFD);h('4c89ee ba00080a00 4531d2');sysc(257);neg();put(FD);stat(FD);own(ST)
 for off in (0,8,16,24,48):getq(PRE+off);h('493b8424'+imm(ST+off));nz('bad')
 # All file bytes, including self (size/metadata only for self; hash excluded to avoid cyclic trust).
 L('pread');edi(FD);rsi(BUF);get(SIZE);h('89c2 4531d2');sysc(17);h('4883f8fc');z('pread');h('413b8424'+imm(SIZE));nz('bad');h('c3')
 # Exact number of non-dot directory records; no unsafe names traversed.
 L('count');edi(DFD);rsi(DENTS);h('ba00200000');sysc(217);h('4883f8fc');z('count');neg();h('4885c0');z('count.end')
 h('4989c0');rsi(DENTS);h('4989f1');L('count.record');h('4983f818');j('0f82','bad');h('410fb74110 83f818');j('0f82','bad');h('4c39c0');j('0f87','bad')
 h('418079132e');nz('count.entry');h('4180791400');z('count.next');h('418079142e');nz('count.entry');h('4180791500');z('count.next')
 L('count.entry');cmp(COUNT,0);z('bad');h('41ff8c24'+imm(COUNT))
 L('count.next');h('4901c1 4929c0');nz('count.record');go('count')
 L('count.end');cmp(COUNT,0);nz('bad');h('c3')
 L('sha');a.b.extend(sha_body());L('ack');a.b.extend(b'VERIFIED_KIT 1.0.0\n')
 for i,p in enumerate(dirs):L('dir.'+str(i));a.b.extend((p.rpartition('/')[2] if i else '.').encode()+b'\0')
 for i,(p,(b,m,_)) in enumerate(sorted(data.items())):
  L('file.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0')
  if b is not None:L('hash.'+str(i));a.b.extend(bytes.fromhex(sha(b)))
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'verify-kit';b=layout();p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
