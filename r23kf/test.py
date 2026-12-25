"""External independent differential and targeted malicious TAR tests."""
import csv,gzip,io,os,pathlib,random,subprocess as sp,sys,tarfile
from strict_oracle import verify,EXPECTED,SIZE
R=pathlib.Path(__file__).resolve().parent
F=R.parent/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
RAW=gzip.decompress(F.read_bytes())
with tarfile.open(fileobj=io.BytesIO(RAW),mode='r:') as t:MEMBERS=list(t)
INDEX=verify(RAW)
assert INDEX and len(MEMBERS)==31
def native(data):return sp.run([R/'ustar-native'],input=data,capture_output=True,timeout=5)
def check(data,want):
 p=native(data)
 assert (p.returncode,p.stdout,p.stderr)==((0,want,b'') if want is not None else (1,b'',b'')),(p.returncode,len(p.stdout),p.stderr)
def mutate(data,offset,value):
 b=bytearray(data);b[offset]=value;return bytes(b)
def checksum(b,offset):
 b[offset+148:offset+156]=b' '*8
 b[offset+148:offset+156]=f'{sum(b[offset:offset+512]):06o}\0 '.encode()
def replace_header(m,field,value,recheck=True):
 b=bytearray(RAW);i=m.offset+field;b[i:i+len(value)]=value
 if recheck:checksum(b,m.offset)
 return bytes(b)
def run(out,seed):
 rng=random.Random(seed);rows=[]
 def case(label,b,valid=False):
  want=verify(b);assert (want is not None)==valid,label
  check(b,want);rows.append((label,len(b),'accept' if valid else 'reject'))
 case('frozen',RAW,True)
 with tarfile.open(fileobj=io.BytesIO(RAW)) as t:
  buf=io.BytesIO()
  with tarfile.open(fileobj=buf,mode='w',format=tarfile.USTAR_FORMAT) as outtar:
   for m in t:
    p=t.extractfile(m).read();n=tarfile.TarInfo(m.name);n.mode=m.mode;n.size=len(p);outtar.addfile(n,io.BytesIO(p))
  case('independent reconstruction',buf.getvalue(),True)
 for n in (0,1,511,512,513,1024,SIZE-1,SIZE+1,SIZE+512,4*1024*1024,4*1024*1024+1):
  case('length '+str(n),RAW[:n].ljust(n,b'\0'))
 for m in MEMBERS:
  for field,value,desc in [
   (0,b'../evil\0','traversal'),(0,b'/evil\0','absolute'),(0,b'./evil\0','dot'),
   (0,b'ABI.md\0','duplicate/alias'),(100,b'0000777\0','mode'),(108,b'0000001\0','uid'),
   (116,b'0000001\0','gid'),(124,b'77777777777\0','oversize'),(124,b'00000000000\0','zero size'),
   (124,b'\x80'+b'\0'*11,'base256'),(136,b'00000000001\0','mtime'),
   (156,b'1','hardlink'),(156,b'2','symlink'),(156,b'5','directory'),(156,b'x','pax'),(156,b'g','global pax'),(156,b'L','gnu long name'),(156,b'\0','alternate regular'),
   (157,b'escape\0','linkname'),(257,b'ustar ','magic'),(263,b'01','version'),
   (265,b'user\0','uname'),(297,b'group\0','gname'),(329,b'0000001\0','devmajor'),
   (337,b'0000001\0','devminor'),(345,b'../\0','prefix'),(500,b'X','reserved')]:
   b=replace_header(m,field,value)
   if b!=RAW:case(m.name+' '+desc,b)
  for at in (m.offset+148,m.offset_data,m.offset_data+m.size//2,m.offset_data+m.size-1):
   case(m.name+' mutation '+str(at),mutate(RAW,at,RAW[at]^1))
  end=m.offset_data+m.size;rounded=(end+511)&~511
  if rounded>end:
   for at in sorted({end,rounded-1}):case(m.name+' padding '+str(at),mutate(RAW,at,1))
  for cut in (m.offset,m.offset_data,m.offset_data+m.size):
   case('trunc '+m.name+' '+str(cut),RAW[:cut])
 # Swap, repeat, remove whole entries with total length held constant.
 spans=[RAW[m.offset:(m.offset_data+m.size+511)&~511] for m in MEMBERS]
 for i in range(len(spans)-1):
  parts=spans[:];parts[i],parts[i+1]=parts[i+1],parts[i]
  case('swap '+str(i),b''.join(parts).ljust(SIZE,b'\0'))
 for i in range(len(spans)):
  case('omit '+str(i),b''.join(spans[:i]+spans[i+1:]).ljust(SIZE,b'\0'))
  parts=spans[:];parts[i]=spans[(i+1)%len(spans)]
  b=b''.join(parts);case('repeat '+str(i),b[:SIZE].ljust(SIZE,b'\0'))
 end=MEMBERS[-1].offset_data+MEMBERS[-1].size;end=(end+511)&~511
 for at in (end,end+511,end+512,end+1023,end+1024,SIZE-1):case('end '+str(at),mutate(RAW,at,1))
 for i in range(350):
  b=bytearray(RAW)
  for _ in range(1+rng.randrange(5)):
   at=rng.randrange(SIZE);b[at]^=1<<rng.randrange(8)
  if bytes(b)!=RAW:case('seeded '+str(i),bytes(b))
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('case','bytes','result'));w.writerows(rows)
 print(len(rows),'differential cases passed;',sum(r[2]=='accept' for r in rows),'accepted',sum(r[2]=='reject' for r in rows),'rejected')
if __name__=='__main__':run(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
