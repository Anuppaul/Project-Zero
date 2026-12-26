"""External literal layout for exact native read-only tree admission.
Directory enumeration/read checks adapted from earlier R28-B design.
No compiler/assembler; SHA body is the exact catalog component.
"""
import hashlib,json,struct,sys
from pathlib import Path
from verify_release import sha,validate
R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r24a'))
from byte_layout import Image,imm,elf
def layout():
 meta=json.loads((R/'dist/release.json').read_text());raw=(R/'dist'/meta['archive']).read_bytes()
 files,ds,_=validate(raw,meta['archive_sha256'],meta['manifest_sha256'])
 dirs=['']+sorted(ds,key=lambda n:(n.count('/'),n));fm=sorted(files)
 cat=files['sdk/catalogs/catalog.pzc'][0];n=struct.unpack_from('<I',cat,12)[0]
 body=cat[24+56*n:24+56*n+965];assert sha(body)=='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000'
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 def zero():h('4885c0');nz('bad')
 def neg():h('4885c0');j('0f88','bad')
 UID,DFD,FD,COUNT,SIZE,FMODE=range(0,24,4)
 DIRFDS,SIG,ST,PRE,DIGEST,DENTS,BUF=64,896,1024,1168,1312,4096,16384
 assert DIRFDS+4*len(dirs)<SIG and max(len(v[0]) for v in files.values())<=1048576
 def put(o):h('41898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def edi(o):h('418bbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 def rdi(o):h('498dbc24'+imm(o))
 def set(o,n):h('41c78424'+imm(o)+imm(n))
 def cmp(o,n):h('4181bc24'+imm(o)+imm(n))
 def stat(fd,off=ST):edi(fd);rsi(off);sc(5);zero()
 def own(off=ST):get(UID);h('413b8424'+imm(off+28));nz('bad')
 def checkdir(fd,mode):stat(fd);own();cmp(ST+24,0o40000|mode);nz('bad')
 def same():
  for off in (0,8,16,24,48):getq(PRE+off);h('493b8424'+imm(ST+off));nz('bad')
 # argc=1, FD3 root supplied by caller, fresh description and shared lock.
 h('4989e7 4881ec00001200 4989e4 fc 4c89e7 31c0 b980000000 f348ab')
 h('49833f01');nz('bad')
 for fd in range(4):h('bf'+imm(fd)+' be01000000 31d2');sc(72);neg()
 h('bf04000000 beffffffff 31d2');sc(436);zero();sc(107);put(UID)
 # Ignore SIGPIPE, report failure on write rather than a signal.
 h('49c78424'+imm(SIG)+imm(1)+' bf0d000000');rsi(SIG);h('31d2 41ba08000000');sc(13);zero()
 h('bf03000000');j('488d35','dot');h('ba00000b00 4531d2');sc(257);neg();put(DIRFDS);checkdir(DIRFDS,0o700)
 edi(DIRFDS);h('be05000000');sc(73);zero()
 for i,p in enumerate(dirs[1:],1):
  edi(DIRFDS+4*dirs.index(p.rpartition('/')[0]));j('488d35',f'dir.{i}');h('ba00000b00 4531d2');sc(257);neg();put(DIRFDS+4*i);checkdir(DIRFDS+4*i,ds[p])
 # Count every directory entry; name-specific opens plus exact count refuse extras.
 for i,p in enumerate(dirs):
  count=sum(x.rpartition('/')[0]==p for x in dirs[1:])+sum(x.rpartition('/')[0]==p for x in fm)
  get(DIRFDS+4*i);put(DFD);set(COUNT,count);call('count')
 for i,p in enumerate(fm):
  b,m=files[p];get(DIRFDS+4*dirs.index(p.rpartition('/')[0]));put(DFD);set(FMODE,0o100000|m);set(SIZE,len(b))
  j('4c8d2d',f'file.{i}');call('read')
  rdi(BUF);get(SIZE);h('89c6 498d9424'+imm(DIGEST));call('sha');zero()
  rsi(DIGEST);j('488d3d',f'hash.{i}');h('b920000000 f3a6');nz('bad')
  stat(FD);same();edi(FD);sc(3);zero()
 ack=('VERIFIED '+meta['manifest_sha256']+'\n').encode()
 j('4c8d2d','ack');h('41be'+imm(len(ack))+' bf01000000');call('write');h('31ff');go('exit')
 L('read');edi(DFD);h('4c89ee 498d9424'+imm(PRE)+' 41ba00010000');sc(262);zero();own(PRE)
 get(FMODE);h('413b8424'+imm(PRE+24));nz('bad');h('4983bc24'+imm(PRE+16)+'01');nz('bad');get(SIZE);h('493b8424'+imm(PRE+48));nz('bad')
 edi(DFD);h('4c89ee ba00080a00 4531d2');sc(257);neg();put(FD);stat(FD);same()
 L('pread');edi(FD);rsi(BUF);get(SIZE);h('89c2 4531d2');sc(17);h('4883f8fc');z('pread');h('413b8424'+imm(SIZE));nz('bad');h('c3')
 L('count');edi(DFD);rsi(DENTS);h('ba00200000');sc(217);h('4883f8fc');z('count');neg();h('4885c0');z('count.end')
 h('4989c0');rsi(DENTS);h('4989f1')
 L('count.record');h('4983f818');j('0f82','bad');h('410fb74110 83f818');j('0f82','bad');h('4c39c0');j('0f87','bad')
 h('418079132e');nz('count.entry');h('4180791400');z('count.next');h('418079142e');nz('count.entry');h('4180791500');z('count.next')
 L('count.entry');cmp(COUNT,0);z('bad');h('41ff8c24'+imm(COUNT))
 L('count.next');h('4901c1 4929c0');nz('count.record');go('count')
 L('count.end');cmp(COUNT,0);nz('bad');h('c3')
 L('write');h('4189ff');L('write.loop');h('4585f6');z('write.done');h('4489ff 4c89ee 4489f2');sc(1);h('4883f8fc');z('write.loop');h('4885c0');j('0f8e','bad');h('4901c5 4129c6');go('write.loop')
 L('write.done');h('c3')
 L('bad');h('bf01000000');L('exit');sc(60);h('0f0b')
 L('dot');a.b.extend(b'.\0');L('ack');a.b.extend(ack)
 for i,p in enumerate(dirs[1:],1):L(f'dir.{i}');a.b.extend(p.rpartition('/')[2].encode()+b'\0')
 for i,p in enumerate(fm):L(f'file.{i}');a.b.extend(p.rpartition('/')[2].encode()+b'\0');L(f'hash.{i}');a.b.extend(hashlib.sha256(files[p][0]).digest())
 L('sha');a.b.extend(body)
 return elf(a.finish())
if __name__=='__main__':
 p=Path(sys.argv[1]) if len(sys.argv)>1 else R/'dbes-verify-tree';b=layout();p.write_bytes(b);p.chmod(0o755);print(len(b),sha(b))
