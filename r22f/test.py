"""Independent PZE1 oracle and live same-process fairness tests."""
import pathlib,sys,socket,subprocess as sp,tempfile,struct,time,random,concurrent.futures,ctypes as C,mmap,os
R=pathlib.Path(__file__).resolve().parent;MAX=1048576;BUILDS=('native','dynamic','static')
def exe(build,cd=None):return R/'server' if build=='native' else pathlib.Path(cd)/build
def header(n,kind=1):return b'PZE1'+bytes((1,kind,0,0))+struct.pack('<Q',n)
def fnv(d):
 h=14695981039346656037
 for b in d:h=((h^b)*1099511628211)&0xffffffffffffffff
 return h
def receipt(d):return header(len(d),2)+struct.pack('<Q',fnv(d))
def record(i,d,ack):
 return struct.pack('<IIQQ',i,1 if d is None else 0,0 if d is None else len(d),0 if d is None else struct.unpack_from('<Q',ack,16)[0])+(d or b'')
def readall(s):
 s.settimeout(3);out=bytearray()
 try:
  while x:=s.recv(65536):out.extend(x)
 except ConnectionResetError:pass
 return bytes(out)
def send(s,wire,fragment=False):
 try:
  if fragment:
   for i in range(0,len(wire),7):s.sendall(wire[i:i+7])
  else:s.sendall(wire)
  s.shutdown(socket.SHUT_WR)
 except (BrokenPipeError,ConnectionResetError):pass
def launch(build,pairs,out,cd=None):
 p=sp.Popen([exe(build,cd),*[str(a.fileno()) for a,b in pairs]],pass_fds=[a.fileno() for a,b in pairs],stdout=out)
 for a,b in pairs:a.close()
 return p
def stop(p):
 if p and p.poll() is None:p.kill();p.wait()
def batch(build,cases,cd=None,fragment=False):
 # cases are (wire, expected body or None); compute hash before spawning.
 acks=[receipt(d) if d is not None else b'' for w,d in cases]
 want=b''.join(record(i,d,acks[i]) for i,(w,d) in enumerate(cases));pairs=[socket.socketpair() for _ in cases];p=None
 try:
  with tempfile.TemporaryFile() as out,concurrent.futures.ThreadPoolExecutor(max_workers=len(cases)) as pool:
   p=launch(build,pairs,out,cd)
   def peer(i):
    b=pairs[i][1];send(b,cases[i][0],fragment);assert readall(b)==acks[i],(build,i)
   for f in [pool.submit(peer,i) for i in range(len(cases))]:f.result(timeout=4)
   assert p.wait(timeout=4)==int(any(d is None for w,d in cases));out.seek(0);assert out.read()==want
 finally:
  stop(p)
  for a,b in pairs:a.close();b.close()
def fairness(build,cd=None):
 # Slow incomplete body and outbound-full receipt must not delay two healthy peers; malformed isolated.
 pairs=[socket.socketpair() for _ in range(5)];p=None
 # Pre-fill outbound socket before adoption. Track filler; do not drain until expiry.
 a,b=pairs[1];a.setblocking(False);filler=0
 while True:
  try:filler+=a.send(b'X'*4096)
  except BlockingIOError:break
 assert filler>0
 good=b'\x00abc'*1024;ack=receipt(good)
 try:
  with tempfile.TemporaryFile() as out:
   t=time.monotonic();p=launch(build,pairs,out,cd)
   pairs[0][1].sendall(header(4097)+b'x'*4096)
   send(pairs[1][1],header(0))
   send(pairs[2][1],header(1)+b'extra')
   for i in (3,4):
    send(pairs[i][1],header(len(good))+good);assert readall(pairs[i][1])==ack
   fast=time.monotonic()-t;assert fast<.6,fast
   assert p.poll() is None
   assert p.wait(timeout=3)==1;elapsed=time.monotonic()-t;assert .9<=elapsed<1.6,elapsed
   assert readall(pairs[0][1])==b'' and readall(pairs[2][1])==b''
   assert readall(pairs[1][1])==b'X'*filler
   out.seek(0);assert out.read()==b''.join(record(i,None if i<3 else good,ack) for i in range(5))
 finally:
  stop(p)
  for a,b in pairs:a.close();b.close()
 print(build,'healthy completion',round(fast,6),'s; incomplete and outbound-full expiration',round(elapsed,6),'s')
