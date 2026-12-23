"""Independent wire oracle; raw native ABI guards and real peer interoperability."""
import pathlib,sys,socket,subprocess as sp,tempfile,struct,time,random,concurrent.futures,ctypes as C,mmap,os
R=pathlib.Path(__file__).resolve().parent;MAX=1048576;BUILDS=('native','dynamic','static')
def exe(build,cd):return R/'client' if build=='native' else pathlib.Path(cd)/build
def header(n,t=1):return b'PZE1'+bytes((1,t,0,0))+struct.pack('<Q',n)
def fnv(d):
 h=14695981039346656037
 for b in d:h=((h^b)*1099511628211)&0xffffffffffffffff
 return h
def receipt(d):return header(len(d),2)+struct.pack('<Q',fnv(d))
def record(i,d,ack):return struct.pack('<IIQQ',i,int(d is None),0 if d is None else len(d),0 if d is None else struct.unpack_from('<Q',ack,16)[0])
def readall(s):
 s.settimeout(3);out=bytearray()
 try:
  while x:=s.recv(65536):out.extend(x)
 except ConnectionResetError:pass
 return bytes(out)
def source(ds):return b''.join(struct.pack('<Q',len(d))+d for d in ds)
def launch(build,cd,pairs,src,out):
 fds=[a.fileno() for a,b in pairs]
 p=sp.Popen([exe(build,cd),*map(str,fds)],pass_fds=fds,stdin=src,stdout=out)
 for a,b in pairs:a.close()
 return p
def stop(p):
 if p and p.poll() is None:p.kill();p.wait()
def batch(build,cd,ds,replies,fragment=False):
 pairs=[socket.socketpair() for _ in ds];p=None
 acks=[receipt(d) for d in ds]
 want=b''.join(record(i,d if r==a else None,a) for i,(d,r,a) in enumerate(zip(ds,replies,acks)))
 try:
  with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out,concurrent.futures.ThreadPoolExecutor(max_workers=len(ds)) as pool:
   src.write(source(ds));src.seek(0);p=launch(build,cd,pairs,src,out)
   def peer(i):
    b=pairs[i][1];assert readall(b)==header(len(ds[i]))+ds[i]
    if fragment:
     for c in replies[i]:b.sendall(bytes([c]));time.sleep(.0003)
    else:b.sendall(replies[i])
    b.shutdown(socket.SHUT_WR)
   for f in [pool.submit(peer,i) for i in range(len(ds))]:f.result(timeout=4)
   assert p.wait(timeout=4)==int(replies!=acks);out.seek(0);assert out.read()==want
 finally:
  stop(p)
  for a,b in pairs:a.close();b.close()
def fairness(build,cd):
 # 12 large healthy streams, one small, wrong receipt, no receipt EOF, full outbound queue.
 ds=[b'Z'*MAX]*12+[b'tiny',b'bad',b'hold',b'X'*MAX];acks=[receipt(d) for d in ds]
 pairs=[socket.socketpair() for _ in ds];a,b=pairs[-1];a.setblocking(False);filler=0;p=None
 while True:
  try:filler+=a.send(b'F'*4096)
  except BlockingIOError:break
 assert filler
 try:
  with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out,concurrent.futures.ThreadPoolExecutor(max_workers=15) as pool:
   src.write(source(ds));src.seek(0);fds=[a.fileno() for a,b in pairs];t=time.monotonic();p=launch(build,cd,pairs,src,out)
   def peer(i):
    b=pairs[i][1];assert readall(b)==header(len(ds[i]))+ds[i]
    b.sendall(acks[i] if i!=13 else acks[i][:-1]+bytes([acks[i][-1]^1]))
    if i!=14:b.shutdown(socket.SHUT_WR)
    # Wait for client close for valid peers (readall already saw half-close); record response-send time, not receipt processing completion.
    return time.monotonic()-t
   fs=[pool.submit(peer,i) for i in range(15)];ts=[f.result(timeout=3) for f in fs]
   assert max(ts[:13])<.6 and p.poll() is None,ts
   # Child closes each terminal descriptor independently; observe actual close,
   # not just the peer having sent the receipt (peer saw write-half close earlier).
   while any(os.path.lexists(f'/proc/{p.pid}/fd/{fd}') for fd in fds[:13]):
    assert time.monotonic()-t<.7
    time.sleep(.001)
   close_elapsed=time.monotonic()-t
   assert p.poll() is None and all(os.path.lexists(f'/proc/{p.pid}/fd/{fd}') for fd in fds[14:])
   assert p.wait(timeout=3)==1;elapsed=time.monotonic()-t;assert .9<=elapsed<1.8,elapsed
   out.seek(0);assert out.read()==b''.join(record(i,d if i<13 else None,acks[i]) for i,d in enumerate(ds))
   assert readall(pairs[-1][1])==b'F'*filler
 finally:
  stop(p)
  for a,b in pairs:a.close();b.close()
 print(build,'mixed peer response send max healthy',round(max(ts[:13]),6),'s; short',round(ts[12],6),'s; all healthy child FDs closed',round(close_elapsed,6),'s; stalled expiry',round(elapsed,6),'s')
