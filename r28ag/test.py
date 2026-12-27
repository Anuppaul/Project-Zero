"""Independent receipt and source hash oracle; real kernel descriptor tests."""
if not __debug__:raise RuntimeError('Assertions required')
import hashlib,importlib.util,os,random,select,socket,struct,subprocess as sp,sys,tempfile,fcntl
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
s=importlib.util.spec_from_file_location('af_replay_test',ROOT/'r28af/test.py')
AF=importlib.util.module_from_spec(s);s.loader.exec_module(AF)
P=AF.P
sha=lambda b:hashlib.sha256(b).digest()
def csv(rows):return b''.join(('%06d,%06d,%06d\n'%r).encode() for r in rows)
def report(rows,mode):return P.jsonline(P.summary(rows) if mode=='summary' else P.profile(rows))
def receipt(rows,mode):return AF.envelope(report(rows,mode),mode)
def proof(rec,data):
 n=len(data)//21;selector=struct.unpack_from('<I',rec,12)[0]
 return struct.pack('<8s6I',b'PZWRPL01',1,selector,n,len(data),len(rec),0)+sha(rec)+sha(data)+sha(rec[128:])
def command(exe,fd,isolated=False):
 args=['chroot',str(exe.parent),'/'+exe.name] if isolated else [str(exe)]
 # Shell is external descriptor setup only, never part of native runtime.
 return ['bash','-c','exec 3<&"$1"; shift; exec "$@"','replay',str(fd),*args]
def check(exe,rec,data,code=0,isolated=False):
 with tempfile.TemporaryFile() as f:
  f.write(data);f.seek(0);flags=fcntl.fcntl(f,fcntl.F_GETFL)
  z=sp.run(command(exe,f.fileno(),isolated),input=rec,capture_output=True,pass_fds=(f.fileno(),),timeout=5)
  assert (z.returncode,z.stdout,z.stderr)==(code,proof(rec,data) if code==0 else b'',b''),(code,z.returncode,z.stdout,z.stderr)
  assert fcntl.fcntl(f,fcntl.F_GETFL)==flags
  return z.stdout
def actual_consumers(exe,mode):
 rng=random.Random(2807)
 cases=[[],[(0,0,0)],[(999999,999999,999999)],[(0,999999,1),(999999,0,10)],[(1,2,3)]*3120,[(i,(i*99)%1000000,999999-i) for i in range(3120)]]
 for n in (2,3,4,5,9,10,99,100,101,999,1000,3119):cases.append([tuple(rng.randrange(1000000) for _ in range(3)) for _ in range(n)])
 for _ in range(30):cases.append([tuple(rng.randrange(1000000) for _ in range(3)) for _ in range(rng.randrange(1,80))])
 consumer=ROOT/('r28x/fixtures/inventory-summary.elf' if mode=='summary' else 'r24e/fixtures/csv-profile-v2')
 for rows in cases:
  data=csv(rows);z=sp.run([str(consumer)],input=data,capture_output=True,timeout=5)
  assert (z.returncode,z.stdout,z.stderr)==(0,report(rows,mode),b'')
  check(exe,AF.envelope(z.stdout,mode),data,isolated=True)
 return len(cases)
def source_cases(exe,mode):
 rows=[(1,2,3),(4,5,6),(7,8,9)];rec=receipt(rows,mode);data=csv(rows)
 # Each delimiter/non-digit mutation invalid; each truncation either shorter
 # valid row count (mismatch) or malformed trailing record.
 for i in range(len(data)):
  for b in (0,255,ord('x')):
   v=bytearray(data);v[i]=b;check(exe,rec,bytes(v),6)
  check(exe,rec,data[:i],7 if i%21==0 else 6)
 for b in (b'\n',b'\0',b',',b'000001,000002,000003'):
  check(exe,rec,data+b,6)
 check(exe,rec,data+csv([(0,0,0)]),7)
 check(exe,rec,bytes(65521),2)
 check(exe,rec,bytes(65536),2)
 # Rehashed but wrong data with same width, exact bounds and feasible report.
 other=[(2,2,3),(4,5,6),(7,8,9)]
 check(exe,rec,csv(other),7 if mode=='summary' else 0)
 # Semantically valid report must still be checked against actual source.
 for i in range(len(data)):
  if i%7==6:continue
  v=bytearray(data);v[i]=(v[i]-48+1)%10+48
  parsed=[tuple(int(x) for x in line.split(b',')) for line in bytes(v).splitlines()]
  check(exe,rec,bytes(v),0 if report(parsed,mode)==report(rows,mode) else 7)