def suite(build,cd=None):
 rng=random.Random(2207);sizes=(0,1,7,4095,4096,4097,65536,MAX-1,MAX)
 data=[rng.randbytes(n) for n in sizes]
 batch(build,[(header(len(d))+d,d) for d in data],cd)
 # Capacity: 16 simultaneous different binary clients, 1 MiB each.
 data=[bytes([i])*MAX for i in range(16)]
 batch(build,[(header(len(d))+d,d) for d in data],cd)
 data=[rng.randbytes(73+i) for i in range(4)]
 batch(build,[(header(len(d))+d,d) for d in data],cd,True)
 d=b'abc';good=header(len(d))+d
 malformed=[good[:i] for i in (0,1,4,8,15,16,len(good)-1)]+[good+b'x',header(MAX+1),header(2**64-1)]
 for i in (0,4,5,6,7):
  q=bytearray(good);q[i]^=1;malformed.append(bytes(q))
 batch(build,[(x,None) for x in malformed]+[(good,d)],cd)
 fairness(build,cd)
 # Descriptor rejection isolated from healthy session.
 a,b=socket.socketpair(type=socket.SOCK_DGRAM);c,e=socket.socketpair();p=None
 try:
  with tempfile.TemporaryFile() as out:
   p=launch(build,[(a,b),(c,e)],out,cd);send(e,good);assert readall(e)==receipt(d);assert p.wait(timeout=3)==1
   out.seek(0);assert out.read()==record(0,None,b'')+record(1,d,receipt(d))
 finally:
  stop(p)
  for x in (a,b,c,e):x.close()
 for args in ([],['2'],['-3'],['3','3'],['2147483648'],['3x'],[str(i) for i in range(3,20)]):
  p=sp.run([exe(build,cd),*args],capture_output=True,timeout=3);assert p.returncode==1 and p.stdout==b''
 print(build,'9 boundary + 16 maximum-size + 4 fragmented + 4 mixed healthy sessions; 15 malformed cases, 1 additional malformed peer and 2 stalled peers; 1 invalid transport isolated; 7 invocation rejections',flush=True)
