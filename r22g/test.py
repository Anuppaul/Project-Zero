"""Independent wire and raw ABI checks for client."""
import pathlib,sys,socket,struct,random,subprocess as sp,tempfile,concurrent.futures,time,ctypes as C,mmap,os
R=pathlib.Path(__file__).resolve().parent;MAX=1048576;BUILDS=('native','dynamic','static')
def exe(build,cd=None):return R/'client' if build=='native' else pathlib.Path(cd)/build
def header(n,kind=1):return b'PZE1'+bytes((1,kind,0,0))+struct.pack('<Q',n)
def fnv(d):
 h=14695981039346656037
 for b in d:h=((h^b)*1099511628211)&0xffffffffffffffff
 return h
def receipt(d):return header(len(d),2)+struct.pack('<Q',fnv(d))
def record(i,d,ack):
 return struct.pack('<IIQQ',i,int(d is None),0 if d is None else len(d),0 if d is None else struct.unpack_from('<Q',ack,16)[0])
def source(ds):return b''.join(struct.pack('<Q',len(d))+d for d in ds)
def readall(s):
 s.settimeout(4);out=bytearray()
 try:
  while x:=s.recv(65536):out.extend(x)
 except ConnectionResetError:pass
 return bytes(out)
def respond(s,msg,fragment=False,close=True):
 try:
  if fragment:
   for i in range(0,len(msg),3):s.sendall(msg[i:i+3]);time.sleep(.0003)
  else:s.sendall(msg)
  if close:s.shutdown(socket.SHUT_WR)
 except (BrokenPipeError,ConnectionResetError):pass
def stop(p):
 if p and p.poll() is None:p.kill();p.wait()
def launch(build,pairs,src,out,cd=None):
 fds=[a.fileno() for a,b in pairs];p=sp.Popen([exe(build,cd),*map(str,fds)],pass_fds=fds,stdin=src,stdout=out)
 for a,b in pairs:a.close()
 return p
def batch(build,items,cd=None,fragment=False):
 # items (body, response, valid). Independent expected wire, precomputed receipt.
 pairs=[socket.socketpair() for _ in items];p=None
 try:
  with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out,concurrent.futures.ThreadPoolExecutor(max_workers=len(items)) as pool:
   src.write(source([d for d,r,v in items]));src.seek(0);p=launch(build,pairs,src,out,cd)
   def peer(i):
    d,r,v=items[i];b=pairs[i][1];assert readall(b)==header(len(d))+d,(build,i);respond(b,r,fragment)
   for f in [pool.submit(peer,i) for i in range(len(items))]:f.result(timeout=5)
   assert p.wait(timeout=5)==int(any(not v for d,r,v in items));out.seek(0)
   assert out.read()==b''.join(record(i,d if v else None,r) for i,(d,r,v) in enumerate(items))
 finally:
  stop(p)
  for a,b in pairs:a.close();b.close()
def fairness(build,cd=None):
 # 16 sessions: blocked send, missing receipt, receipt-without-EOF,
 # malformed receipt, 12 healthy with independent varied lengths.
 rng=random.Random(2209);ds=[rng.randbytes(MAX),b'no ack',b'no EOF',b'bad']+[rng.randbytes(n) for n in (0,1,4095,4096,4097,65536,MAX,8193,MAX,32,MAX,MAX)]
 acks=[receipt(d) for d in ds];pairs=[socket.socketpair() for _ in ds];pairs[0][0].setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,4096);p=None
 try:
  with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out,concurrent.futures.ThreadPoolExecutor(max_workers=15) as pool:
   src.write(source(ds));src.seek(0);t=time.monotonic();p=launch(build,pairs,src,out,cd)
   def peer(i):
    b=pairs[i][1];assert readall(b)==header(len(ds[i]))+ds[i],i
    if i==1:return None
    if i==2:respond(b,acks[i],close=False);return None
    if i==3:respond(b,acks[i]+b'x');return None
    respond(b,acks[i]);return time.monotonic()-t
   vals=[f.result(timeout=5) for f in [pool.submit(peer,i) for i in range(1,16)] if f is not None];fast=max(x for x in vals if x is not None)
   assert fast<.6 and p.poll() is None,(build,fast)
   assert p.wait(timeout=4)==1;elapsed=time.monotonic()-t;assert .9<=elapsed<1.7,(build,elapsed)
   partial=readall(pairs[0][1]);assert 0<len(partial)<len(ds[0])+16 and (header(len(ds[0]))+ds[0]).startswith(partial)
   out.seek(0);assert out.read()==b''.join(record(i,None if i<4 else d,acks[i]) for i,d in enumerate(ds))
 finally:
  stop(p)
  for a,b in pairs:a.close();b.close()
 print(build,f'12 healthy mixed receipts sent by {fast:.6f}s; 3 stalled + 1 malformed peer rejected by {elapsed:.6f}s; blocked send prefix {len(partial)} B')
