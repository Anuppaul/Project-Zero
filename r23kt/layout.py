"""Direct literal x86-64 instructions; external layout/relative fixups only."""
import importlib.util,struct,sys
from catalog import *
s=importlib.util.spec_from_file_location('_kh',ROOT/'r23kh/layout.py');KH=importlib.util.module_from_spec(s);s.loader.exec_module(KH)
I,imm=KH.Image,KH.imm
def layout(probe=None):
 assert probe in (None,'preflight','after-read','after-file','before-directory-recheck')
 dirs,files=catalog();a=I();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sysc(n):h('b8'+imm(n)+' 0f05')
 def zero():h('4885c0');nz('bad')
 def neg():h('4885c0');j('0f88','bad')
 DFD,FD,PATHFD,COUNT,MODE,SIZE,READLEN,IDX=range(0,32,4)
 ST,PRE,POST,DIRFDS,DIRST,DIGEST,DENTS,BUF=64,208,352,512,576,1664,4096,16384
 def put(o):h('41898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def edi(o):h('418bbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 def rdi(o):h('498dbc24'+imm(o))
 def set(o,n):h('41c78424'+imm(o)+imm(n))
 def cmp(o,n):h('4181bc24'+imm(o)+imm(n))
 def stat(fd,off):edi(fd);rsi(off);sysc(5);zero()
 def close(fd):edi(fd);sysc(3);zero()
 def openat(fd,label,how,out):
  edi(fd);j('488d35',label);j('488d15',how);h('41ba18000000');sysc(437);neg();put(out)
 def compare(aoff,boff,offsets=(0,8,16,24,48,88,96,104,112)):
  if offsets==(0,8,16,24,48,88,96,104,112):rsi(aoff);rdi(boff);call('compare.full')
  else:
   for off in offsets:getq(aoff+off);h('493b8424'+imm(boff+off));nz('bad')
 def mark(name):
  if probe==name:sysc(39);h('89c7 be13000000');sysc(62);zero()
 # Empty argument vector beyond argv0; exit 1 only for wrong arity, 2 rejection.
 h('48833c2401');nz('arity');h('4881ec00000100 4989e4 fc')
 # FD3 is explicit authority; no stdin/out/err requirement enforced by legacy, no output.
 h('bf03000000 be01000000 31d2');sysc(72);neg()
 h('bf04000000 beffffffff 31d2');sysc(436);zero()
 # Store authorized FD3 and reopen dot using exact openat2 policy.
 set(DFD,3);openat(DFD,'dot','dir.how',DIRFDS);stat(DIRFDS,PRE);cmp(PRE+24,0o40700);nz('bad')
 # Root identity check against supplied FD, then record directory metadata and counts.
 stat(DFD,ST);compare(PRE,ST,(0,8,24));close(DFD)
 for i,p in enumerate(dirs):
  if i:openat(DIRFDS+4*dirs.index(p.rpartition('/')[0]),'dir.'+str(i),'dir.how',DIRFDS+4*i)
  stat(DIRFDS+4*i,DIRST+144*i);cmp(DIRST+144*i+24,0o40700);nz('bad')
  count=sum(x.rpartition('/')[0]==p for x in dirs[1:])+sum(x.rpartition('/')[0]==p for x in files)
  get(DIRFDS+4*i);put(DFD);set(COUNT,count);call('count')
 # Table-driven file loop: parent index, size, mode, signed relative basename, digest.
 j('4c8d2d','table');set(IDX,len(files));L('file.loop')
 h('418b4500 418b8484'+imm(DIRFDS));put(DFD);h('418b4504');put(SIZE);h('418b4508');put(MODE)
 # r14 is fixed table-relative basename pointer; preserve table/filename across syscalls and SHA.
 h('4d63750c 4d01ee');call('read')
 rdi(BUF);get(SIZE);h('89c6 498d9424'+imm(DIGEST));call('sha');zero()
 rsi(DIGEST);h('498d7d10 b920000000 f3a6');nz('bad')
 close(FD);close(PATHFD);mark('after-file')
 h('4983c530 41ff8c24'+imm(IDX));nz('file.loop')
 mark('before-directory-recheck')
 # Retained directory identity and metadata; names re-opened with no-follow policy.
 for i,p in enumerate(dirs):
  stat(DIRFDS+4*i,ST);compare(DIRST+144*i,ST)
  if i:
   openat(DIRFDS+4*dirs.index(p.rpartition('/')[0]),'dir.'+str(i),'path.how',PATHFD);stat(PATHFD,ST);compare(DIRST+144*i,ST);close(PATHFD)
 h('31ff');go('exit');L('arity');h('bf01000000');go('exit');L('bad');h('bf02000000');L('exit');sysc(60);h('0f0b')
 # O_PATH initial preflight of known regular name; hold descriptor across read open.
 L('read');edi(DFD);h('4c89f6');j('488d15','path.how');h('41ba18000000');sysc(437);neg();put(PATHFD);stat(PATHFD,PRE)
 get(MODE);h('413b8424'+imm(PRE+24));nz('bad');h('4983bc24'+imm(PRE+16)+'01');nz('bad');get(SIZE);h('493b8424'+imm(PRE+48));nz('bad')
 mark('preflight')
 edi(DFD);h('4c89f6');j('488d15','read.how');h('41ba18000000');sysc(437);neg();put(FD);stat(FD,ST);compare(PRE,ST)
 set(READLEN,0)
 L('read.loop');get(READLEN);h('89c2');get(SIZE);h('29d0');z('eof');h('89c2');get(READLEN);h('498db404'+imm(BUF));edi(FD);sysc(0);h('4883f8fc');z('read.loop');h('4885c0');j('0f8e','bad');h('41018424'+imm(READLEN));go('read.loop')
 L('eof');edi(FD);rsi(BUF+32768);h('ba01000000');sysc(0);h('4883f8fc');z('eof');zero();mark('after-read')
 stat(FD,ST);compare(PRE,ST)
 # Re-observe current basename without opening devices; compare stable full metadata.
 edi(DFD);h('4c89f6');j('488d15','path.how');h('41ba18000000');sysc(437);neg();put(COUNT);stat(COUNT,POST);compare(PRE,POST);close(COUNT);h('c3')
 L('count');edi(DFD);rsi(DENTS);h('ba00200000');sysc(217);h('4883f8fc');z('count');neg();h('4885c0');z('count.end')
 h('4989c0');rsi(DENTS);h('4989f1');L('count.record');h('4983f818');j('0f82','bad');h('410fb74110 83f818');j('0f82','bad');h('4c39c0');j('0f87','bad')
 h('418079132e');nz('count.entry');h('4180791400');z('count.next');h('418079142e');nz('count.entry');h('4180791500');z('count.next')
 L('count.entry');cmp(COUNT,0);z('bad');h('41ff8c24'+imm(COUNT))
 L('count.next');h('4901c1 4929c0');nz('count.record');go('count')
 L('count.end');cmp(COUNT,0);nz('bad');h('c3')
 L('compare.full')
 for off in (0,8,16,24,48,88,96,104,112):
  h('488b46'+f'{off:02x}'+' 483b47'+f'{off:02x}');nz('bad')
 h('c3')
 L('sha');a.b.extend(sha_body());L('dot');a.b.extend(b'.\0')
 # open_how flags, mode, resolution: NO_XDEV|NO_MAGICLINKS|NO_SYMLINKS|BENEATH
 for name,flags in [('dir.how',0o2000000|0o200000|0o400000),('path.how',0o2000000|0o10000000|0o400000),('read.how',0o2000000|0o400000|0o4000|0o400)]:
  L(name);a.b.extend(struct.pack('<QQQ',flags,0,15))
 for i,p in enumerate(dirs[1:],1):L('dir.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0')
 L('table');names=b''.join(n.rpartition('/')[2].encode()+b'\0' for n in files)
 pos=0
 for i,(n,(b,m)) in enumerate(files.items()):
  a.b.extend(struct.pack('<IIIi32s',dirs.index(n.rpartition('/')[0]),len(b),0o100000|m,48*(len(files)-i)+pos,bytes.fromhex(sha(b))));pos+=len(n.rpartition('/')[2])+1
 a.b.extend(names)
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'verify-profile-fd';b=layout(sys.argv[2] if len(sys.argv)>2 else None);p.write_bytes(b);p.chmod(0o755);print(len(b),sha(b))