def raw_tests():
 # Actual immutable SDK bootstrap loaded, kernel pointer compared to trusted oracle in prior milestone.
 libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];libc.mprotect.restype=C.c_int
 libc.munmap.argtypes=[C.c_void_p,C.c_size_t];libc.munmap.restype=C.c_int
 def maprx(d):
  m=mmap.mmap(-1,len(d),prot=3);m.write(d);p=C.addressof(C.c_char.from_buffer(m));assert libc.mprotect(p,len(d),5)==0;return m,p
 bootraw=(R.parent/'r22d2'/'bootstrap.bin').read_bytes();raw=(R/'engine.bin').read_bytes();im=(R/'server').read_bytes();assert im.endswith(raw+bootraw)
 bm,bp=maprx(bootraw);em,ep=maprx(raw)
 boot=C.CFUNCTYPE(C.c_void_p,C.c_void_p,C.c_int)(bp)
 maps=pathlib.Path('/proc/self/maps').read_text()
 vdso=int(next(l for l in maps.splitlines() if l.endswith('[vdso]')).split('-')[0],16)
 stack=(C.c_uint64*10)(1,1,0,0,6,4096,33,vdso,0,0)
 sdk=boot(C.addressof(stack),1);assert sdk
 offsets={k:int(v,16) for v,k in (l.split() for l in (R/'engine.map').read_text().splitlines())}
 init=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_size_t)(ep+offsets['engine.init'])
 step=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_int)(ep+offsets['engine.step'])
 page=mmap.PAGESIZE;gm=mmap.mmap(-1,page*2+MAX,prot=3);g=C.addressof(C.c_char.from_buffer(gm));assert libc.mprotect(g,page,0)==libc.mprotect(g+page+MAX,page,0)==0
 body=g+page
 sm=mmap.mmap(-1,page*3,prot=3);s=C.addressof(C.c_char.from_buffer(sm));assert libc.mprotect(s,page,0)==libc.mprotect(s+2*page,page,0)==0
 state=s+2*page-128;C.memset(state-8,0xa5,8)
 def phase(p):return struct.unpack_from('<I',C.string_at(p,128),32)[0]
 def pos(p):return struct.unpack_from('<I',C.string_at(p,128),36)[0]
 def drive(p):
  for _ in range(10000):
   q=step(p,sdk,1)
   if q>=5:return q
  raise AssertionError('no terminal')
 try:
  assert init(None,sdk,3,body,MAX)==-1 and init(state,sdk,3,body,MAX-1)==-1 and step(None,sdk,1)==6
  a,b=socket.socketpair()
  with a,b:
   assert init(state,sdk,a.fileno(),body,MAX)==0
   d=b'a'*4097;wire=header(len(d))+d
   b.sendall(wire[:3]);assert step(state,sdk,0)==0 and pos(state)==0
   assert step(state,sdk,1)==0 and pos(state)==3
   assert step(state,sdk,1)==0 and pos(state)==3 # EAGAIN no progress
   b.sendall(wire[3:]);b.shutdown(socket.SHUT_WR)
   assert drive(state)==5 and step(state,sdk,0)==5 and C.string_at(body,len(d))==d and readall(b)==receipt(d)
   assert C.string_at(state-8,8)==b'\xa5'*8
  # Independent staggered deadlines; a blocked older context must not expire newer.
  x,y=socket.socketpair();u,v=socket.socketpair();state2=C.create_string_buffer(128);body2=C.create_string_buffer(MAX)
  with x,y,u,v:
   assert init(state,sdk,x.fileno(),body,MAX)==0;time.sleep(.65)
   assert init(state2,sdk,u.fileno(),body2,MAX)==0;time.sleep(.42)
   assert step(state,sdk,0)==6 and step(state2,sdk,0)==0
   send(v,header(1)+b'Z');assert drive(state2)==5 and readall(v)==receipt(b'Z')
  # Corrupted offset must fail before reading outside guarded body.
  a,b=socket.socketpair()
  with a,b:
   assert init(state,sdk,a.fileno(),body,MAX)==0
   struct.pack_into('<I',sm,2*page-128+36,16)
   assert step(state,sdk,1)==6
  # Maximum body touches last byte before inaccessible guard. Send across steps rather than block.
  a,b=socket.socketpair()
  with a,b:
   assert init(state,sdk,a.fileno(),body,MAX)==0
   b.sendall(header(MAX));assert step(state,sdk,1)==1
   for i in range(MAX//4096):
    b.sendall(b'Q'*4096);assert step(state,sdk,1)==(2 if i==MAX//4096-1 else 1)
   b.shutdown(socket.SHUT_WR);assert drive(state)==5
   assert C.string_at(body+MAX-1,1)==b'Q' and C.string_at(state-8,8)==b'\xa5'*8 and readall(b)==receipt(b'Q'*MAX)
 finally:assert libc.munmap(sdk,page)==0
 print('raw ABI null/short capacity, no-ready, partial header, EAGAIN, terminal idempotence, independent staggered deadline, invalid offset and guarded maximum body passed')
if __name__=='__main__':
 cd=sys.argv[1] if len(sys.argv)>1 else None
 raw_tests()
 for b in BUILDS if cd else ('native',):suite(b,cd)
 # Existing R22-E clients interoperate with one multiplexed receiver; use input and receipt files.
 pairs=[socket.socketpair() for _ in range(4)];p=None;clients=[]
 try:
  with tempfile.TemporaryFile() as out:
   p=launch('native',pairs,out,cd);ds=[bytes([i])*8193 for i in range(4)]
   for i,(a,b) in enumerate(pairs):
    src=tempfile.TemporaryFile();ack=tempfile.TemporaryFile();src.write(ds[i]);src.seek(0)
    c=sp.Popen([R.parent/'r22e'/'client',str(b.fileno()),'b'],pass_fds=[b.fileno()],stdin=src,stdout=ack);b.close();clients.append((c,src,ack))
   for i,(c,src,ack) in enumerate(clients):assert c.wait(timeout=3)==0;ack.seek(0);assert ack.read()==receipt(ds[i])
   assert p.wait(timeout=3)==0;out.seek(0);assert out.read()==b''.join(record(i,d,receipt(d)) for i,d in enumerate(ds))
 finally:
  stop(p)
  for c,src,ack in clients:stop(c);src.close();ack.close()
  for a,b in pairs:a.close();b.close()
 print('4 concurrent R22-E native clients interoperate with R22-F receiver')
