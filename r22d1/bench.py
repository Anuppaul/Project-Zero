"""Matched four-way benchmark, allocating sockets/contexts before timing; validate every result."""
import csv,sys,os,time,socket,ctypes as C,statistics,pathlib,random
ROOT=pathlib.Path(__file__).resolve().parent
import importlib.util
spec=importlib.util.spec_from_file_location('r22d_test',ROOT.parent/'r22d'/'test.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
SDK=old.SDK
from loader import Candidate
BUILDS=('old','unbound','bound','C')
def run(out,lib):
 sdk=[SDK(),Candidate(False),Candidate(),SDK(lib)]
 if hasattr(os,'sched_setaffinity'):os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 rng=random.Random(22041);rows=[]
 for repeat in (1,2):
  for length in (0,64,1024,4096):
   data=rng.randbytes(length)
   for pair in range(240):
    # Rotate balanced build order; reverse every other group of four.
    order=[(pair+i)%4 for i in range(4)]
    if (pair//4)%2:order.reverse()
    for choice in order:
     s=sdk[choice];a,b=socket.socketpair()
     with a,b:
      ctx=C.create_string_buffer(32);buf=C.create_string_buffer(length);b.sendall(data);b.shutdown(socket.SHUT_WR)
      t=time.perf_counter_ns()
      assert s.init(ctx,32,1,a.fileno(),os.getpid())==0
      assert s.recv(ctx,buf,length)==0 and s.eof(ctx)==0
      assert s.send(ctx,data,length)==0
      elapsed=time.perf_counter_ns()-t
      assert buf.raw==data and b.recv(length,socket.MSG_WAITALL)==data
     rows.append((repeat,length,pair,BUILDS[choice],elapsed))
 with open(out,'w') as f:w=csv.writer(f);w.writerow(('repeat','bytes','pair','build','ns'));w.writerows(rows)
def summary(p):
 with open(p) as f:rows=list(csv.DictReader(f))
 groups={}
 for row in rows:
  k=tuple(int(row[x]) for x in ('repeat','bytes','pair'));b=row['build'];n=int(row['ns'])
  assert b in BUILDS and n>0 and b not in groups.setdefault(k,{})
  groups[k][b]=n
 assert set(groups)=={(r,l,p) for r in (1,2) for l in (0,64,1024,4096) for p in range(240)}
 assert all(set(g)==set(BUILDS) for g in groups.values())
 print('repeat,bytes,old_median_ns,unbound_median_ns,bound_median_ns,C_median_ns,matched_groups')
 for r in (1,2):
  for l in (0,64,1024,4096):
   med=[statistics.median(groups[r,l,p][b] for p in range(240)) for b in BUILDS]
   print(r,l,*med,240,sep=',')
if __name__=='__main__':
 if sys.argv[1]=='summary':summary(sys.argv[2])
 else:run(sys.argv[1],pathlib.Path(sys.argv[2]));summary(sys.argv[1])
