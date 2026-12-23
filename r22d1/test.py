"""Reuse frozen suite and test clock routing and one absolute deadline."""
import sys,pathlib,importlib.util,ctypes as C,socket,os,time
ROOT=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r22d_test',ROOT.parent/'r22d'/'test.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
from loader import Candidate,kernel_clock
CALL=C.CFUNCTYPE(C.c_int,C.c_int,C.c_void_p)
class TS(C.Structure):_fields_=[('tv_sec',C.c_long),('tv_nsec',C.c_long)]
def transact(s,n):
 a,b=socket.socketpair()
 with a,b:
  ctx=C.create_string_buffer(32);data=b'x'*n;buf=C.create_string_buffer(n);b.sendall(data);b.shutdown(socket.SHUT_WR)
  assert s.init(ctx,32,1,a.fileno(),os.getpid())==0
  assert s.recv(ctx,buf,n)==s.eof(ctx)==s.send(ctx,data,n)==0
  assert buf.raw==data and b.recv(n,socket.MSG_WAITALL)==data
# Count adapter invocations with a test-only forwarding callback.
calls=[];real=CALL(kernel_clock())
@CALL
def forward(clock,ptr):
 calls.append(clock);return real(clock,ptr)
for n,expected in [(0,6),(64,8)]:
 calls.clear();transact(Candidate(test_clock=forward),n)
 assert calls==[1]*expected,(n,calls);print('clock calls',n,len(calls))
# A vDSO error must not bypass the deadline: syscall fallback on every clock read.
errors=[]
@CALL
def fail(clock,ptr):
 errors.append(clock);return -22
fallback=Candidate(test_clock=fail)
transact(fallback,64);assert errors==[1]*8
print('8 error routes fell back to syscall')
for name,s in [('bound',Candidate()),('unbound',Candidate(False)),('error fallback',fallback)]:
 print(name);old.tests(s)
 a,b=socket.socketpair()
 with a,b:
  ctx=C.create_string_buffer(32);start=time.monotonic()
  assert s.init(ctx,32,1,a.fileno(),0)==0
  time.sleep(.65)
  b.sendall(b'a');out=C.create_string_buffer(1)
  assert s.recv(ctx,out,1)==0 and out.raw==b'a'
  time.sleep(.42)
  assert s.recv(ctx,None,0)==-1 and s.send(ctx,None,0)==-1
  assert time.monotonic()-start>=1
 print('cross-span absolute expiry and invalidation passed')
# Both clocks must use the same CLOCK_MONOTONIC epoch and zero-length expiry rules.
import struct,threading
for name,s in [('bound',Candidate()),('unbound',Candidate(False))]:
 a,b=socket.socketpair()
 with a,b:
  ctx=C.create_string_buffer(32);before=time.monotonic_ns()
  assert s.init(ctx,32,1,a.fileno(),0)==0
  after=time.monotonic_ns();deadline=struct.unpack_from('<q',ctx.raw,16)[0]
  assert before+1_000_000_000<=deadline<=after+1_000_000_000
  b.close();assert s.send(ctx,b'x',1)==-1 and s.recv(ctx,None,0)==-1
 a,b=socket.socketpair()
 with a,b:
  ctx=C.create_string_buffer(32);assert s.init(ctx,32,1,a.fileno(),0)==0
  def fragments():
   for data in (b'a',b'b',b'c'):
    time.sleep(.04);b.sendall(data)
   b.shutdown(socket.SHUT_WR)
  t=threading.Thread(target=fragments);t.start()
  try:
   out=C.create_string_buffer(3);assert s.recv(ctx,out,3)==0 and out.raw==b'abc'
   assert s.eof(ctx)==0
  finally:t.join()
 print(name,'clock epoch, closed-peer send and fragmented receive passed')
