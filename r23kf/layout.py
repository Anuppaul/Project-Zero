"""External literal-byte layout; exact catalog-derived constants, existing native SHA."""
import hashlib,json,pathlib,struct,sys,tarfile
R=pathlib.Path(__file__).resolve().parent
ROOT=R.parent
def imm(n):return struct.pack('<I',n).hex()
class Image:
 def __init__(self):self.b=bytearray();self.labels={};self.fixes=[]
 def h(self,s):self.b.extend(bytes.fromhex(s))
 def label(self,s):assert s not in self.labels;self.labels[s]=len(self.b)
 def rel(self,op,s):self.h(op);self.fixes.append((len(self.b),s));self.h('00000000')
 def finish(self):
  for p,s in self.fixes:struct.pack_into('<i',self.b,p,self.labels[s]-p-4)
  return bytes(self.b)
def constants():
 raw=(ROOT/'r23a/profile.json').read_bytes()
 assert (len(raw),hashlib.sha256(raw).hexdigest())==(10116,'313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f')
 doc=json.loads(raw);entries=doc['entries']+[dict(path='profile.json',size=len(raw),mode=0o644,sha256=hashlib.sha256(raw).hexdigest())]
 assert len(entries)==len({e['path'] for e in entries})==31
 table=bytearray();index=bytearray(b'path\toffset\tsize\tmode\n');pos=0
 for e in sorted(entries,key=lambda e:e['path']):
  name,n,mode,digest=e['path'],e['size'],e['mode'],bytes.fromhex(e['sha256'])
  assert all(s not in ('','.','..') for s in name.split('/')) and len(name.encode('ascii'))<100 and '\t' not in name
  assert 0<=n<=0x100000 and mode in (0o644,0o755) and len(digest)==32
  t=tarfile.TarInfo(name);t.size=n;t.mode=mode;t.mtime=t.uid=t.gid=0;t.uname=t.gname=''
  header=t.tobuf(format=tarfile.USTAR_FORMAT)
  assert len(header)==512 and not any(header[265:])
  rounded=(n+511)&~511
  table.extend(struct.pack('<II',n,rounded)+digest+header[:265])
  index.extend(f'{name}\t{pos+512}\t{n}\t{mode:04o}\n'.encode('ascii'))
  pos+=512+rounded
 total=((pos+1024+10239)//10240)*10240
 assert total==194560 and pos==189952 and total<=4*1024*1024
 # Reuse the exact frozen, independently pinned native SHA component.
 archive=ROOT/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
 with tarfile.open(archive) as t:sha=t.extractfile('lib/sha256.bin').read()
 assert (len(sha),hashlib.sha256(sha).hexdigest())==(965,'e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000')
 return bytes(table),bytes(index),total,sha
def layout():
 table,index,total,sha=constants()
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);bad=lambda op='0f85':j(op,'bad');go=lambda s:j('e9',s)
 def syscall(n):h('b8'+imm(n)+' 0f05')
 # mmap RW anonymous, guard page immediately following bounded input mapping.
 h('31ff be00100300 ba03000000 41ba22000000 41b8ffffffff 4531c9');syscall(9);h('4885c0');bad('0f88')
 h('4889c3 488dbb00000300 be00100000 31d2');syscall(10);h('4885c0');bad()
 # RBX=base, R15=count; bounded stdin until EOF, retry EINTR.
 h('4531ff fc 4883ec20')
 L('read');h('31c0 31ff 4a8d343b ba'+imm(total+1)+' 4c29fa 0f05 4883f8fc');z('read')
 h('4885c0');bad('0f88');z('read.done');h('4901c7 4981ff'+imm(total));bad('0f87');go('read')
 L('read.done');h('4981ff'+imm(total));bad()
 # R12=header cursor, R13=table cursor, R14=remaining records, R15=end.
 h('4989dc 4901df');j('4c8d2d','table');h('41be1f000000')
 L('entry');h('418b4504 498d840400020000 4c39f8');bad('0f87')
 # Compare exact 265-byte prefix and 247-byte zero suffix (checksum included).
 h('4c89e7 498d7528 b909010000 f3a6');bad()
 h('31c0 b9f7000000 f3ae');bad()
 # SHA-256(payload, pinned length, stack digest); original native component preserves callee-saved registers.
 h('498dbc2400020000 418b7500 4889e2');j('e8','sha');h('85c0');bad()
 h('4889e7 498d7508 b920000000 f3a6');bad()
 # Every zero padding byte, including zero-length padding case (ZF set by SUB).
 h('418b4500 418b4d04 29c1 498dbc0400020000 31c0 f3ae');bad()
 # Step by trusted rounded length + header; repeat exactly 31 sorted entries.
 h('418b4504 4d8da40400020000 4981c5'+imm(305)+' 41ffce');nz('entry')
 # Exact remaining all-zero record padding (>= two end markers).
 h('4c89f9 4c29e1 4881f900040000');bad('0f82')
 h('4c89e7 31c0 f3ae');bad()
 # Only after all checks send fixed canonical TSV index; retry EINTR and short writes.
 j('4c8d25','index');h('41bd'+imm(len(index)))
 L('write');h('4585ed');z('ok')
 h('b801000000 bf01000000 4c89e6 4489ea 0f05 4883f8fc');z('write')
 h('4885c0');bad('0f8e');h('4901c4 4129c5');go('write')
 L('ok');h('31ff');go('exit')
 L('bad');h('bf01000000')
 L('exit');syscall(60);h('0f0b')
 L('sha');a.b.extend(sha)
 L('table');a.b.extend(table)
 L('index');a.b.extend(index)
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'ustar-native';b=layout();p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
