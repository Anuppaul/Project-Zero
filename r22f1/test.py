"""Run previous independent oracle/ABI tests against wrapper and extra fairness."""
import pathlib,sys,importlib.util,runpy,socket,concurrent.futures,tempfile,time,random,subprocess as sp,struct
R=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen_test',R.parent/'r22f'/'test.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
MODE=sys.argv[1] if len(sys.argv)>1 else 'reuse'
assert MODE in ('reuse','pair')
SERVER=R/('pair-server' if MODE=='pair' else 'server')
old.exe=lambda build,cd=None:SERVER if build=='native' else pathlib.Path(cd)/build
# frozen engine is embedded exactly; raw ABI checked from original artifacts.
def mixed():
 rng=random.Random(2208);data=[rng.randbytes(n) for n in (old.MAX,old.MAX,65536,1,0,4097,16384,33,old.MAX,old.MAX,old.MAX,old.MAX,4095,4096,0,old.MAX)]
 cases=[(old.header(len(d))+d,d) for d in data];old.batch('native',cases)
 # Continuous full payloads with one short fast peer, incomplete body,
 # blocked receipt, malformed trailing byte: healthy receipt must precede expiry.
 d=bytes(range(256))*4096;ack=old.receipt(d);fast=b'fast';fa=old.receipt(fast)
 pairs=[socket.socketpair() for _ in range(16)];p=None
 a,b=pairs[1];a.setblocking(False);filler=0
 while True:
  try:filler+=a.send(b'X'*4096)
  except BlockingIOError:break
 try:
  with tempfile.TemporaryFile() as out,concurrent.futures.ThreadPoolExecutor(max_workers=13) as pool:
   t=time.monotonic();p=old.launch('native',pairs,out)
   pairs[0][1].sendall(old.header(4097)+b'x'*4096);old.send(pairs[1][1],old.header(0));old.send(pairs[2][1],old.header(1)+b'xx')
   def peer(i):
    b=pairs[i][1];payload=fast if i==3 else d;b.settimeout(3)
    old.send(b,old.header(len(payload))+payload);assert old.readall(b)==(fa if i==3 else ack)
    return time.monotonic()-t
   fs=[pool.submit(peer,i) for i in range(3,16)];times=[f.result(timeout=4) for f in fs]
   assert max(times)<.6 and p.poll() is None,times
   assert p.wait(timeout=3)==1
   elapsed=time.monotonic()-t;assert .9<=elapsed<1.6
   assert old.readall(pairs[0][1])==b'' and old.readall(pairs[1][1])==b'X'*filler and old.readall(pairs[2][1])==b''
   out.seek(0);assert out.read()==b''.join(old.record(i,None if i<3 else fast if i==3 else d,fa if i==3 else ack) for i in range(16))
 finally:
  old.stop(p)
  for a,b in pairs:a.close();b.close()
 print(f'16 mixed payloads exact; 13 healthy mixed peers (12 x 1 MiB, one 4 B), healthy max {max(times):.6f}s, short {times[0]:.6f}s, stalled expiry {elapsed:.6f}s')
def cross():
 pairs=[socket.socketpair() for _ in range(4)];p=None;clients=[]
 try:
  with tempfile.TemporaryFile() as out:
   p=old.launch('native',pairs,out);ds=[bytes([i])*8193 for i in range(4)]
   for i,(a,b) in enumerate(pairs):
    src=tempfile.TemporaryFile();ack=tempfile.TemporaryFile();src.write(ds[i]);src.seek(0)
    c=sp.Popen([R.parent/'r22e'/'client',str(b.fileno()),'b'],pass_fds=[b.fileno()],stdin=src,stdout=ack);b.close();clients.append((c,src,ack))
   for i,(c,src,ack) in enumerate(clients):assert c.wait(timeout=3)==0;ack.seek(0);assert ack.read()==old.receipt(ds[i])
   assert p.wait(timeout=3)==0;out.seek(0);assert out.read()==b''.join(old.record(i,d,old.receipt(d)) for i,d in enumerate(ds))
 finally:
  old.stop(p)
  for c,src,ack in clients:old.stop(c);src.close();ack.close()
  for a,b in pairs:a.close();b.close()
 print('4 actual R22-E clients interoperate')
if __name__=='__main__':
 assert SERVER.read_bytes().endswith((R/'private-engine.bin' if MODE=='pair' else R.parent/'r22f'/'engine.bin').read_bytes()+(R.parent/'r22d2'/'bootstrap.bin').read_bytes())
 assert SERVER.read_bytes()!=(R.parent/'r22f'/'server').read_bytes()
 old.raw_tests();old.suite('native');mixed();cross()
 if MODE=='pair':
  rng=random.Random(22081);ds=[rng.randbytes(n) for n in (1,4093,4096,4097,8191,8192,8193,123,65537,old.MAX-1,old.MAX)]
  old.batch('native',[(old.header(len(d))+d,d) for d in ds]);print('11 odd-count unequal-length sessions verify pair/tail hashing')
