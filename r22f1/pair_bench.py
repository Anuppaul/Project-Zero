"""Independent six-way paired benchmark of staged pair hashing."""
import pathlib,sys,os,csv,statistics,time,concurrent.futures
from bench import transaction,fixture,write,COUNTS,MODES,GROUPS,MAX
B=('frozen','reuse','pair','dynamic','static','process')
def run(out,cd):
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});fx=fixture();rows=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
  [f.result() for f in [pool.submit(time.sleep,.01) for _ in range(16)]]
  for r in (1,2):
   for n in COUNTS:
    for m in MODES:
     items=fx[n,m];total=sum(len(d) for _,d,a in items)
     for g in range(GROUPS):
      order=[B[(g+i)%len(B)] for i in range(len(B))]
      if (g//len(B)+r)%2:order.reverse()
      for b in order:rows.append((r,n,m,total,g,b,*transaction(b,items,cd,pool)))
   print('pair experiment completed repeat',r,file=sys.stderr)
 write(out/'pair-transactions.csv',('repeat','sessions','workload','total_bytes','group','build','wall_ns','server_cpu_ns'),rows)
def summary(out):
 rows=list(csv.DictReader(open(out/'pair-transactions.csv')))
 k={(int(x['repeat']),int(x['sessions']),x['workload'],int(x['group']),x['build']) for x in rows}
 assert len(rows)==len(k) and k=={(r,n,m,g,b) for r in (1,2) for n in COUNTS for m in MODES for g in range(GROUPS) for b in B}
 print('repeat,sessions,workload,total_bytes,build,median_wall_ns,median_cpu_ns,aggregate_MiB_s,groups')
 for r in (1,2):
  for n in COUNTS:
   for m in MODES:
    for b in B:
     xs=[x for x in rows if (int(x['repeat']),int(x['sessions']),x['workload'],x['build'])==(r,n,m,b)]
     total=int(xs[0]['total_bytes']);assert all(int(x['total_bytes'])==total and int(x['wall_ns'])>0 and int(x['server_cpu_ns'])>=0 for x in xs)
     w=statistics.median(int(x['wall_ns']) for x in xs);c=statistics.median(int(x['server_cpu_ns']) for x in xs)
     print(r,n,m,total,b,w,c,f'{total*1e9/(MAX*w):.3f}',GROUPS,sep=',')
if __name__=='__main__':
 if sys.argv[1]=='summary':summary(pathlib.Path(sys.argv[2]))
 else:out=pathlib.Path(sys.argv[1]);run(out,pathlib.Path(sys.argv[2]));summary(out)
