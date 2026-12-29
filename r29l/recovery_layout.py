"""Native inventory and guarded retained-directory transfer; literal machine bytes."""
import hashlib,importlib.util,struct,sys
from catalog import ROOT,catalog
import pathlib
sys.path.insert(0,str(ROOT/'r24a'))
from byte_layout import Image as I,imm
def layout(version):
 NAMES,dirs,dm,files,sha_bytes=catalog(version);MAGIC=b'PZDBI01\0'
 a=I();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sysc(n):h('b8'+imm(n)+' 0f05')
 def zero(label='bad'):h('4885c0');nz(label)
 def neg(label='bad'):h('4885c0');j('0f88',label)
 UID,PARENT,MODE,INDEX,DFD,FD,COUNT,SIZE,FMODE,SRC,DST,READLEN,SYNC=range(0,52,4)
 ST,PRE,ROOTST,DIRFDS,DIGEST,MASK,SAVED,PNAME,TOKEN,REPORT,DENTS,BUF=64,208,352,512,1024,1056,1072,1080,1088,1152,4096,16384
 assert DIRFDS+4*len(dirs)<=DIGEST and BUF+max(x[1] for x in files.values())<0x80000
 def put(o):h('41898424'+imm(o))
 def putq(o):h('49898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def edi(o):h('418bbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 def rdi(o):h('498dbc24'+imm(o))
 def set(o,n):h('41c78424'+imm(o)+imm(n))
 def cmp(o,n):h('4181bc24'+imm(o)+imm(n))
 def own(off,label):get(UID);h('413b8424'+imm(off+28));nz(label)
 def stat(fd,off=ST,label='bad'):edi(fd);rsi(off);sysc(5);zero(label)
 def dircheck(fd,off=ST,label='bad',mode=0o700):stat(fd,off,label);own(off,label);cmp(off+24,0o40000|mode);nz(label)
 def opendir(fd,label,out,err='bad',mode=0o700):
  edi(fd);j('488d35',label);h('ba00000b00 4531d2');sysc(257);neg(err);put(out);dircheck(out,label=err,mode=mode)
 def recptr():get(INDEX);h('c1e005 498d9c04'+imm(REPORT+8))
 def nameptr(index):get(index);j('488d35','names');h('48630486 4801c6') # table-relative name offset
 def lookup(index,off):edi(PARENT);nameptr(index);h('498d9424'+imm(off)+' 41ba00010000');sysc(262)
 def record(i):return REPORT+8+i*32
 def compare_record(index,off):
  get(index);h('c1e005 498d9c04'+imm(REPORT+8))
  for ro,st in ((8,0),(16,8),(24,24)):
   getq(off+st);h('483b43'+f'{ro:02x}');nz('bad')
 # exact argc and selector, no paths; mode 1..3 retain, 4..6 restore
 h('4989e7 4881ec00000800 4989e4 fc 4c89e7 31c0 b900020000 f348ab');h('49833f02');nz('bad')
 cmds=['inventory','retain','restore','sync-published','sync-retained']
 for i,cmd in enumerate(cmds):
  h('498b7710');j('488d3d','arg.'+cmd);h('b9'+imm(len(cmd)+1)+' f3a6');nz('next.'+cmd);set(MODE,i);go('authority');L('next.'+cmd)
 go('bad');L('authority')
 for fd in range(4):h('bf'+imm(fd)+' be01000000 31d2');sysc(72);neg()
 h('bf04000000 beffffffff 31d2');sysc(436);zero();sysc(107);put(UID)
 h('bf03000000');j('488d35','dot');h('ba00000b00 4531d2');sysc(257);h('4883f804');nz('bad');put(PARENT);dircheck(PARENT)
 edi(PARENT);h('be06000000');sysc(73);zero()
 h('49c78424'+imm(MASK)+imm(0x1000)+' 31ff');rsi(MASK);h('31d2 41ba08000000');sysc(14);zero()
 j('488d35','magic');h('488b06');putq(REPORT)
 # inventory always scans fixed records; no data provided by names elsewhere in parent.
 L('scan');lookup(INDEX,ROOTST);h('4883f8fe');z('scan.next');zero()
 recptr()
 for ro,st in ((8,0),(16,8),(24,24)):
  getq(ROOTST+st);h('488943'+f'{ro:02x}')
 h('c70303000000');get(UID);h('413b8424'+imm(ROOTST+28));nz('scan.next');cmp(ROOTST+24,0o40700);nz('scan.next')
 h('c70302000000');edi(PARENT);nameptr(INDEX);h('ba00000b00 4531d2');sysc(257);neg('scan.close');put(DIRFDS);dircheck(DIRFDS,label='scan.close');edi(DIRFDS);h('be05000000');sysc(73);zero('scan.close')
 for off in (0,8,24):getq(ROOTST+off);h('493b8424'+imm(ST+off));nz('scan.close')
 # verify may fail anywhere; restore stack to caller checkpoint and close only temporary descriptors.
 h('4989a424'+imm(SAVED));call('verify');recptr();h('c70301000000');go('scan.close')
 L('unverified');cmp(INDEX,3);z('bad');h('498ba424'+imm(SAVED))
 L('scan.close');h('bf05000000 beffffffff 31d2');sysc(436);zero()
 L('scan.next');h('41ff8424'+imm(INDEX));cmp(INDEX,3);nz('scan')
 cmp(MODE,0);nz('mutation');h('4d8dac24'+imm(REPORT)+' 41be'+imm(104));go('emit')
 L('mutation')
 cmp(MODE,3);z('sync.published');cmp(MODE,4);z('sync.retained')
 # All unsafe roots block mutation, any final blocks mutation. Require source/target specific states.
 for i in (0,2):cmp(record(i),3);z('bad')
 cmp(record(1),0);nz('bad')
 cmp(MODE,1);nz('restore');set(DST,2);set(SRC,0);cmp(record(0),0);z('bad');go('eligible')
 L('restore');set(SRC,2);set(DST,0);cmp(record(2),1);nz('bad')
 L('eligible');get(DST);h('c1e005 498d9c04'+imm(REPORT+8)+' 833b00');nz('bad')
 # Guard token exact raw dev+ino, little endian; 17th byte rejects.
 L('token.read');get(READLEN);h('498db404'+imm(TOKEN)+' ba11000000 29c2 31ff 31c0 0f05 4883f8fc');z('token.read');h('4885c0');neg();z('token.end');h('41018424'+imm(READLEN));cmp(READLEN,16);j('0f87','bad');go('token.read')
 L('token.end');cmp(READLEN,16);nz('bad');get(SRC);h('c1e005 498d9c04'+imm(REPORT+8))
 for off in (0,8):getq(TOKEN+off);h('483b43'+f'{8+off:02x}');nz('bad')
 # Reopen selected root and compare identity to inventory; target/final absence rechecked.
 edi(PARENT);nameptr(SRC);h('ba00000b00 4531d2');sysc(257);neg();put(DIRFDS);dircheck(DIRFDS);compare_record(SRC,ST);edi(DIRFDS);h('be06000000');sysc(73);zero()
 # Exact restore checked again with held root; any failure refuses.
 cmp(MODE,1);z('move.check');h('4989a424'+imm(SAVED));call('verify')
 L('move.check');lookup(SRC,ST);zero();compare_record(SRC,ST);lookup(DST,ST);h('4883f8fe');nz('bad')
 # Final fixed name must still not exist.
 set(INDEX,1);lookup(INDEX,ST);h('4883f8fe');nz('bad')
 edi(PARENT);nameptr(SRC);h('4989b424'+imm(PNAME));nameptr(DST);h('4989f2 498bb424'+imm(PNAME));get(PARENT);h('89c2 41b801000000');sysc(316);zero()
 lookup(DST,ST);zero();compare_record(SRC,ST)
 edi(PARENT);sysc(74);zero()
 for i,cmd in enumerate(cmds[1:3],1):
  cmp(MODE,i);nz('ack.next.'+cmd);j('4c8d2d','ack.'+cmd);h('41be'+imm(len('RETAINED\n' if i==1 else 'RESTORED\n')));go('emit');L('ack.next.'+cmd)
 go('bad')
 # Exact published tree: reopen and synchronize every file and directory
 # in reverse depth order, then synchronize parent without rename.
 L('sync.published');cmp(record(0),0);nz('bad');cmp(record(1),1);nz('bad');set(SRC,1);go('sync.open')
 # Retained residue may be incomplete. Only the directory and its parent
 # are synchronized; its contents are not claimed exact or recursively synced.
 L('sync.retained');cmp(record(0),0);nz('bad');cmp(record(1),0);nz('bad');cmp(record(2),0);z('bad');cmp(record(2),3);z('bad');set(SRC,2)
 L('sync.open');edi(PARENT);nameptr(SRC);h('ba00000b00 4531d2');sysc(257);neg();put(DIRFDS);dircheck(DIRFDS);compare_record(SRC,ST);edi(DIRFDS);h('be06000000');sysc(73);zero()
 cmp(MODE,3);nz('sync.residue');set(SYNC,1);h('4989a424'+imm(SAVED));call('verify');go('sync.parent')
 L('sync.residue');edi(DIRFDS);sysc(74);zero()
 L('sync.parent');lookup(SRC,ST);zero();compare_record(SRC,ST);set(INDEX,0);lookup(INDEX,ST);h('4883f8fe');nz('bad')
 cmp(MODE,4);nz('sync.final');set(INDEX,1);lookup(INDEX,ST);h('4883f8fe');nz('bad')
 L('sync.final');edi(PARENT);sysc(74);zero();j('4c8d2d','ack.sync');h('41be'+imm(7));go('emit')
 L('emit');h('4585f6');z('success');h('bf01000000 4c89ee 4489f2');sysc(1);h('4883f8fc');z('emit');h('4885c0');j('0f8e','bad');h('4901c5 4129c6');go('emit')
 L('success');h('31ff');go('exit');L('bad');h('bf01000000');L('exit');sysc(60);h('0f0b')
 # Frozen exact verifier, no installed code execution. Fail via common stack recovery.
 L('verify')
 for i,p in enumerate(dirs):
  if i:
   opendir(DIRFDS+4*dirs.index(p.rpartition('/')[0]),'dir.'+str(i),DIRFDS+4*i,'unverified',mode=dm[p])
  count=sum(x.rpartition('/')[0]==p for x in dirs[1:])+sum(x.rpartition('/')[0]==p for x in files)
  get(DIRFDS+4*i);put(DFD);set(COUNT,count);call('count')
 for i,(p,(_,n,m,d)) in enumerate(files.items()):
  get(DIRFDS+4*dirs.index(p.rpartition('/')[0]));put(DFD);set(FMODE,0o100000|m);set(SIZE,n)
  j('4c8d2d','file.'+str(i));call('read')
  rdi(BUF);get(SIZE);h('89c6 498d9424'+imm(DIGEST));call('sha');zero('unverified')
  rsi(DIGEST);j('488d3d','hash.'+str(i));h('b920000000 f3a6');nz('unverified');stat(FD,label='unverified');call('same.file')
  cmp(SYNC,0);z('nosync.'+str(i));edi(FD);sysc(74);zero('unverified');stat(FD,label='unverified');call('same.file');L('nosync.'+str(i))
  edi(FD);sysc(3);zero('unverified')
 cmp(SYNC,0);z('verify.done')
 for i in reversed(range(len(dirs))):edi(DIRFDS+4*i);sysc(74);zero('unverified')
 L('verify.done');h('c3')
 L('read');edi(DFD);h('4c89ee 498d9424'+imm(PRE)+' 41ba00010000');sysc(262);zero('unverified');own(PRE,'unverified')
 get(FMODE);h('413b8424'+imm(PRE+24));nz('unverified');h('4983bc24'+imm(PRE+16)+'01');nz('unverified');get(SIZE);h('493b8424'+imm(PRE+48));nz('unverified')
 edi(DFD);h('4c89ee ba00080a00 4531d2');sysc(257);neg('unverified');put(FD);stat(FD,label='unverified')
 call('same.file')
 L('pread');edi(FD);rsi(BUF);get(SIZE);h('89c2 4531d2');sysc(17);h('4883f8fc');z('pread');h('413b8424'+imm(SIZE));nz('unverified');h('c3')
 L('same.file')
 for off in (0,8,16,24,48,88,96,104,112):getq(PRE+off);h('493b8424'+imm(ST+off));nz('unverified')
 h('c3')
 L('count');edi(DFD);rsi(DENTS);h('ba00200000');sysc(217);h('4883f8fc');z('count');neg('unverified');h('4885c0');z('count.end')
 h('4989c0');rsi(DENTS);h('4989f1');L('count.record');h('4983f818');j('0f82','unverified');h('410fb74110 83f818');j('0f82','unverified');h('4c39c0');j('0f87','unverified')
 h('418079132e');nz('count.entry');h('4180791400');z('count.next');h('418079142e');nz('count.entry');h('4180791500');z('count.next')
 L('count.entry');cmp(COUNT,0);z('unverified');h('41ff8c24'+imm(COUNT))
 L('count.next');h('4901c1 4929c0');nz('count.record');go('count')
 L('count.end');cmp(COUNT,0);nz('unverified');h('c3')
 L('sha');a.b.extend(sha_bytes);L('magic');a.b.extend(MAGIC);L('dot');a.b.extend(b'.\0')
 L('names')
 # relative offsets from table base; each fixed entry encoded with a 32-bit offset
 offset=4*len(NAMES)
 for n in NAMES:a.b.extend(struct.pack('<I',offset));offset+=len(n)+1
 for n in NAMES:a.b.extend(n.encode()+b'\0')
 for cmd in cmds:L('arg.'+cmd);a.b.extend(cmd.encode()+b'\0')
 for i,cmd in enumerate(cmds[1:3],1):L('ack.'+cmd);a.b.extend(('RETAINED\n' if i==1 else 'RESTORED\n').encode())
 L('ack.sync');a.b.extend(b'SYNCED\n')
 for i,p in enumerate(dirs[1:],1):L('dir.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0')
 for i,(p,(_,n,m,d)) in enumerate(files.items()):L('file.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0');L('hash.'+str(i));a.b.extend(bytes.fromhex(d))
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[2]);b=layout(int(sys.argv[1]));p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
