"""Matched in-process direct calls; socketpair/fixture allocation outside timing."""
import csv,sys,os,time,socket,ctypes as C,statistics,pathlib,random
from test import SDK
def run(out,lib):
 sdk=[SDK(),SDK(lib)]
 if hasattr(os,'sched_setaffinity'):os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 rng=random.Random(22);rows=[]
 for repeat in (1,2):
  for length in (0,64,1024,4096):
   data=rng.randbytes(length)
   for pair in range(120):
    for choice in (pair%2,1-pair%2):
     s=sdk[choice];a,b=socket.socketpair()
     with a,b:
      ctx=C.create_string_buffer(32);buf=C.create_string_buffer(length);b.sendall(data);b.shutdown(socket.SHUT_WR)
      t=time.perf_counter_ns()
      assert s.init(ctx,32,1,a.fileno(),os.getpid())==0
      assert s.recv(ctx,buf,length)==0 and s.eof(ctx)==0
      assert s.send(ctx,data,length)==0
      elapsed=time.perf_counter_ns()-t
      assert buf.raw==data and b.recv(length,socket.MSG_WAITALL)==data
     rows.append((repeat,length,pair,('native','C')[choice],elapsed))
 with open(out,'w') as f:w=csv.writer(f);w.writerow(('repeat','bytes','pair','build','ns'));w.writerows(rows)
def summary(p):
 with open(p) as f:rows=list(csv.DictReader(f))
 print('repeat,bytes,native_median_ns,C_median_ns,pairs')
 for r in (1,2):
  for l in (0,64,1024,4096):
   data=[[int(x['ns']) for x in rows if int(x['repeat'])==r and int(x['bytes'])==l and x['build']==b] for b in ('native','C')]
   assert len(data[0])==len(data[1])==120
   print(r,l,*[statistics.median(a) for a in data],120,sep=',')
if __name__=='__main__':
 if sys.argv[1]=='summary':summary(sys.argv[2])
 else:run(sys.argv[1],pathlib.Path(sys.argv[2]));summary(sys.argv[1])
