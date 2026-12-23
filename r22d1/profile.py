"""Timed phases of R22-D; C baseline built solely as a comparator."""
import sys,pathlib,os,time,socket,ctypes as C,statistics
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'r22d'))
from test import SDK
s=SDK(pathlib.Path(sys.argv[2])) if sys.argv[1]=='C' else SDK()
if hasattr(os,'sched_setaffinity'):os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
rows=[]
for _ in range(120):
 a,b=socket.socketpair()
 with a,b:
  ctx=C.create_string_buffer(32);buf=C.create_string_buffer(64);data=b'x'*64;b.sendall(data);b.shutdown(socket.SHUT_WR)
  fd=a.fileno();pin=os.getpid()
  t=time.perf_counter_ns();assert s.init(ctx,32,1,fd,pin)==0
  t1=time.perf_counter_ns();assert s.recv(ctx,buf,64)==0
  t2=time.perf_counter_ns();assert s.eof(ctx)==0
  t3=time.perf_counter_ns();assert s.send(ctx,data,64)==0
  t4=time.perf_counter_ns();assert b.recv(64)==data and buf.raw==data
  rows.append((t1-t,t2-t1,t3-t2,t4-t3))
print(sys.argv[1],*(statistics.median(x) for x in zip(*rows)),sep=',')
