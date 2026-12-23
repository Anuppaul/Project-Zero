"""Independent binary wire oracle; conventional comparison and native fixtures."""
import pathlib,sys,socket,subprocess as sp,tempfile,struct,time,random,concurrent.futures,os
R=pathlib.Path(__file__).resolve().parent;MAX=1048576
BUILDS=('native','dynamic','static')
def exe(build,role,cd=None):
 return R/role if build=='native' else pathlib.Path(cd)/f'{build}-{role}'
def fnv(d):
 h=14695981039346656037
 for b in d:h=((h^b)*1099511628211)&0xffffffffffffffff
 return h
def header(n,kind=1):return b'PZE1'+bytes((1,kind,0,0))+struct.pack('<Q',n)
def receipt(d):return header(len(d),2)+struct.pack('<Q',fnv(d))
def readall(s):
 s.settimeout(3);out=bytearray()
 while True:
  x=s.recv(65536)
  if not x:return bytes(out)
  out.extend(x)
def stop(*ps):
 for p in ps:
  if p and p.poll() is None:p.kill();p.wait()
def pair(cb,sb,d,cd=None,mode=None):
 with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as sink,tempfile.TemporaryFile() as ack:
  src.write(d);src.seek(0)
  a,b=socket.socketpair();x=y=None
  try:
   with a,b:
    x=sp.Popen([exe(sb,'server',cd),str(a.fileno())]+([mode] if sb=='native' and mode else []),pass_fds=[a.fileno()],stdout=sink)
    y=sp.Popen([exe(cb,'client',cd),str(b.fileno())]+([mode] if cb=='native' and mode else []),pass_fds=[b.fileno()],stdin=src,stdout=ack)
    a.close();b.close()
    assert y.wait(timeout=4)==x.wait(timeout=4)==0,(cb,sb,len(d),y.returncode,x.returncode)
   sink.seek(0);ack.seek(0);assert sink.read()==d and ack.read()==receipt(d)
  finally:stop(x,y)
def server_case(build,wire,expected,cd=None,fragment=False):
 a,b=socket.socketpair();p=None
 try:
  with a,b,tempfile.TemporaryFile() as sink:
   p=sp.Popen([exe(build,'server',cd),str(a.fileno())],pass_fds=[a.fileno()],stdout=sink);a.close()
   try:
    if fragment:
     for i in range(0,len(wire),7):b.sendall(wire[i:i+7])
    else:b.sendall(wire)
    b.shutdown(socket.SHUT_WR)
   except (BrokenPipeError,ConnectionResetError):pass
   try:r=readall(b)
   except ConnectionResetError:r=b''
   assert p.wait(timeout=4)==(0 if expected is not None else 1),(build,wire[:16],p.returncode)
   sink.seek(0);assert sink.read()==(expected if expected is not None else b'')
   assert r==(receipt(expected) if expected is not None else b'')
 finally:stop(p)
def client_case(build,d,response,ok,cd=None):
 a,b=socket.socketpair();p=None
 try:
  with a,b,tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as ack:
   src.write(d);src.seek(0);p=sp.Popen([exe(build,'client',cd),str(a.fileno())],pass_fds=[a.fileno()],stdin=src,stdout=ack);a.close()
   assert readall(b)==header(len(d))+d
   try:b.sendall(response);b.shutdown(socket.SHUT_WR)
   except (BrokenPipeError,ConnectionResetError):pass
   assert p.wait(timeout=4)==(0 if ok else 1)
   ack.seek(0);assert ack.read()==(receipt(d) if ok else b'')
 finally:stop(p)
def deadline(build,cd=None):
 # Complete header & first chunk, then insufficient data despite progress; no stdout.
 a,b=socket.socketpair();p=None
 try:
  with a,b,tempfile.TemporaryFile() as sink:
   t=time.monotonic();p=sp.Popen([exe(build,'server',cd),str(a.fileno())],pass_fds=[a.fileno()],stdout=sink);a.close()
   b.sendall(header(8192)+b'x'*4096);time.sleep(.65);b.sendall(b'y')
   assert p.wait(timeout=3)==1;elapsed=time.monotonic()-t;assert .9<=elapsed<1.6,elapsed
   sink.seek(0);assert sink.read()==b''
 finally:stop(p)
 # Backpressure: peer does not read large client payload.
 a,b=socket.socketpair();p=None
 try:
  with a,b,tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as ack:
   src.write(b'z'*MAX);src.seek(0);t=time.monotonic()
   p=sp.Popen([exe(build,'client',cd),str(a.fileno())],pass_fds=[a.fileno()],stdin=src,stdout=ack);a.close()
   assert p.wait(timeout=3)==1;elapsed2=time.monotonic()-t;assert .9<=elapsed2<1.6,elapsed2
   ack.seek(0);assert ack.read()==b''
 finally:stop(p)
 # Complete response without EOF must still expire.
 a,b=socket.socketpair();p=None
 try:
  with a,b,tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as ack:
   src.write(b'a');src.seek(0);t=time.monotonic()
   p=sp.Popen([exe(build,'client',cd),str(a.fileno())],pass_fds=[a.fileno()],stdin=src,stdout=ack);a.close()
   assert readall(b)==header(1)+b'a';b.sendall(receipt(b'a'))
   assert p.wait(timeout=3)==1;elapsed3=time.monotonic()-t;assert .9<=elapsed3<1.6,elapsed3
   ack.seek(0);assert ack.read()==b''
 finally:stop(p)
 return elapsed,elapsed2,elapsed3
