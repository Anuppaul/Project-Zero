"""Independent PZWOUT01 grammar, context and actual raw waitpid oracle."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,fcntl,select,time,signal,tempfile,resource,importlib.util,hashlib,json,itertools
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('outcome_oracle',ROOT/'r28aq/test.py')
AQ=importlib.util.module_from_spec(spec);spec.loader.exec_module(AQ)
AO,AN,H,P,AK,AJ,AI,plan,pub,intent=AQ.AO,AQ.AN,AQ.H,AQ.P,AQ.AK,AQ.AJ,AQ.AI,AQ.plan,AQ.pub,AQ.intent
producer=ROOT/'r28aq/fixtures/recovery-outcome.elf'
def observed(exe,args,bfd,afd,raw=b'',preexec=None,source=None):
 rd,wr=os.pipe();ir,iw=os.pipe() if source is None else (source,None)
 src={i:fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,20) for i,fd in ((0,ir),(1,wr),(4,bfd),(5,afd)) if fd is not None}
 pid=os.fork()
 if pid==0:
  try:
   for i in (0,1,4,5):
    if i in src:os.dup2(src[i],i)
    else:
     try:os.close(i)
     except OSError:pass
   for fd in src.values():os.close(fd)
   for fd in (rd,wr,ir,iw):
    if fd is not None and fd not in (0,1,4,5):
     try:os.close(fd)
     except OSError:pass
   if preexec:preexec()
   os.chroot(exe.parent);os.chdir('/');os.execve('/'+exe.name,[exe.name,*args],{})
  except BaseException:os._exit(111)
 for fd in src.values():os.close(fd)
 os.close(wr)
 if source is None:os.close(ir)
 reaped=False
 try:
  if iw is not None:
   try:os.write(iw,raw)
   except BrokenPipeError:pass
   finally:os.close(iw)
  out=b'';deadline=time.monotonic()+10
  while time.monotonic()<deadline:
   if not select.select([rd],[],[],max(0,deadline-time.monotonic()))[0]:break
   b=os.read(rd,4096)
   if not b:break
   out+=b;assert len(out)<4096
  else:raise AssertionError('output timeout')
  while time.monotonic()<deadline:
   q,st=os.waitpid(pid,os.WNOHANG)
   if q:reaped=True;return st,out
   time.sleep(.001)
  raise AssertionError('wait timeout')
 finally:
  if not reaped:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
  os.close(rd)
def want(raw):
 magic,ver,size,s,ad,at,co,ch,fi,n,res=struct.unpack_from('<8s10I',raw)
 return json.dumps(dict(verification='consistent',status=s,admitted=ad,attempted=at,completed=co,checked=ch,final=fi,name=raw[80:80+n].decode(),token=raw[144:176].hex(),record_body_sha256=raw[176:].hex()),separators=(',',':')).encode()+b'\n'
def verify(exe,bfd,afd,name,tok,st,raw,code=0,**kw):
 status,out=observed(exe,[name,tok,str(st)],bfd,afd,raw,**kw)
 assert status==code<<8,(status,code,raw[:48].hex(),name,tok,st,out)
 assert out==(want(raw) if code in (0,10) else b''),(out,code,raw[:48].hex())
 return out
def produce(bfd,afd,n,tok,code=0,phases=None,**kw):
 st,raw=observed(producer,[n,tok],bfd,afd,**kw);assert st==code<<8,(st,code)
 want=AQ.expected(bfd,afd,n,tok,code,phases if phases is not None else AQ.FULL if code==0 else AQ.ZERO) if code not in (1,14) else b''
 assert raw==want;return st,raw
def edit(raw,off,b):
 body=bytearray(raw[:176]);body[off:off+len(b)]=b;return bytes(body)+hashlib.sha256(body).digest()
def phase_valid(status,p):
 a,t,c,k,f=p
 if status==0:return p==(1,4,4,4,1)
 if status in (3,9,12,13):return p==AQ.ZERO
 return status==8 and a==1 and f==0 and 1<=t<=4 and ((c==k==t-1) or (c==t and k==t-1) or (t==c==k==4))
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);n='bundle';q=d/n;r=a/n
  def install(mode='summary',values=[(1,0,0)]):
   b=H.expected(values,mode);AJ.place(q,b);AJ.place(r,AK.record(d,n,b))
  def fresh():return intent(bfd,afd,d,a,n)
  try:
   install();tok=fresh();st,raw=produce(bfd,afd,n,tok);verify(exe,bfd,afd,n,tok,st,raw)
   ok('actual native recovery raw waitpid status and exact independent JSON admission')
   for code,ph in [(3,AQ.ZERO),(9,AQ.ZERO),(12,AQ.ZERO),(13,AQ.ZERO),(8,(1,4,4,4,0))]:
    b=AQ.expected(bfd,afd,n,tok,code,ph);verify(exe,bfd,afd,n,tok,code<<8,b,10)
   ok('valid non-success records distinct exit 10, never recovery success')
   for i in range(208):
    b=bytearray(raw);b[i]^=1;verify(exe,bfd,afd,n,tok,0,bytes(b),9)
   ok('all 208 single-byte corruptions rejected without rehash')
   for i in range(208):verify(exe,bfd,afd,n,tok,0,raw[:i],9)
   for b in (raw+b'\0',raw+raw,raw+b'extra'):verify(exe,bfd,afd,n,tok,0,b,9)
   ok('every truncation length and trailing bytes rejected')
   for off,v in ((0,b'BADMAGIC'),(8,struct.pack('<I',2)),(12,struct.pack('<I',207)),(44,struct.pack('<I',1))):
    verify(exe,bfd,afd,n,tok,0,edit(raw,off,v),9)
   for v in (1,2,4,5,6,7,10,11,14,15,255,0xffffffff):
    verify(exe,bfd,afd,n,tok,0,edit(raw,16,struct.pack('<I',v)),9)
   ok('rehashed magic version length reserved and unsupported status mutations rejected')
   # Exhaustive uncertain prefix truth table; 500 tuples + explicit out-of-range.
   for ph in itertools.product(range(2),range(5),range(5),range(5),range(2)):
    b=AQ.expected(bfd,afd,n,tok,8,ph);verify(exe,bfd,afd,n,tok,8<<8,b,10 if phase_valid(8,ph) else 9)
   ok('500 exhaustive uncertain-phase tuples; only nine permitted')
   for code in (0,3,9,12,13):
    baseline=AQ.FULL if code==0 else AQ.ZERO
    for i in range(5):
     for v in (0,1,2,3,4,5,0xffffffff):
      ph=list(baseline);ph[i]=v;ph=tuple(ph);b=AQ.expected(bfd,afd,n,tok,code,ph)
      verify(exe,bfd,afd,n,tok,code<<8,b,(0 if code==0 else 10) if phase_valid(code,ph) else 9)
   for i in range(5):
    for v in (5,0xffffffff):
     ph=[1,4,4,4,0];ph[i]=v;verify(exe,bfd,afd,n,tok,8<<8,AQ.expected(bfd,afd,n,tok,8,ph),9)
   ok('success and every pre-admission status phase-field mutations, overflow refused')
   for off,v in ((40,struct.pack('<I',0)),(40,struct.pack('<I',65)),(80,b'.'),(80,b'\xff'),(81,b'/'),(81,b'\0'),(86,b'x'),(143,b'x')):
    verify(exe,bfd,afd,n,tok,0,edit(raw,off,v),9)
   verify(exe,bfd,afd,n,tok,0,edit(raw,64,raw[48:64]),9)
   ok('rehashed name grammar padding and identical directory identity invalid')
   for wrong in ('0'*64,'f'*64):verify(exe,bfd,afd,n,wrong,0,raw,13)
   verify(exe,bfd,afd,'other',tok,0,raw,13)
   verify(exe,afd,bfd,n,tok,0,raw,13)
   verify(exe,bfd,afd,n,tok,0,edit(raw,48,bytes([raw[48]^1])),13)
   verify(exe,bfd,afd,n,tok,0,edit(raw,144,bytes([raw[144]^1])),13)
   ok('valid rehashed receipt still refuses unexpected token name or directory identities')
   for v in (1,9,137,0x7f,0xffff,0x137f,1<<8,8<<8,14<<8,255<<8):verify(exe,bfd,afd,n,tok,v,raw,13)
   for s in ('','00','01','-1','+1','65536','9999999999999999','1x',' 0'):
    verify(exe,bfd,afd,n,tok,s,raw,1)
   ok('raw wait semantics reject signals stopped continued delivery failure and wrong normal status')
   for badname in ('','../bundle','a'*65,'.','a/b'):
    verify(exe,bfd,afd,badname,tok,0,raw,1)
   for badtok in ('','a'*63,'a'*65,'A'*64,'g'*64):
    verify(exe,bfd,afd,n,badtok,0,raw,1)
   verify(exe,bfd,bfd,n,tok,0,raw,1);verify(exe,bfd,None,n,tok,0,raw,1)
   ok('strict argument and authority preflight')
   # Actual producer status 3, 8 at each sync, 9, 12 and 13.
   st,b=produce(bfd,afd,n,tok,3,preexec=AI.reject(73));verify(exe,bfd,afd,n,tok,st,b,10)
   for i,fd in enumerate((3,5,6,4),1):
    st,b=produce(bfd,afd,n,tok,8,(1,i,i-1,i-1,0),preexec=AI.reject(74,16,fd));verify(exe,bfd,afd,n,tok,st,b,10)
   fcntl.flock(afd,fcntl.LOCK_SH|fcntl.LOCK_NB)
   try:st,b=produce(bfd,afd,n,tok,12);verify(exe,bfd,afd,n,tok,st,b,10)
   finally:fcntl.flock(afd,fcntl.LOCK_UN)
   wrong='0'*64;st,b=produce(bfd,afd,n,wrong,13);verify(exe,bfd,afd,n,wrong,st,b,10)
   AJ.place(q,b'bad');st,b=produce(bfd,afd,n,tok,9);verify(exe,bfd,afd,n,tok,st,b,10)
   ok('actual producer non-success raw status and phase evidence admitted independently')
   install();tok=fresh();h=AQ.Barrier(producer,[n,tok],bfd,afd,60)
   try:
    os.kill(h.pid,signal.SIGKILL);_,st=os.waitpid(h.pid,0);h.reaped=True;assert os.WIFSIGNALED(st)
    b=os.read(h.rd,65536);assert b==AQ.expected(bfd,afd,n,tok,0,AQ.FULL);verify(exe,bfd,afd,n,tok,st,b,13)
   finally:h.close()
   ok('actual SIGKILL after full receipt before exit rejects otherwise valid success')
   st,b=produce(bfd,afd,n,tok,14,preexec=AI.reject(1,16,1));verify(exe,bfd,afd,n,tok,st,b,9)
   ok('actual producer output failure supplies no receipt and cannot be accepted')
   st,raw=produce(bfd,afd,n,tok)
   # No fsync or target content read by verifier; historical receipt remains
   # syntactically/contextually consistent even after files disappear.
   q.unlink();r.unlink();verify(exe,bfd,afd,n,tok,st,raw,preexec=AI.reject(74,trap=True))
   ok('read-only historical report consistency, no target-state or execution authentication claim')
   # FDs retain same identities after rename; other directory refuses.
   moved=d.with_name('moved');d.rename(moved);d.mkdir(mode=0o700);fd2=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
   try:verify(exe,bfd,afd,n,tok,st,raw);verify(exe,fd2,afd,n,tok,st,raw,13)
   finally:os.close(fd2);d.rmdir();moved.rename(d)
   ok('explicit directory identity survives rename, replacement refused')
   d.chmod(0o770)
   try:verify(exe,bfd,afd,n,tok,st,raw,1)
   finally:d.chmod(0o700)
   f=Path(t)/'receipt';AJ.place(f,raw);fd=os.open(f,os.O_RDONLY)
   try:verify(exe,bfd,afd,n,tok,st,raw,source=fd)
   finally:os.close(fd)
   ok('actual regular input and directory permission preflight')
   for trailing in (False,True):
    rd,wr=os.pipe();pid=os.fork()
    if pid==0:
     try:
      os.close(rd)
      for i in range(0,208,11):os.write(wr,raw[i:i+11]);time.sleep(.002)
      if trailing:time.sleep(.04);os.write(wr,b'x')
      os.close(wr);os._exit(0)
     except BaseException:os._exit(111)
    os.close(wr)
    try:verify(exe,bfd,afd,n,tok,st,raw,9 if trailing else 0,source=rd)
    finally:os.close(rd);_,s=os.waitpid(pid,0);assert s==0
   ok('real fragmented pipe input accepted only after exact EOF; delayed trailing byte refused')
   rd,wr=os.pipe()
   try:
    flags=fcntl.fcntl(rd,fcntl.F_GETFL)|os.O_NONBLOCK;fcntl.fcntl(rd,fcntl.F_SETFL,flags)
    verify(exe,bfd,afd,n,tok,st,raw,1,source=rd);assert fcntl.fcntl(rd,fcntl.F_GETFL)==flags
   finally:os.close(rd);os.close(wr)
   AO.AN.AL.regular_output(exe,[n,tok,str(st)],bfd,afd,Path(t)/'stdout')
   ok('nonblocking input and regular output refused, borrowed flags unchanged')
   for nr in (0,436,13):verify(exe,bfd,afd,n,tok,st,raw,3,preexec=AI.reject(nr))
   verify(exe,bfd,afd,n,tok,st,raw,3,preexec=AI.reject(1,16,1))
   ok('read descriptor-closure signal-setup and report-write I/O failures suppressed')
   # Max-length name, both native report selectors and row limits.
   n='z'*64;q=d/n;r=a/n
   for mode in ('summary','profile'):
    for vals in ([],[(999999,123456,345678)]*3120):
     install(mode,vals);tok=AO.token(d,a,n);st,b=produce(bfd,afd,n,tok);verify(exe,bfd,afd,n,tok,st,b)
   ok('maximum name and both actual selectors at zero and 3120 rows')
  finally:os.close(bfd);os.close(afd)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