def invalid_local(build,cd=None):
 bad=[b'',b'\x00'*7,struct.pack('<Q',MAX+1),struct.pack('<Q',2)+b'x',struct.pack('<Q',0)+b'x',struct.pack('<Q',2**64-1)]
 for wire in bad:
  a,b=socket.socketpair()
  with a,b:
   p=sp.run([exe(build,cd),str(a.fileno())],pass_fds=[a.fileno()],input=wire,capture_output=True,timeout=3);a.close()
   assert p.returncode==1 and p.stdout==b'' and readall(b)==b''
 # Full first local record, malformed second: no network bytes on either.
 pairs=[socket.socketpair(),socket.socketpair()]
 try:
  fds=[a.fileno() for a,b in pairs]
  p=sp.run([exe(build,cd),*map(str,fds)],pass_fds=fds,input=source([b'valid'])+b'bad',capture_output=True,timeout=3)
  assert p.returncode==1 and p.stdout==b''
  for a,b in pairs:a.close();assert readall(b)==b''
 finally:
  for a,b in pairs:a.close();b.close()
 for args in ([],['2'],['-3'],['3','3'],['2147483648'],['3x'],[str(i) for i in range(3,20)]):
  p=sp.run([exe(build,cd),*args],input=b'',capture_output=True,timeout=3);assert p.returncode==1 and p.stdout==b''
def suite(build,cd=None):
 rng=random.Random(2209);ds=[rng.randbytes(n) for n in (0,1,7,4095,4096,4097,65536,MAX-1,MAX)]
 batch(build,[(d,receipt(d),True) for d in ds],cd)
 ds=[bytes([i])*MAX for i in range(16)];batch(build,[(d,receipt(d),True) for d in ds],cd)
 ds=[rng.randbytes(73+i) for i in range(4)];batch(build,[(d,receipt(d),True) for d in ds],cd,True)
 d=b'a\x00b';r=receipt(d);mal=[r[:i] for i in (0,1,4,8,15,16,23)]+[r+b'x',r+b'xx']
 for i in (0,4,5,6,7,8,15,16,23):
  q=bytearray(r);q[i]^=1;mal.append(bytes(q))
 for i in range(0,len(mal),15):batch(build,[(d,x,False) for x in mal[i:i+15]]+[(d,r,True)],cd)
 fairness(build,cd);invalid_local(build,cd)
 a,b=socket.socketpair(type=socket.SOCK_DGRAM);c,e=socket.socketpair();p=None
 try:
  with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out:
   src.write(source([d,d]));src.seek(0);p=launch(build,[(a,b),(c,e)],src,out,cd)
   assert readall(e)==header(len(d))+d;respond(e,r);assert p.wait(timeout=3)==1
   out.seek(0);assert out.read()==record(0,None,b'')+record(1,d,r)
 finally:
  stop(p)
  for x in (a,b,c,e):x.close()
 print(build,'9 boundary + 16 max-size + 4 fragmented + 2 mixed healthy; 18 malformed receipts; 7 invalid source and 7 invalid invocation; invalid transport isolated')
