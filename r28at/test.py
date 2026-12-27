"""Independent envelope oracle, adversarial rehashing, actual supervisor wait."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,fcntl,select,time,signal,tempfile,resource,importlib.util,hashlib,json,itertools
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('supervision_oracle',ROOT/'r28as/test.py')
AS=importlib.util.module_from_spec(spec);spec.loader.exec_module(AS)
AR,AQ,AO,AN,H,P,AK,AJ,AI,plan,pub,intent=AS.AR,AS.AQ,AS.AO,AS.AN,AS.H,AS.P,AS.AK,AS.AJ,AS.AI,AS.plan,AS.pub,AS.intent
supervisor=ROOT/'r28as/fixtures/supervised-recover.elf'
PINS=AS.PINS
def want(raw,st):
 _,_,_,recover,verifier,_,j=struct.unpack_from('<8s6I',raw)
 nested=json.loads(raw[304:304+j])
 return json.dumps(dict(verification='envelope-consistent',supervisor_wait_status=st,recovery_wait_status=recover,verifier_wait_status=verifier,envelope_body_sha256=raw[-32:].hex(),outcome=nested),separators=(',',':')).encode()+b'\n'
def verify(exe,bfd,afd,n,tok,st,raw,code=0,**kw):
 actual,out=AR.observed(exe,[n,tok,str(st)],bfd,afd,raw,**kw)
 assert actual==code<<8,(actual,code,raw[:32].hex(),st,out)
 expected=want(raw,int(st)) if code in (0,10) else b''
 assert out==expected,(out,expected);return out
def produce(bfd,afd,n,tok,code=0,status=0,phases=None,**kw):
 st,raw=AR.observed(supervisor,[n,tok,'10'],bfd,afd,**kw)
 assert st==code<<8,(st,code,raw[:32])
 want=AS.expected(bfd,afd,n,tok,status,phases if phases is not None else AQ.FULL if status==0 else AQ.ZERO) if code in (0,10) else b''
 assert raw==want;return st,raw
def wrap(body):return body+hashlib.sha256(body).digest()
def edit(raw,off,b):
 body=bytearray(raw[:-32]);body[off:off+len(b)]=b;return wrap(bytes(body))
def rejson(raw,line):
 body=bytearray(raw[:304]);struct.pack_into('<I',body,28,len(line));return wrap(bytes(body)+line)
def inner(raw,record,canonical=True):
 body=bytearray(raw[:96]);line=AR.want(record) if canonical else raw[304:-32]
 struct.pack_into('<I',body,28,len(line));return wrap(bytes(body)+record+line)
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);n='bundle';q=d/n;r=a/n
  def install(mode='summary',values=[(1,0,0)]):
   b=H.expected(values,mode);AJ.place(q,b);AJ.place(r,AK.record(d,n,b));return b
  def fresh():return intent(bfd,afd,d,a,n)
  try:
   b=install();tok=fresh();st,raw=produce(bfd,afd,n,tok);verify(exe,bfd,afd,n,tok,st,raw)
   ok('actual sealed supervisor raw wait status and exact independent outer JSON oracle')
   for code,ph in [(3,AQ.ZERO),(9,AQ.ZERO),(12,AQ.ZERO),(13,AQ.ZERO),(8,(1,4,4,4,0))]:
    envelope=AS.expected(bfd,afd,n,tok,code,ph);verify(exe,bfd,afd,n,tok,2560,envelope,10)
   ok('valid non-success envelopes preserve independent exit 10, not recovery success')
   for i in range(len(raw)):
    v=bytearray(raw);v[i]^=1;verify(exe,bfd,afd,n,tok,0,bytes(v),9)
   ok('all 619 single-byte corruption positions rejected')
   for i in range(len(raw)):verify(exe,bfd,afd,n,tok,0,raw[:i],9)
   for b in (raw+b'\0',raw+raw,b'X'*849):verify(exe,bfd,afd,n,tok,0,b,9)
   ok('all 619 truncation lengths and trailing/oversized input rejected')
   for off,v in ((0,b'BADMAGIC'),(8,struct.pack('<I',2)),(12,struct.pack('<I',95)),(24,struct.pack('<I',207)),(28,struct.pack('<I',0)),(28,struct.pack('<I',513)),(28,struct.pack('<I',0xffffffff))):
    verify(exe,bfd,afd,n,tok,0,edit(raw,off,v),9)
   for line in (b'',b'x'*512,b'x'*513,raw[304:-32]+b' '):
    verify(exe,bfd,afd,n,tok,0,rejson(raw,line),9)
   ok('rehashed envelope framing and JSON length boundaries invalid')
   for i in range(32,96):
    verify(exe,bfd,afd,n,tok,0,edit(raw,i,bytes([raw[i]^1])),9)
   ok('all 64 rehashed pinned embedded image identity byte mutations rejected')
   for i in range(96,304):
    verify(exe,bfd,afd,n,tok,0,edit(raw,i,bytes([raw[i]^1])),9)
   ok('all 208 inner receipt corruptions rejected even with valid outer digest')
   for i in range(304,len(raw)-32):
    verify(exe,bfd,afd,n,tok,0,edit(raw,i,bytes([raw[i]^1])),9)
   ok('every verifier JSON byte mutation rejected with recomputed outer digest')
   line=raw[304:-32];obj=json.loads(line)
   for wrong in (json.dumps(obj).encode()+b'\n',json.dumps(obj,sort_keys=True,separators=(',',':')).encode()+b'\n',line.replace(b'"status":0',b'"status":0,"status":0'),line.replace(b'"status":0',b'"status":-0'),line[:-1],line+b'\n'):
    verify(exe,bfd,afd,n,tok,0,rejson(raw,wrong),9)
   ok('semantically similar noncanonical JSON whitespace reordered keys duplicate keys and newline rejected')
   # Rehash both nested and outer commits and rebuild JSON against each phase tuple.
   for ph in itertools.product(range(2),range(5),range(5),range(5),range(2)):
    env=AS.expected(bfd,afd,n,tok,8,ph);verify(exe,bfd,afd,n,tok,2560,env,10 if AR.phase_valid(8,ph) else 9)
   ok('500 fully rehashed uncertain phase combinations; nine valid')
   for code in (0,3,9,12,13):
    base=AQ.FULL if code==0 else AQ.ZERO
    for i in range(5):
     for val in (0,1,2,3,4,5,0xffffffff):
      p=list(base);p[i]=val;p=tuple(p);env=AS.expected(bfd,afd,n,tok,code,p)
      verify(exe,bfd,afd,n,tok,0 if code==0 else 2560,env,(0 if code==0 else 10) if AR.phase_valid(code,p) else 9)
   ok('rehashed success and refusal phase semantics, counter overflow rejected')
   for off,v in ((0,b'BADMAGIC'),(8,struct.pack('<I',2)),(12,struct.pack('<I',207)),(44,struct.pack('<I',1)),(40,struct.pack('<I',0)),(40,struct.pack('<I',65)),(80,b'.'),(81,b'/'),(143,b'x')):
    record=AR.edit(raw[96:304],off,v);verify(exe,bfd,afd,n,tok,0,inner(raw,record,False),9)
   record=AR.edit(raw[96:304],64,raw[144:160]);verify(exe,bfd,afd,n,tok,0,inner(raw,record),9)
   ok('rehashed inner header name padding and duplicate directory identities rejected')
   for v in (1,9,0x7f,0xffff,14<<8,3<<8,8<<8,10<<8,255<<8,0xffffffff):
    verify(exe,bfd,afd,n,tok,0,edit(raw,16,struct.pack('<I',v)),9)
    verify(exe,bfd,afd,n,tok,0,edit(raw,20,struct.pack('<I',v)),9)
   bad=AS.expected(bfd,afd,n,tok,8,(1,4,4,4,0));verify(exe,bfd,afd,n,tok,2560,edit(bad,20,b'\0'*4),9)
   ok('rehashed raw child status pair mismatches and unsupported statuses rejected')
   for badtok in ('0'*64,'f'*64):verify(exe,bfd,afd,n,badtok,0,raw,13)
   verify(exe,bfd,afd,'other',tok,0,raw,13);verify(exe,afd,bfd,n,tok,0,raw,13)
   # Modify context field and rehash nested receipt, regenerate exact canonical JSON, outer hash.
   for off in (48,144):
    record=AR.edit(raw[96:304],off,bytes([raw[96+off]^1]));verify(exe,bfd,afd,n,tok,0,inner(raw,record),13)
   ok('fully self-consistent rehashed name/token/directory mismatch refused')
   for v in (1,9,137,0x7f,0xffff,0x137f,1<<8,8<<8,10<<8,14<<8,130<<8,143<<8):verify(exe,bfd,afd,n,tok,v,raw,13)
   for s in ('','00','01','-1','+1','65536','9999999999999','1x',' 0'):
    verify(exe,bfd,afd,n,tok,s,raw,1)
   ok('external raw supervisor status must match expected normal completion, grammar strict')
   for badname in ('','../bundle','a'*65,'.','a/b'):verify(exe,bfd,afd,badname,tok,0,raw,1)
   for badtok in ('','a'*63,'a'*65,'A'*64,'g'*64):verify(exe,bfd,afd,n,badtok,0,raw,1)
   verify(exe,bfd,bfd,n,tok,0,raw,1);verify(exe,bfd,None,n,tok,0,raw,1)
   ok('explicit invocation and directory authority admission')
   # Actual supervisor statuses: lease failure/busy, stale/invalid and each sync error.
   st,b=produce(bfd,afd,n,tok,10,3,preexec=AI.reject(73));verify(exe,bfd,afd,n,tok,st,b,10)
   for i,fd in enumerate((3,5,6,4),1):
    st,b=produce(bfd,afd,n,tok,10,8,(1,i,i-1,i-1,0),preexec=AI.reject(74,16,fd));verify(exe,bfd,afd,n,tok,st,b,10)
   fcntl.flock(afd,fcntl.LOCK_SH|fcntl.LOCK_NB)
   try:st,b=produce(bfd,afd,n,tok,10,12);verify(exe,bfd,afd,n,tok,st,b,10)
   finally:fcntl.flock(afd,fcntl.LOCK_UN)
   wrong='0'*64;st,b=produce(bfd,afd,n,wrong,10,13);verify(exe,bfd,afd,n,wrong,st,b,10)
   AJ.place(q,b'bad');st,b=produce(bfd,afd,n,tok,10,9);verify(exe,bfd,afd,n,tok,st,b,10)
   ok('actual supervisor non-success envelopes across every supported operation status')
   install();tok=fresh()
   h=AQ.Barrier(supervisor,[n,tok,'10'],bfd,afd,60,True)
   try:
    os.kill(h.pid,signal.SIGKILL);_,st=os.waitpid(h.pid,0);h.reaped=True;assert os.WIFSIGNALED(st)
    raw=os.read(h.rd,65536);assert raw==AS.expected(bfd,afd,n,tok,0,AQ.FULL)
    verify(exe,bfd,afd,n,tok,st,raw,13)
   finally:h.close()
   ok('actual supervisor SIGKILL after full envelope before exit refuses otherwise consistent success')
   st,b=produce(bfd,afd,n,tok,14,preexec=AI.reject(275));verify(exe,bfd,afd,n,tok,st,b,9)
   ok('actual missing envelope on supervisor output delivery failure refused')
   st,raw=produce(bfd,afd,n,tok)
   q.unlink();r.unlink();verify(exe,bfd,afd,n,tok,st,raw,preexec=AI.reject(74,trap=True))
   verify(exe,bfd,afd,n,tok,st,raw,preexec=AI.reject(57,trap=True))
   verify(exe,bfd,afd,n,tok,st,raw,preexec=AI.reject(322,trap=True))
   ok('historical consistency requires no target data or child execution, no new recovery')
   moved=d.with_name('moved');d.rename(moved);d.mkdir(mode=0o700);fd2=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
   try:verify(exe,bfd,afd,n,tok,st,raw);verify(exe,fd2,afd,n,tok,st,raw,13)
   finally:os.close(fd2);d.rmdir();moved.rename(d)
   d.chmod(0o770)
   try:verify(exe,bfd,afd,n,tok,st,raw,1)
   finally:d.chmod(0o700)
   ok('directory rename keeps historical authority, replacement and unsafe permissions refused')
   f=Path(t)/'envelope';AJ.place(f,raw);fd=os.open(f,os.O_RDONLY)
   try:verify(exe,bfd,afd,n,tok,st,raw,source=fd)
   finally:os.close(fd)
   for trailing in (False,True):
    rd,wr=os.pipe();pid=os.fork()
    if pid==0:
     try:
      os.close(rd)
      for i in range(0,len(raw),23):os.write(wr,raw[i:i+23]);time.sleep(.001)
      if trailing:time.sleep(.05);os.write(wr,b'x')
      os.close(wr);os._exit(0)
     except BaseException:os._exit(111)
    os.close(wr)
    try:verify(exe,bfd,afd,n,tok,st,raw,9 if trailing else 0,source=rd)
    finally:os.close(rd);_,s=os.waitpid(pid,0);assert s==0
   ok('actual regular file and fragmented EOF, delayed trailing byte refused')
   rd,wr=os.pipe()
   try:
    flags=fcntl.fcntl(rd,fcntl.F_GETFL)|os.O_NONBLOCK;fcntl.fcntl(rd,fcntl.F_SETFL,flags)
    verify(exe,bfd,afd,n,tok,st,raw,1,source=rd);assert fcntl.fcntl(rd,fcntl.F_GETFL)==flags
   finally:os.close(rd);os.close(wr)
   AN.AL.regular_output(exe,[n,tok,str(st)],bfd,afd,Path(t)/'stdout')
   for nr in (0,436,13):verify(exe,bfd,afd,n,tok,st,raw,3,preexec=AI.reject(nr))
   verify(exe,bfd,afd,n,tok,st,raw,3,preexec=AI.reject(1,16,1))
   ok('invalid sink/flags and syscall faults suppress output')
   n='z'*64;q=d/n;r=a/n
   for mode in ('summary','profile'):
    for vals in ([],[(999999,123456,345678)]*3120):
     install(mode,vals);tok=AO.token(d,a,n);st,b=produce(bfd,afd,n,tok);verify(exe,bfd,afd,n,tok,st,b)
   ok('maximum name and both actual report selectors at zero and 3120 rows')
  finally:os.close(bfd);os.close(afd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
