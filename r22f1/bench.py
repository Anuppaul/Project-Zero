"""Paired large/mixed batches and native diagnostic poll counts. No tracing timing used."""
import pathlib,sys,os,time,random,csv,statistics,socket,subprocess as sp,tempfile,concurrent.futures,struct
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22f'))
from test import header,receipt,record,readall,stop,MAX
B=('frozen','reuse','dynamic','static','process'); COUNTS=(8,16); MODES=('large','mixed'); GROUPS=12
def fixture():
 rng=random.Random(2208);sizes=(0,1,4096,65536,MAX,262144,8193,MAX)
 ds={n:rng.randbytes(n) for n in set(sizes)};acks={n:receipt(d) for n,d in ds.items()}
 return {(n,m):[(header(s)+ds[s],ds[s],acks[s]) for s in ([MAX]*n if m=='large' else list(sizes)*(n//8))] for n in COUNTS for m in MODES}
def transaction(build,items,cd,pool,diag=False):
 n=len(items);pairs=[socket.socketpair() for _ in items];ps=[];outs=[tempfile.TemporaryFile() for _ in range(n if build=='process' else 1)]
 expect=[record(i,d,a) for i,(_,d,a) in enumerate(items)]
 log=tempfile.TemporaryFile()
 try:
  t=time.perf_counter_ns()
  if build=='process':
   for i,(a,b) in enumerate(pairs):ps.append(sp.Popen([R.parent/'r22e'/'server',str(a.fileno()),'b'],pass_fds=[a.fileno()],stdout=outs[i]))
  else:
   fds=[a.fileno() for a,b in pairs]
   e=R/('diag-'+build) if diag else R.parent/'r22f'/'server' if build=='frozen' else R/'server' if build=='reuse' else R/'pair-server' if build=='pair' else cd/build
   ps.append(sp.Popen([e,*map(str,fds)],pass_fds=fds,stdout=outs[0],stderr=log if diag else None))
  for a,b in pairs:a.close()
  def peer(i):
   b=pairs[i][1];b.settimeout(4);b.sendall(items[i][0]);b.shutdown(socket.SHUT_WR);assert readall(b)==items[i][2],(build,i)
  for f in [pool.submit(peer,i) for i in range(n)]:f.result(timeout=5)
  cpu=0
  for p in ps:
   pid,st,ru=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(st);assert p.returncode==0 and pid==p.pid
   cpu+=round((ru.ru_utime+ru.ru_stime)*1e9)
  wall=time.perf_counter_ns()-t
  for i,f in enumerate(outs):f.seek(0);assert f.read()==(items[i][1] if build=='process' else b''.join(expect))
  if diag:
   log.seek(0);return struct.unpack('<QQQQ',log.read())
  return wall,cpu
 finally:
  for p in ps:stop(p)
  for a,b in pairs:a.close();b.close()
  for f in outs:f.close()
  log.close()
def write(p,cols,rows):
 with open(p,'w') as f:w=csv.writer(f);w.writerow(cols);w.writerows(rows)
def run(out,cd):
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 fx=fixture();rows=[];diag=[]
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
   print('completed repeat',r,file=sys.stderr)
  for n in COUNTS:
   for m in MODES:
    for g in range(5):
     for b in ('frozen','reuse'):diag.append((n,m,g,b,*transaction(b,fx[n,m],cd,pool,True)))
 write(out/'transactions.csv',('repeat','sessions','workload','total_bytes','group','build','wall_ns','server_cpu_ns'),rows)
 write(out/'poll-counts.csv',('sessions','workload','group','build','poll_attempts','reuse_scans','step_calls','ready_calls'),diag)
def summary(out):
 rows=list(csv.DictReader(open(out/'transactions.csv')))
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
 rows=list(csv.DictReader(open(out/'poll-counts.csv')))
 k={(int(x['sessions']),x['workload'],int(x['group']),x['build']) for x in rows}
 assert len(rows)==len(k) and k=={(n,m,g,b) for n in COUNTS for m in MODES for g in range(5) for b in ('frozen','reuse')}
 print('sessions,workload,build,median_poll_attempts,median_reuse_scans,median_step_calls,median_ready_calls,groups')
 for n in COUNTS:
  for m in MODES:
   for b in ('frozen','reuse'):
    xs=[x for x in rows if (int(x['sessions']),x['workload'],x['build'])==(n,m,b)]
    print(n,m,b,*[statistics.median(int(x[p]) for x in xs) for p in ('poll_attempts','reuse_scans','step_calls','ready_calls')],5,sep=',')
if __name__=='__main__':
 if sys.argv[1]=='summary':summary(pathlib.Path(sys.argv[2]))
 else:out=pathlib.Path(sys.argv[1]);run(out,pathlib.Path(sys.argv[2]));summary(out)
