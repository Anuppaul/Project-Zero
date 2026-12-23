"""Matched process-pair launch/handshake, not a direct-call benchmark."""
import pathlib,sys,time,csv,statistics,os,socket,subprocess as sp
R=pathlib.Path(__file__).resolve().parent;BUILDS=('D1_unbound','D2_bound','D2_fallback')
def timed(build):
 root=R.parent/'r22d1' if build==0 else R
 mode=('','b','f')[build]
 a,b=socket.socketpair()
 with a,b:
  t=time.perf_counter_ns()
  x=sp.Popen([root/'writer',str(a.fileno())]+([mode] if mode else []),pass_fds=[a.fileno()]);y=sp.Popen([root/'reader',str(b.fileno())]+([mode] if mode else []),pass_fds=[b.fileno()])
  a.close();b.close()
  try:assert x.wait(timeout=3)==y.wait(timeout=3)==0;return time.perf_counter_ns()-t
  finally:
   for p in (x,y):
    if p.poll() is None:p.kill();p.wait()
def run(p):
 if hasattr(os,'sched_setaffinity'):os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 rows=[]
 for repeat in (1,2):
  for group in range(60):
   order=[(group+i)%3 for i in range(3)]
   if group//3%2:order.reverse()
   for b in order:rows.append((repeat,group,BUILDS[b],timed(b)))
 with open(p,'w') as f:w=csv.writer(f);w.writerow(('repeat','group','build','ns'));w.writerows(rows)
def summary(p):
 with open(p) as f:rows=list(csv.DictReader(f))
 groups={}
 for row in rows:
  k=int(row['repeat']),int(row['group']);b=row['build'];n=int(row['ns'])
  assert b in BUILDS and n>0 and b not in groups.setdefault(k,{})
  groups[k][b]=n
 assert set(groups)=={(r,g) for r in (1,2) for g in range(60)} and all(set(x)==set(BUILDS) for x in groups.values())
 print('repeat,D1_unbound_median_ns,D2_bound_median_ns,D2_fallback_median_ns,groups')
 for r in (1,2):print(r,*[statistics.median(groups[r,g][b] for g in range(60)) for b in BUILDS],60,sep=',')
if __name__=='__main__':
 if sys.argv[1]=='summary':summary(sys.argv[2])
 else:run(sys.argv[1]);summary(sys.argv[1])