def raw_tests():
 libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];libc.mprotect.restype=C.c_int
 libc.munmap.argtypes=[C.c_void_p,C.c_size_t];libc.munmap.restype=C.c_int
 def maprx(d):
  m=mmap.mmap(-1,len(d),prot=3);m.write(d);p=C.addressof(C.c_char.from_buffer(m));assert libc.mprotect(p,len(d),5)==0;return m,p
 bootraw=(R.parent/'r22d2'/'bootstrap.bin').read_bytes();raw=(R/'engine.bin').read_bytes();assert (R/'client').read_bytes().endswith(raw+bootraw)
 bm,bp=maprx(bootraw);em,ep=maprx(raw)
 boot=C.CFUNCTYPE(C.c_void_p,C.c_void_p,C.c_int)(bp)
 vdso=int(next(l for l in pathlib.Path('/proc/self/maps').read_text().splitlines() if l.endswith('[vdso]')).split('-')[0],16)
 stack=(C.c_uint64*10)(1,1,0,0,6,4096,33,vdso,0,0);sdk=boot(C.addressof(stack),1);assert sdk
 offsets={k:int(v,16) for v,k in (l.split() for l in (R/'engine.map').read_text().splitlines())}
 init=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_size_t)(ep+offsets['engine.init'])
 step=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_int)(ep+offsets['engine.step'])
 page=mmap.PAGESIZE;gm=mmap.mmap(-1,page*2+MAX,prot=3);g=C.addressof(C.c_char.from_buffer(gm));body=g+page
 C.memset(body,0x51,MAX);assert libc.mprotect(g,page,0)==libc.mprotect(g+page+MAX,page,0)==libc.mprotect(body,MAX,1)==0
 sm=mmap.mmap(-1,page*3,prot=3);s=C.addressof(C.c_char.from_buffer(sm));assert libc.mprotect(s,page,0)==libc.mprotect(s+2*page,page,0)==0
 state=s+2*page-128;C.memset(state-8,0xa5,8)
 def pos(p):return struct.unpack_from('<I',C.string_at(p,128),36)[0]
 try:
  assert init(None,sdk,3,body,MAX)==-1 and init(state,sdk,3,body,MAX+1)==-1 and init(state,sdk,3,None,0)==-1 and step(None,sdk,1)==6
  a,b=socket.socketpair()
  with a,b:
   assert init(state,sdk,a.fileno(),body,4097)==0 and step(state,sdk,0)==0 and pos(state)==0
   assert step(state,sdk,1)==1 and step(state,sdk,1)==1 and pos(state)==4096 and step(state,sdk,1)==2 and step(state,sdk,1)==3
   assert readall(b)==header(4097)+b'Q'*4097;r=receipt(b'Q'*4097)
   b.sendall(r[:5]);assert step(state,sdk,1)==3 and pos(state)==5
   assert step(state,sdk,1)==3 and pos(state)==5
   b.sendall(r[5:]);assert step(state,sdk,1)==4 and step(state,sdk,1)==4
   b.shutdown(socket.SHUT_WR);assert step(state,sdk,1)==5 and step(state,sdk,0)==5
  a,b=socket.socketpair()
  with a,b:
   assert init(state,sdk,a.fileno(),body,0)==0
   struct.pack_into('<I',sm,2*page-128+36,16);assert step(state,sdk,1)==6
  a,b=socket.socketpair()
  with a,b:
   assert init(state,sdk,a.fileno(),body,MAX)==0 and step(state,sdk,1)==1
   b.settimeout(2);assert b.recv(16)==header(MAX)
   for i in range(MAX//4096):
    assert step(state,sdk,1)==(2 if i==MAX//4096-1 else 1)
    got=bytearray()
    while len(got)<4096:got.extend(b.recv(4096-len(got)))
    assert got==b'Q'*4096
   assert step(state,sdk,1)==3 and readall(b)==b''
   respond(b,receipt(b'Q'*MAX));assert step(state,sdk,1)==4 and step(state,sdk,1)==5
   assert C.string_at(state-8,8)==b'\xa5'*8
  # Force EAGAIN at the raw send entry; a stale ready hint must not
  # duplicate data or advance the hash/offset. Peer never drains.
  a,b=socket.socketpair()
  with a,b:
   a.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,4096)
   assert init(state,sdk,a.fileno(),body,MAX)==0 and step(state,sdk,1)==1
   for k in range(16):
    prev=pos(state);assert step(state,sdk,1)==1
    if pos(state)==prev:break
   else:raise AssertionError('no EAGAIN forced')
   snapshot=C.string_at(state,128)
   assert step(state,sdk,1)==1 and C.string_at(state,128)==snapshot
  # Single byte immediately before guard, and invalid length in trusted-state
  # diagnostic. No out-of-range reads.
  a,b=socket.socketpair()
  with a,b:
   assert init(state,sdk,a.fileno(),body+MAX-1,1)==0
   assert step(state,sdk,1)==1 and step(state,sdk,1)==2 and step(state,sdk,1)==3
   assert readall(b)==header(1)+b'Q';respond(b,receipt(b'Q'))
   assert step(state,sdk,1)==4 and step(state,sdk,1)==5
  a,b=socket.socketpair()
  with a,b:
   assert init(state,sdk,a.fileno(),body,0)==0
   struct.pack_into('<Q',sm,2*page-128+40,MAX+1);assert step(state,sdk,1)==6
  x,y=socket.socketpair();u,v=socket.socketpair();state2=C.create_string_buffer(128)
  with x,y,u,v:
   assert init(state,sdk,x.fileno(),body,0)==0;time.sleep(.65)
   assert init(state2,sdk,u.fileno(),body,0)==0;time.sleep(.42)
   assert step(state,sdk,0)==6 and step(state2,sdk,0)==0
   assert step(state2,sdk,1)==2 and step(state2,sdk,1)==3 and readall(v)==header(0)
   respond(v,receipt(b''));assert step(state2,sdk,1)==4 and step(state2,sdk,1)==5
 finally:assert libc.munmap(sdk,page)==0
 print('raw client ABI null/oversize, no-ready, partial receipt, raw send/read EAGAIN, exact EOF, guarded read-only maximum and single-byte bodies, corrupted length/offset, staggered deadline and terminal idempotence passed')
def cross():
 # Actual single-process and process-per-session native servers.
 for variant in ('r22e','r22f','r22f1'):
  ds=[b'',b'x',b'\x00A'*4097,bytes(range(256))*4096];acks=[receipt(d) for d in ds]
  pairs=[socket.socketpair() for d in ds];p=None;servers=[];sinks=[]
  try:
   with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out:
    src.write(source(ds));src.seek(0)
    if variant=='r22e':
     for a,b in pairs:
      sink=tempfile.TemporaryFile();sinks.append(sink);servers.append(sp.Popen([R.parent/variant/'server',str(b.fileno()),'b'],pass_fds=[b.fileno()],stdout=sink))
    else:
     sink=tempfile.TemporaryFile();sinks.append(sink);fds=[b.fileno() for a,b in pairs]
     servers.append(sp.Popen([R.parent/variant/('pair-server' if variant=='r22f1' else 'server'),*map(str,fds)],pass_fds=fds,stdout=sink))
    for a,b in pairs:b.close()
    p=launch('native',pairs,src,out);assert p.wait(timeout=4)==0
    for x in servers:assert x.wait(timeout=4)==0
    out.seek(0);assert out.read()==b''.join(record(i,d,acks[i]) for i,d in enumerate(ds))
    if variant=='r22e':
     for i,s in enumerate(sinks):s.seek(0);assert s.read()==ds[i]
    else:
     sinks[0].seek(0);assert sinks[0].read()==b''.join(record(i,d,acks[i])+d for i,d in enumerate(ds))
  finally:
   stop(p)
   for x in servers:stop(x)
   for s in sinks:s.close()
   for a,b in pairs:a.close();b.close()
  print('4 concurrent native transfers with',variant,'receiver exact')
def full_native_cross():
 # End-to-end max capacity with selected paired receiver; both report exact results.
 ds=[bytes([i])*MAX for i in range(16)];acks=[receipt(d) for d in ds]
 pairs=[socket.socketpair() for _ in ds];p=q=None
 try:
  with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as sink:
   src.write(source(ds));src.seek(0);fds=[b.fileno() for a,b in pairs]
   q=sp.Popen([R.parent/'r22f1'/'pair-server',*map(str,fds)],pass_fds=fds,stdout=sink)
   for a,b in pairs:b.close()
   p=launch('native',pairs,src,out);assert p.wait(timeout=5)==q.wait(timeout=5)==0
   out.seek(0);sink.seek(0)
   assert out.read()==b''.join(record(i,d,acks[i]) for i,d in enumerate(ds))
   assert sink.read()==b''.join(record(i,d,acks[i])+d for i,d in enumerate(ds))
 finally:
  stop(p);stop(q)
  for a,b in pairs:a.close();b.close()
 print('16 x 1 MiB end-to-end native mux client to selected R22-F1 receiver exact')
def local_source_wait():
 # Local input may exceed the one-second network budget; adoption is deferred.
 a,b=socket.socketpair();p=None;d=b'fragmented source';r=receipt(d)
 try:
  p=sp.Popen([exe('native'),str(a.fileno())],pass_fds=[a.fileno()],stdin=sp.PIPE,stdout=sp.PIPE)
  a.close();s=source([d]);p.stdin.write(s[:2]);p.stdin.flush();time.sleep(1.1)
  b.setblocking(False)
  try:raise AssertionError(('early network byte',b.recv(1)))
  except BlockingIOError:pass
  b.setblocking(True);p.stdin.write(s[2:]);p.stdin.close()
  assert readall(b)==header(len(d))+d;respond(b,r);assert p.wait(timeout=3)==0 and p.stdout.read()==record(0,d,r)
 finally:
  stop(p);a.close();b.close()
 print('fragmented local source delayed >1s without network activity, then valid transaction')
if __name__=='__main__':
 cd=sys.argv[1] if len(sys.argv)>1 else None
 raw_tests()
 for b in BUILDS if cd else ('native',):suite(b,cd)
 cross();full_native_cross();local_source_wait()
