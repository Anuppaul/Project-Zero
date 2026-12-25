"""Functional native SDK acceptance; independent OS/byte oracle, no comparative benchmarks."""
import csv,errno,fcntl,hashlib,importlib.util,os,random,signal,struct,subprocess as sp,sys,tempfile,threading,time
from pathlib import Path
from services import R,NAMES,entries,metadata
from fixtures import evidence,digest,build_caller,wire,base_entries,pack
MAX=65536
SDK=R.parent/'r26a/pz-sdk';CORE=R.parent/'r25g/pz-core'
sys.path.insert(0,str(R.parent/'r26a'))
spec=importlib.util.spec_from_file_location('sdk_reference',R.parent/'r26a/reference.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
sys.path.pop(0)
def pin(req):return digest(req[40:40+struct.unpack_from('<I',req,12)[0]]).hex()
def flip(b,i):
 x=bytearray(b);x[i]^=1;return bytes(x)
def alter(b,i,v):
 x=bytearray(b);struct.pack_into('<I',x,i,v);return bytes(x)
def hdr(op,fd=0,n=0,off=0,events=0):return struct.pack('<IiQqII',op,fd,n,off,events,0)
def relay(mode,src,dst,n,ms=100,so=0,do=0):return struct.pack('<8s6I2Q',b'PZIOREQ1',mode,src,dst,n,ms,0,so,do)
def main(dest):
 rows=[]
 def ok(label,impl='native + independent syscall/byte oracle'):rows.append((label,impl,'PASS'))
 fs=evidence()
 for name,b in fs.items():assert (R/'fixtures'/name).read_bytes()==b,name;ok('frozen '+name,'independent explicit record oracle')
 for id,v,b,a,k in entries():
  name=NAMES[id];assert (R/'fixtures'/f'{name}.bin').read_bytes()==b and bytes.fromhex((R/'fixtures'/f'{name}.hex').read_text())==b;ok('exact literal component '+name,'literal bytes')
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);jail=t/'jail';jail.mkdir()
  for name,src in [('sdk',SDK),('core',CORE)]:
   f=jail/name;f.write_bytes(src.read_bytes());f.chmod(0o700)
  def iso(name,args,data=b'',fds=()):
   return sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,'/'+name,*args],input=data,capture_output=True,pass_fds=tuple(fds),timeout=25,cwd=jail)
  for name in ('relay','probe'):
   req=fs[name+'.pzs'];code,want=ref.build(pin(req),req);assert (code,want)==(0,fs[name+'.elf'])
   p=iso('sdk',[pin(req)],req);assert (p.returncode,p.stdout,p.stderr)==(0,want,b'');ok(name+' SDK native build','isolated no libraries/procfs')
   f=jail/name;f.write_bytes(p.stdout);f.chmod(0o700)
   p=iso('core',['inspect'],want);assert p.returncode==0;ok(name+' Core inspect','frozen native Core')
   p=iso('core',['encode'],want);assert p.returncode==0;q=iso('core',['decode'],p.stdout);assert (q.returncode,q.stdout,q.stderr)==(0,want,b'');ok(name+' Core representation','frozen native Core')
  raw=fs['relay.pzs'];cl=struct.unpack_from('<I',raw,12)[0];desc=40+cl
  for label,b,expected in [('wrong service ID',alter(raw,desc+56,999),6),('wrong ABI',alter(raw,desc+60,2),6),('wrong class',alter(raw,desc+76,1),6),('wrong digest',flip(raw,desc+80),6),('wrong literal digest',flip(raw,desc+24),7),('bad entry',alter(raw,24,999),8),('unused catalog bytes changed',flip(raw,40+24+56*11),5)]:
   code,want=ref.build(pin(b),b);assert code==expected,(label,code,expected);p=iso('sdk',[pin(b)],b);assert (p.returncode,p.stdout,p.stderr)==(code,want,b'');ok(label)
  p=iso('sdk',['0'*64],raw);assert (p.returncode,p.stdout,p.stderr)==(4,b'',b'');ok('wrong independent pin')
  prior=(R.parent/'r26a/fixtures/v10.pzs').read_bytes();p=iso('sdk',[pin(prior)],prior);assert (p.returncode,p.stdout,p.stderr)==(0,(R.parent/'r26a/fixtures/v10.elf').read_bytes(),b'');ok('R26-A catalog compatibility','frozen selector')
  p=iso('core',['build'],(R.parent/'r25g/fixtures/forward.pzir').read_bytes());assert (p.returncode,p.stdout,p.stderr)==(0,(R.parent/'r25g/fixtures/streamdigest-v2.elf').read_bytes(),b'');ok('R25-G Core compatibility','frozen native Core')
  def probe(label,op,fd=0,n=0,off=0,events=0,want=None,data=b'',fds=()):
   p=iso('probe',[],hdr(op,fd,n,off,events),fds);assert (p.returncode,p.stderr)==(0,b'R'),(label,p.returncode,p.stderr)
   val,count=struct.unpack_from('<qQ',p.stdout);assert count==0 and p.stdout[16:]==data,(label,val,count,p.stdout[16:80])
   if want is not None:assert val==want,(label,val,want)
   ok(label,'isolated linked service caller');return val
  for i in range(5):
   start=time.monotonic_ns();v=probe('monotonic bracket '+str(i),104);end=time.monotonic_ns();assert start<=v<=end,(start,v,end)
  for kind in (100,101,102,103):
   probe('negative fd '+str(kind),kind,-1,1,want=-errno.EBADF)
   probe('oversize length '+str(kind),kind,999999,MAX+1,want=-errno.EINVAL)
   probe('zero length no syscall '+str(kind),kind,999999,0,want=0)
   probe('bad positive fd '+str(kind),kind,999999,1,want=-errno.EBADF)
  for kind in (102,103):
   probe('negative offset '+str(kind),kind,999999,1,-1,want=-errno.EINVAL)
   probe('offset overflow '+str(kind),kind,999999,1,0x7fffffffffffffff,want=-errno.EINVAL)
  with tempfile.TemporaryFile() as f:
   f.write(b'0123456789');f.flush();f.seek(3);fd=f.fileno()
   probe('read_some actual position',100,fd,3,want=3,data=b'345',fds=[fd]);assert f.tell()==6
   probe('pread leaves fd position',102,fd,4,1,want=4,data=b'1234',fds=[fd]);assert f.tell()==6
   probe('pread short EOF',102,fd,8,8,want=2,data=b'89',fds=[fd]);assert f.tell()==6
   probe('pread EOF',102,fd,8,10,want=0,fds=[fd]);assert f.tell()==6
   probe('pwrite exact offset',103,fd,3,1,want=3,fds=[fd]);assert f.tell()==6 and os.pread(fd,10,0)==b'0'+b'\xa5'*3+b'456789'
   probe('write all at current offset',101,fd,2,want=2,fds=[fd]);assert f.tell()==8 and os.pread(fd,10,0)==b'0'+b'\xa5'*3+b'45'+b'\xa5'*2+b'89'
   probe('pwrite sparse offset',103,fd,2,12,want=2,fds=[fd]);assert f.tell()==8 and os.pread(fd,4,10)==b'\0\0\xa5\xa5'
   f.seek(14);probe('read EOF',100,fd,3,want=0,fds=[fd])
  path=t/'append';path.write_bytes(b'preserve')
  fd=os.open(path,os.O_WRONLY|os.O_APPEND)
  try:probe('pwrite append refused',103,fd,2,0,want=-errno.EINVAL,fds=[fd]);assert path.read_bytes()==b'preserve'
  finally:os.close(fd)
  fd=os.open('/dev/full',os.O_WRONLY)
  try:probe('write full device',101,fd,8,want=-errno.ENOSPC,fds=[fd])
  finally:os.close(fd)
  fd=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
  try:probe('directory read refusal',100,fd,1,want=-errno.EISDIR,fds=[fd])
  finally:os.close(fd)
  r,w=os.pipe()
  try:
   os.set_blocking(r,False);probe('nonblocking read EAGAIN',100,r,1,want=-errno.EAGAIN,fds=[r])
   probe('pread pipe ESPIPE',102,r,1,0,want=-errno.ESPIPE,fds=[r])
   probe('pwrite pipe ESPIPE',103,w,1,0,want=-errno.ESPIPE,fds=[w])
   probe('poll not ready expired',105,r,off=0,events=1,want=0,fds=[r])
   deadline=time.monotonic_ns()+60000000;probe('absolute deadline timeout',105,r,off=deadline,events=1,want=0,fds=[r]);assert time.monotonic_ns()>=deadline
   probe('poll invalid events',105,r,off=0,events=2,want=-errno.EINVAL,fds=[r])
   probe('poll invalid negative deadline',105,r,off=-1,events=1,want=-errno.EINVAL,fds=[r])
   probe('poll horizon refusal',105,r,off=time.monotonic_ns()+61000000000,events=1,want=-errno.EINVAL,fds=[r])
   os.write(w,b'abc');v=probe('poll readable past deadline',105,r,off=0,events=1,fds=[r]);assert v&1
   v=probe('poll writable',105,w,off=0,events=4,fds=[w]);assert v&4
   probe('pipe short read',100,r,10,want=3,data=b'abc',fds=[r])
   os.close(w);w=-1;v=probe('poll EOF hangup',105,r,off=0,events=1,fds=[r]);assert v&16
   probe('pipe EOF',100,r,10,want=0,fds=[r])
  finally:os.close(r);os.close(w) if w>=0 else None
  probe('poll fd negative',105,-1,off=0,events=1,want=-errno.EBADF)
  probe('poll invalid positive fd',105,999999,off=0,events=1,want=-errno.EBADF)
  # A nonblocking write_all may have partial side effects before EAGAIN; verify actual pipe bytes.
  r,w=os.pipe()
  try:
   cap=fcntl.fcntl(w,fcntl.F_GETPIPE_SZ);assert cap>=4096;os.set_blocking(w,False)
   pre=cap-4096
   if pre:assert os.write(w,b'Z'*pre)==pre
   probe('nonblocking write partial then EAGAIN',101,w,MAX,want=-errno.EAGAIN,fds=[w])
   os.close(w);w=-1;chunks=[]
   while True:
    b=os.read(r,65536)
    if not b:break
    chunks.append(b)
   assert b''.join(chunks)==b'Z'*pre+b'\xa5'*4096;ok('partial write side effects exact','pipe bytes')
  finally:os.close(r);os.close(w) if w>=0 else None
  # Real independent linked application using granted file/pipe descriptors.
  def relaycase(label,data,fds,want,code=0):
   p=iso('relay',[],data,fds);assert (p.returncode,p.stdout,p.stderr)==(code,struct.pack('<Q',want) if code==0 else b'',b''),(label,p.returncode,p.stdout,p.stderr);ok(label,'isolated NativeRelay')
  rng=random.Random(2602)
  with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as dst:
   content=rng.randbytes(MAX);src.write(content);src.flush();src.seek(7);dst.seek(11);sf,df=src.fileno(),dst.fileno()
   expected=bytearray()
   cases=[(0,MAX,0),(MAX-2,5,9),(MAX,10,4),(1,2,MAX+20)]+[(rng.randrange(MAX+5),rng.randrange(1,MAX+1),rng.randrange(MAX)) for _ in range(40)]
   for i,(so,n,do) in enumerate(cases):
    b=content[so:so+n];relaycase(f'range {i}',relay(2,sf,df,n,100,so,do),[sf,df],len(b))
    if b:
     if len(expected)<do+len(b):expected.extend(bytes(do+len(b)-len(expected)))
     expected[do:do+len(b)]=b
    assert os.pread(df,len(expected)+1,0)==expected and (src.tell(),dst.tell())==(7,11)
   good=relay(2,sf,df,1)
   for label,b in [('empty',b''),('short',good[:-1]),('trailing',good+b'x'),('magic',flip(good,0)),('mode',alter(good,8,3)),('fd stdin',alter(good,12,0)),('fd alias',alter(good,16,sf)),('zero length',alter(good,20,0)),('too big',alter(good,20,MAX+1)),('timeout max',alter(good,24,60001)),('reserved',alter(good,28,1)),('source offset overflow',good[:32]+struct.pack('<Q',0x7fffffffffffffff)+good[40:]),('dest offset negative',good[:40]+struct.pack('<Q',0xffffffffffffffff))]:
    relaycase('invalid '+label,b,[sf,df],0,2)
   assert os.pread(df,len(expected)+1,0)==expected
   relaycase('source invalid fd',relay(2,999999,df,1),[df],0,3)
   relaycase('destination invalid fd',relay(2,sf,999999,1),[sf],0,3)
  with tempfile.TemporaryFile() as dst:
   r,w=os.pipe()
   try:
    os.write(w,b'abcdef');relaycase('stream ready bounded chunk',relay(1,r,dst.fileno(),3),[r,dst.fileno()],3);assert os.pread(dst.fileno(),3,0)==b'abc'
    relaycase('stream next chunk',relay(1,r,dst.fileno(),9),[r,dst.fileno()],3);assert os.pread(dst.fileno(),6,0)==b'abcdef'
    relaycase('stream timeout no data',relay(1,r,dst.fileno(),9,30),[r,dst.fileno()],0,4);assert os.pread(dst.fileno(),6,0)==b'abcdef'
    os.close(w);w=-1;relaycase('stream EOF zero',relay(1,r,dst.fileno(),9),[r,dst.fileno()],0)
    relaycase('stream offsets refused',relay(1,r,dst.fileno(),3,100,1),[r,dst.fileno()],0,2)
   finally:os.close(r);os.close(w) if w>=0 else None
  # Actual direct reviewed probe signal interruption: readiness marker establishes handler installed.
  def begin(op,fd,n=0,off=0,events=0):
   p=sp.Popen([jail/'probe'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(fd,))
   p.stdin.write(hdr(op,fd,n,off,events));p.stdin.close();assert p.stderr.read(1)==b'R'
   return p
  def finish(p,want,data=b''):
   out=p.stdout.read();err=p.stderr.read();assert p.wait(timeout=10)==0 and not err
   val,count=struct.unpack_from('<qQ',out);assert val==want and count>=1 and out[16:]==data,(val,count,len(out))
  r,w=os.pipe()
  try:
   p=begin(100,r,3);time.sleep(.03);os.kill(p.pid,signal.SIGUSR1);time.sleep(.02);os.write(w,b'xyz');finish(p,3,b'xyz');ok('signal-interrupted read resumes','direct reviewed native probe')
   deadline=time.monotonic_ns()+200000000;p=begin(105,r,off=deadline,events=1);time.sleep(.03);os.kill(p.pid,signal.SIGUSR1);finish(p,0);assert time.monotonic_ns()>=deadline;ok('signal-interrupted wait retains deadline','direct reviewed native probe')
   deadline=time.monotonic_ns()+1000000000;p=begin(105,r,off=deadline,events=1);time.sleep(.03);os.kill(p.pid,signal.SIGUSR1);os.write(w,b'!');finish(p,1);os.read(r,1);ok('signal-interrupted wait readiness','direct reviewed native probe')
  finally:os.close(r);os.close(w)
  r,w=os.pipe()
  try:
   cap=fcntl.fcntl(w,fcntl.F_GETPIPE_SZ);assert os.write(w,b'Z'*cap)==cap
   p=begin(101,w,8192);time.sleep(.03);os.kill(p.pid,signal.SIGUSR1);chunks=[];remaining=cap+8192
   while remaining:
    b=os.read(r,remaining);assert b;chunks.append(b);remaining-=len(b)
   finish(p,8192);assert b''.join(chunks)==b'Z'*cap+b'\xa5'*8192;ok('signal-interrupted write resumes all bytes','direct reviewed native probe')
  finally:os.close(r);os.close(w)
  r,w=os.pipe();os.close(r)
  try:
   p=sp.run([jail/'probe'],input=hdr(101,w,3),pass_fds=(w,),capture_output=True,restore_signals=False,timeout=10);assert (p.returncode,p.stderr)==(0,b'R') and struct.unpack_from('<q',p.stdout)[0]==-errno.EPIPE;ok('ignored SIGPIPE returns EPIPE','direct reviewed native probe')
  finally:os.close(w)
  assert {p.name for p in jail.iterdir()}=={'sdk','core','relay','probe'};ok('isolated SDK/relays no scratch files','native')
 with open(dest,'w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(sys.argv[1])