def descriptor_cases(exe):
 rows=[(123,456,789)];rec=receipt(rows,'summary');data=csv(rows)
 # Writer remains open: no output before *explicit* source EOF.
 rd,wr=os.pipe();p=None
 try:
  flags=fcntl.fcntl(rd,fcntl.F_GETFL)
  p=sp.Popen(command(exe,rd,True),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(rd,))
  for i in range(0,len(rec),7):p.stdin.write(rec[i:i+7]);p.stdin.flush()
  p.stdin.close();p.stdin=None
  os.write(wr,data[:20]);assert not select.select([p.stdout],[],[],.15)[0] and p.poll() is None
  os.write(wr,data[20:]);assert not select.select([p.stdout],[],[],.15)[0] and p.poll() is None
  os.close(wr);wr=None
  out,err=p.communicate(timeout=5);assert (p.returncode,out,err)==(0,proof(rec,data),b'') and fcntl.fcntl(rd,fcntl.F_GETFL)==flags
 finally:
  if p and p.poll() is None:p.kill();p.wait()
  os.close(rd)
  if wr is not None:os.close(wr)
 yield 'fragmented receipt and pipe source; no proof before EOF; unchanged borrowed flags'
 a,b=socket.socketpair()
 with a,b:
  b.sendall(data);b.shutdown(socket.SHUT_WR)
  z=sp.run(command(exe,a.fileno(),True),input=rec,capture_output=True,pass_fds=(a.fileno(),),timeout=5)
  assert (z.returncode,z.stdout,z.stderr)==(0,proof(rec,data),b'')
 yield 'actual connected UNIX source stream exact proof'
 with tempfile.TemporaryDirectory() as tmp:
  q=Path(tmp)/'source';os.mkfifo(q,0o600);rd=os.open(q,os.O_RDONLY|os.O_NONBLOCK);wr=os.open(q,os.O_WRONLY|os.O_NONBLOCK)
  try:
   os.set_blocking(rd,True);os.write(wr,data);os.close(wr);wr=None
   z=sp.run(command(exe,rd,True),input=rec,capture_output=True,pass_fds=(rd,),timeout=5)
   assert (z.returncode,z.stdout,z.stderr)==(0,proof(rec,data),b'')
  finally:
   os.close(rd)
   if wr is not None:os.close(wr)
 yield 'actual filesystem FIFO source exact proof'
 rd,wr=os.pipe();os.set_blocking(rd,False)
 try:
  flags=fcntl.fcntl(rd,fcntl.F_GETFL)
  z=sp.run(command(exe,rd),input=rec,capture_output=True,pass_fds=(rd,),timeout=5)
  assert (z.returncode,z.stdout,z.stderr)==(3,b'',b'') and fcntl.fcntl(rd,fcntl.F_GETFL)==flags
  # Invalid receipt must not block on source; even an open empty pipe is fine.
  os.set_blocking(rd,True)
  z=sp.run(command(exe,rd),input=b'bad',capture_output=True,pass_fds=(rd,),timeout=5)
  assert (z.returncode,z.stdout,z.stderr)==(1,b'',b'')
 finally:os.close(rd);os.close(wr)
 yield 'nonblocking empty source fails IO; invalid receipt rejects before source read'
 z=sp.run(['bash','-c','exec 3<&-; exec "$1"','replay',str(exe)],input=rec,capture_output=True,timeout=5)
 assert (z.returncode,z.stdout,z.stderr)==(3,b'',b'')
 with tempfile.TemporaryDirectory() as tmp:
  fd=os.open(tmp,os.O_RDONLY|os.O_DIRECTORY)
  try:z=sp.run(command(exe,fd),input=rec,capture_output=True,pass_fds=(fd,),timeout=5);assert (z.returncode,z.stdout,z.stderr)==(3,b'',b'')
  finally:os.close(fd)
 yield 'missing and unreadable directory source fail IO'
 with tempfile.TemporaryFile() as f:
  f.write(data);f.seek(0);rd,wr=os.pipe();os.close(rd)
  try:z=sp.run(command(exe,f.fileno()),input=rec,stdout=wr,stderr=sp.PIPE,pass_fds=(f.fileno(),),timeout=5);assert z.returncode==3 and not z.stderr
  finally:os.close(wr)
 yield 'closed proof output fails IO without SIGPIPE'
def main(exe,out):
 AF.AD.B.setup_loopback();rows=[]
 def ok(n):rows.append(n);print(n,flush=True)
 for mode in ('summary','profile'):
  n=actual_consumers(exe,mode);ok(f'{mode} {n} actual native consumer reports replayed across isolated fd3 including 3120 rows')
  source_cases(exe,mode);ok(mode+' every source byte tested with non-digit mutations/truncation; numeric changes, excess and row count')
  rec=receipt([(1,2,3)],mode);data=csv([(1,2,3)])
  for i in range(len(rec)):
   v=bytearray(rec);v[i]^=128;check(exe,bytes(v),data,1)
  for r in (rec[:-1],rec+b'\0',b'',bytes(641),AF.envelope(report([(1,2,3)],mode),mode,2),AF.envelope(b'{}\n',mode),b'PZWRCT03'+rec[8:]):
   check(exe,r,data,1)
  ok(mode+' receipt integrity/domain/semantic errors refused with no proof')
 # Summary/profile can collide on aggregate values; proof binds exact bytes.
 a=[(1,1,1),(3,3,3),(2,2,2),(4,4,4)];b=[a[0],a[2],a[1],a[3]]
 for mode in ('summary','profile'):
  assert report(a,mode)==report(b,mode)
  rec=receipt(a,mode);p=check(exe,rec,csv(a));q=check(exe,rec,csv(b))
  assert p[:64]==q[:64] and p[64:96]!=q[64:96] and p[96:]==q[96:]
  ok(mode+' aggregate collision accepted but exact CSV digests distinct')
 for n in descriptor_cases(exe):ok(n)
 out.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