def oversize(build,cd=None):
 a,b=socket.socketpair();p=None
 try:
  with a,b,tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as ack:
   src.write(b'x'*(MAX+1));src.seek(0)
   p=sp.Popen([exe(build,'client',cd),str(a.fileno())],pass_fds=[a.fileno()],stdin=src,stdout=ack);a.close()
   assert p.wait(timeout=3)==1;assert readall(b)==b'';ack.seek(0);assert ack.read()==b''
 finally:stop(p)
def invalidfd(build,cd=None):
 # Wrong transport and unconnected descriptors, before application output.
 for a,b in (socket.socketpair(type=socket.SOCK_DGRAM),):
  with a,b:
   p=sp.run([exe(build,'server',cd),str(a.fileno())],pass_fds=[a.fileno()],capture_output=True,timeout=3);assert p.returncode==1 and p.stdout==b''
 for args in ([],['2'],['-3'],['2147483648'],['00000000003'],['3x']):
  p=sp.run([exe(build,'server',cd),*args],capture_output=True,timeout=3);assert p.returncode==1 and p.stdout==b''
def local_failures(build,cd=None):
 # Sink write failure must not acknowledge an accepted frame.
 a,b=socket.socketpair();p=None
 try:
  with a,b,open('/dev/full','wb') as sink:
   p=sp.Popen([exe(build,'server',cd),str(a.fileno())],pass_fds=[a.fileno()],stdout=sink);a.close()
   b.sendall(header(1)+b'x');b.shutdown(socket.SHUT_WR);assert readall(b)==b'' and p.wait(timeout=3)==1
 finally:stop(p)
 # Directory read error: no request or receipt emitted.
 a,b=socket.socketpair();p=None;fd=os.open(R,os.O_RDONLY|os.O_DIRECTORY)
 try:
  with a,b:
   p=sp.Popen([exe(build,'client',cd),str(a.fileno())],pass_fds=[a.fileno()],stdin=fd,stdout=sp.PIPE);a.close()
   assert p.communicate(timeout=3)[0]==b'' and p.returncode==1 and readall(b)==b''
 finally:stop(p);os.close(fd)
def suite(build,cd=None):
 rng=random.Random(2206)
 sizes=(0,1,7,63,4095,4096,4097,8191,65536,MAX-1,MAX)
 for n in sizes:pair(build,build,rng.randbytes(n),cd)
 d=b'abc\0def'*23;good=header(len(d))+d;r=receipt(d)
 server_case(build,good,d,cd,True);client_case(build,d,r,True,cd)
 requests=[good[:i] for i in (0,1,4,8,15,16,len(good)-1)]+[good+b'x',header(MAX+1),header(2**64-1)]
 for i in (0,4,5,6,7):
  q=bytearray(good);q[i]^=1;requests.append(bytes(q))
 replies=[r[:i] for i in (0,1,8,16,23)]+[r+b'x']
 for i in (0,4,5,6,7,8,16,23):
  q=bytearray(r);q[i]^=1;replies.append(bytes(q))
 for q in requests:server_case(build,q,None,cd)
 for q in replies:client_case(build,d,q,False,cd)
 invalidfd(build,cd);oversize(build,cd);local_failures(build,cd)
 print(build,11,'boundary pairs; 2 independent valid wire cases;',len(requests)+len(replies),'malformed wire cases; 7 invalid descriptor/arg; oversized source and 2 local I/O failures rejected',flush=True)
 print(build,'3 deadline cases',*(round(x,6) for x in deadline(build,cd)),flush=True)
if __name__=='__main__':
 cd=sys.argv[1] if len(sys.argv)>1 else None
 boot=(R.parent/'r22d2'/'bootstrap.bin').read_bytes()
 assert all((R/name).read_bytes().endswith(boot) for name in ('client','server'))
 print('both native ELF images embed identical frozen R22-D2 bootstrap',flush=True)
 builds=BUILDS if cd else ('native',)
 for b in builds:suite(b,cd)
 if cd:
  for cb in builds:
   for sb in builds:
    if cb!=sb:pair(cb,sb,bytes(range(256))*257,cd)
  print('6 mixed-build cross-pairs passed',flush=True)
 for mode in ('b','f'):pair('native','native',b'\0\xff'*32769,cd,mode)
 print('2 native required-bound and forced-fallback pairs passed',flush=True)
 # All 8 connections active concurrently, with a separate malformed peer.
 jobs=[random.Random(i).randbytes(65536+i*8192) for i in range(8)]
 with concurrent.futures.ThreadPoolExecutor(max_workers=9) as pool:
  fs=[pool.submit(pair,'native','native',d,cd,'b') for d in jobs]
  fs.append(pool.submit(server_case,'native',header(3)+b'bad!',None,cd))
  for f in fs:f.result()
 print('8 concurrent independent native transfers and 1 isolated malformed peer passed',flush=True)