def suite(build,cd):
 rng=random.Random(2208);ds=[rng.randbytes(n) for n in (0,1,7,4095,4096,4097,65536,MAX-1,MAX)]
 batch(build,cd,ds,[receipt(d) for d in ds])
 ds=[bytes([i])*MAX for i in range(16)];batch(build,cd,ds,[receipt(d) for d in ds])
 ds=[rng.randbytes(73+i) for i in range(4)];batch(build,cd,ds,[receipt(d) for d in ds],True)
 d=b'abc';ack=receipt(d)
 bad=[ack[:i] for i in (0,1,4,8,15,16,23)]+[ack+b'x']
 for i in (0,4,5,6,7,8,15,16,23):
  q=bytearray(ack);q[i]^=1;bad.append(bytes(q))
 for i in range(0,len(bad),15):
  rs=bad[i:i+15]+[ack];batch(build,cd,[d]*len(rs),rs)
 fairness(build,cd)
 # Malformed source before any networking; verify no request escaped.
 for data in (b'',b'\0'*7,struct.pack('<Q',MAX+1),struct.pack('<Q',2)+b'x',source([b''])+b'x',struct.pack('<Q',2**64-1)):
  a,b=socket.socketpair()
  try:
   p=sp.run([exe(build,cd),str(a.fileno())],pass_fds=[a.fileno()],input=data,capture_output=True,timeout=3);a.close()
   assert p.returncode==1 and not p.stdout and readall(b)==b''
  finally:a.close();b.close()
 # Datagram isolated from healthy stream.
 a,b=socket.socketpair(type=socket.SOCK_DGRAM);c,e=socket.socketpair();p=None
 try:
  with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out:
   src.write(source([d,d]));src.seek(0);p=launch(build,cd,[(a,b),(c,e)],src,out)
   assert readall(e)==header(3)+d;e.sendall(ack);e.shutdown(socket.SHUT_WR)
   assert p.wait(timeout=3)==1;out.seek(0);assert out.read()==record(0,None,ack)+record(1,d,ack)
 finally:
  stop(p)
  for q in (a,b,c,e):q.close()
 for args in ([],['2'],['-3'],['3','3'],['2147483648'],['3x'],[str(i) for i in range(3,20)]):
  p=sp.run([exe(build,cd),*args],input=b'',capture_output=True,timeout=3);assert p.returncode==1 and p.stdout==b''
 print(build,'9 boundary, 16 maximum, 4 fragmented, 17 malformed receipts + 2 healthy, 13 mixed healthy + 3 failing, 6 source failures, 1 invalid transport isolated, 7 invocation rejections',flush=True)
def raw_tests():
 libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];libc.mprotect.restype=C.c_int
 libc.munmap.argtypes=[C.c_void_p,C.c_size_t];libc.munmap.restype=C.c_int
 def maprx(d):
  m=mmap.mmap(-1,len(d),prot=3);m.write(d);p=C.addressof(C.c_char.from_buffer(m));assert libc.mprotect(p,len(d),5)==0;return m,p
 bootraw=(R.parent/'r22d2'/'bootstrap.bin').read_bytes();raw=(R/'engine.bin').read_bytes();assert (R/'client').read_bytes().endswith(raw+bootraw)
 bm,bp=maprx(bootraw);em,ep=maprx(raw)
 boot=C.CFUNCTYPE(C.c_void_p,C.c_void_p,C.c_int)(bp)
 vdso=int(next(l for l in pathlib.Path('/proc/self/maps').read_text().splitlines() if l.endswith('[vdso]')).split('-')[0],16)
 stack=(C.c_uint64*10)(1,1,0,0,6,4096,33,vdso,0,0)
 sdk=boot(C.addressof(stack),1);assert sdk
 offsets={k:int(v,16) for v,k in (l.split() for l in (R/'engine.map').read_text().splitlines())}
 init=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_size_t)(ep+offsets['engine.init'])
 step=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_int)(ep+offsets['engine.step'])
 page=mmap.PAGESIZE;gm=mmap.mmap(-1,page*2+MAX,prot=3);g=C.addressof(C.c_char.from_buffer(gm));assert libc.mprotect(g,page,0)==libc.mprotect(g+page+MAX,page,0)==0
 body=g+page;C.memset(body,0xa5,MAX);assert libc.mprotect(body,MAX,1)==0
 sm=mmap.mmap(-1,page*3,prot=3);s=C.addressof(C.c_char.from_buffer(sm));assert libc.mprotect(s,page,0)==libc.mprotect(s+2*page,page,0)==0
 state=s+2*page-128;C.memset(state-8,0x5a,8)
 def pos(p):return struct.unpack_from('<I',C.string_at(p,128),36)[0]
 try:
  assert init(None,sdk,3,body,1)==-1 and init(state,None,3,body,1)==-1 and init(state,sdk,3,None,0)==-1 and init(state,sdk,3,body,MAX+1)==-1 and step(None,sdk,1)==6
  a,b=socket.socketpair()
  with a,b:
   assert init(state,sdk,a.fileno(),body,MAX)==0 and step(state,sdk,0)==0 and pos(state)==0
   assert step(state,sdk,1)==1 and b.recv(16)==header(MAX)
   for i in range(MAX//4096):
    assert step(state,sdk,1)==(2 if i==MAX//4096-1 else 1)
    d=b.recv(4097);assert d==b'\xa5'*4096
   assert step(state,sdk,1)==3 and b.recv(1)==b''
   assert step(state,sdk,1)==3 and pos(state)==0
   ack=receipt(b'\xa5'*MAX);b.sendall(ack[:3]);assert step(state,sdk,1)==3 and pos(state)==3
   assert step(state,sdk,1)==3 and pos(state)==3
   b.sendall(ack[3:]);assert step(state,sdk,1)==4
   assert step(state,sdk,1)==4;b.shutdown(socket.SHUT_WR)
   assert step(state,sdk,1)==5 and step(state,None,0)==5 and C.string_at(state-8,8)==b'\x5a'*8
  # Source send backpressure, no progress on EAGAIN.
  a,b=socket.socketpair()
  with a,b:
   a.setblocking(False)
   while True:
    try:a.send(b'X'*4096)
    except BlockingIOError:break
   assert init(state,sdk,a.fileno(),body,1)==0 and step(state,sdk,1)==0 and pos(state)==0
  # Invalid corrupted offset must fail before accessing guard.
  a,b=socket.socketpair()
  with a,b:
   assert init(state,sdk,a.fileno(),body,MAX)==0 and step(state,sdk,1)==1
   C.c_uint32.from_address(state+36).value=MAX
   assert step(state,sdk,1)==6 and step(state,sdk,1)==6
  # Staggered independent deadlines and actual successful newer state.
  a,b=socket.socketpair();c,e=socket.socketpair();s2=C.create_string_buffer(128)
  with a,b,c,e:
   assert init(state,sdk,a.fileno(),body,0)==0;time.sleep(.65)
   assert init(s2,sdk,c.fileno(),body,0)==0;time.sleep(.42)
   assert step(state,sdk,0)==6 and step(s2,sdk,0)==0
   assert step(s2,sdk,1)==2 and e.recv(16)==header(0)
   assert step(s2,sdk,1)==3 and e.recv(1)==b''
   e.sendall(receipt(b''));e.shutdown(socket.SHUT_WR)
   assert step(s2,sdk,1)==4 and step(s2,sdk,1)==5
 finally:assert libc.munmap(sdk,page)==0
 print('raw ABI: null/oversize, zero-ready, 256 bounded 4096-byte sends at read-only guarded maximum body, exact header/EOF, receipt fragmentation + EAGAIN, outbound EAGAIN, corrupt offset, terminal idempotence, independent staggered deadlines passed')
def interop():
 ds=[b'',b'X',bytes(range(256))*32,b'Q'*MAX];acks=[receipt(d) for d in ds]
 for mode in ('r22e','r22f1'):
  pairs=[socket.socketpair() for _ in ds];ps=[];p=None;outs=[]
  try:
   with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out:
    src.write(source(ds));src.seek(0)
    if mode=='r22e':
     for a,b in pairs:
      f=tempfile.TemporaryFile();outs.append(f);ps.append(sp.Popen([R.parent/'r22e'/'server',str(b.fileno()),'b'],pass_fds=[b.fileno()],stdout=f));b.close()
    else:
     f=tempfile.TemporaryFile();outs.append(f);fds=[b.fileno() for a,b in pairs];ps.append(sp.Popen([R.parent/'r22f1'/'pair-server',*map(str,fds)],pass_fds=fds,stdout=f))
     for a,b in pairs:b.close()
    p=launch('native',None,pairs,src,out);assert p.wait(timeout=4)==0;out.seek(0);assert out.read()==b''.join(record(i,d,acks[i]) for i,d in enumerate(ds))
    for x in ps:assert x.wait(timeout=4)==0
    for f in outs:f.seek(0)
    if mode=='r22e':assert [f.read() for f in outs]==ds
    else:assert outs[0].read()==b''.join(record(i,d,acks[i])+d for i,d in enumerate(ds))
  finally:
   stop(p)
   for x in ps:stop(x)
   for f in outs:f.close()
   for a,b in pairs:a.close();b.close()
  print('actual native interoperability',mode,'4 independent exact payloads and receipts')
if __name__=='__main__':
 cd=sys.argv[1] if len(sys.argv)>1 else None
 raw_tests()
 for b in BUILDS if cd else ('native',):suite(b,cd)
 interop()
