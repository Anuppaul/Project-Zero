"""Independent wire receivers, launch-inclusive client wall/CPU, live memory."""
import pathlib,sys,os,time,random,csv,statistics,socket,subprocess as sp,tempfile,concurrent.futures
from test import R,MAX,header,receipt,record,source,readall,respond,stop,exe
B=('native','dynamic','static','process');CELLS=((1,'empty'),(1,'small'),(1,'large'),(8,'mixed'),(8,'large'),(16,'mixed'),(16,'large'));GROUPS=12
def fixtures():
 rng=random.Random(2209);sizes=(0,1,4096,65536,MAX,262144,8193,MAX)
 ds={n:rng.randbytes(n) for n in sizes};acks={n:receipt(d) for n,d in ds.items()}
 def seq(n,m):
  if m=='empty':return [0]*n
  if m=='small':return [65536]*n
  if m=='large':return [MAX]*n
  return list(sizes)*(n//8)
 def items(n,m):return [(header(s)+ds[s],ds[s],acks[s]) for s in seq(n,m)]
 return {(n,m):items(n,m) for n,m in CELLS+((8,'empty'),(16,'empty'))}
def transaction(build,items,cd,pool,memory=False):
 n=len(items);pairs=[socket.socketpair() for _ in items];ps=[]
 files=[tempfile.TemporaryFile() for _ in range(n if build=='process' else 1)]
 outs=[tempfile.TemporaryFile() for _ in files]
 if build=='process':
  for f,(_,d,ack) in zip(files,items):f.write(d);f.seek(0)
 else:files[0].write(source([d for _,d,ack in items]));files[0].seek(0)
 try:
  t=time.perf_counter_ns()
  if build=='process':
   for i,(a,b) in enumerate(pairs):
    ps.append(sp.Popen([R.parent/'r22e'/'client',str(a.fileno()),'b'],pass_fds=[a.fileno()],stdin=files[i],stdout=outs[i]))
  else:
   fds=[a.fileno() for a,b in pairs];ps.append(sp.Popen([exe(build,cd),*map(str,fds)],pass_fds=fds,stdin=files[0],stdout=outs[0]))
  for a,b in pairs:a.close()
  def peer(i):
   b=pairs[i][1];wire,d,ack=items[i]
   assert readall(b)==wire,(build,i)
   if not memory:respond(b,ack)
  for f in [pool.submit(peer,i) for i in range(n)]:f.result(timeout=5)
  if memory:
   time.sleep(.02);rss=pss=0;libs=set()
   for p in ps:
    proc=pathlib.Path(f'/proc/{p.pid}')
    vals={l.split(':')[0]:int(l.split()[1]) for l in (proc/'smaps_rollup').read_text().splitlines() if l.startswith(('Rss:','Pss:'))}
    rss+=vals['Rss'];pss+=vals['Pss']
    for l in (proc/'maps').read_text().splitlines():
     c=l.split(maxsplit=5)
     if len(c)==6 and c[5].startswith('/') and ('.so' in pathlib.Path(c[5]).name or 'ld-linux' in c[5]):libs.add(c[5])
   for i,(a,b) in enumerate(pairs):respond(b,items[i][2])
  cpu=0
  for p in ps:
   pid,st,ru=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(st);assert pid==p.pid and p.returncode==0,(build,p.returncode)
   cpu+=round((ru.ru_utime+ru.ru_stime)*1e9)
  wall=time.perf_counter_ns()-t
  for i,f in enumerate(outs):
   f.seek(0);assert f.read()==(items[i][2] if build=='process' else b''.join(record(i,d,ack) for i,(_,d,ack) in enumerate(items)))
  return (rss,pss,len(libs),sum(os.stat(p).st_size for p in libs)) if memory else (wall,cpu)
 finally:
  for p in ps:stop(p)
  for a,b in pairs:a.close();b.close()
  for f in files+outs:f.close()
def write(p,cols,rows):
 with open(p,'w') as f:w=csv.writer(f);w.writerow(cols);w.writerows(rows)
def run(out,cd):
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});fx=fixtures();rows=[];mem=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
  [f.result() for f in [pool.submit(time.sleep,.01) for _ in range(16)]]
  for r in (1,2):
   for n,m in CELLS:
    items=fx[n,m];total=sum(len(d) for _,d,ack in items)
    for g in range(GROUPS):
     order=[B[(g+i)%len(B)] for i in range(len(B))]
     if (g//len(B)+r)%2:order.reverse()
     for b in order:rows.append((r,n,m,total,g,b,*transaction(b,items,cd,pool)))
   print('completed repeat',r,file=sys.stderr)
  for n in (8,16):
   for m in ('empty','large'):
    for g in range(5):
     for b in B:mem.append((n,m,g,b,*transaction(b,fx[n,m],cd,pool,True)))
 write(out/'transactions.csv',('repeat','sessions','workload','total_bytes','group','build','wall_ns','client_cpu_ns'),rows)
 write(out/'memory.csv',('sessions','workload','group','build','rss_kib','pss_kib','mapped_shared_files','mapped_shared_bytes'),mem)
def summary(out):
 rows=list(csv.DictReader(open(out/'transactions.csv')))
 keys={(int(x['repeat']),int(x['sessions']),x['workload'],int(x['group']),x['build']) for x in rows}
 assert len(rows)==len(keys) and keys=={(r,n,m,g,b) for r in (1,2) for n,m in CELLS for g in range(GROUPS) for b in B}
 print('repeat,sessions,workload,total_bytes,build,median_wall_ns,median_client_cpu_ns,aggregate_MiB_s,groups')
 for r in (1,2):
  for n,m in CELLS:
   for b in B:
    xs=[x for x in rows if (int(x['repeat']),int(x['sessions']),x['workload'],x['build'])==(r,n,m,b)]
    total=int(xs[0]['total_bytes']);assert all(int(x['total_bytes'])==total and int(x['wall_ns'])>0 and int(x['client_cpu_ns'])>=0 for x in xs)
    w=statistics.median(int(x['wall_ns']) for x in xs);c=statistics.median(int(x['client_cpu_ns']) for x in xs)
    print(r,n,m,total,b,w,c,f'{total*1e9/(MAX*w):.3f}',GROUPS,sep=',')
 rows=list(csv.DictReader(open(out/'memory.csv')))
 keys={(int(x['sessions']),x['workload'],int(x['group']),x['build']) for x in rows}
 assert len(rows)==len(keys) and keys=={(n,m,g,b) for n in (8,16) for m in ('empty','large') for g in range(5) for b in B}
 print('sessions,workload,build,median_rss_kib,median_pss_kib,mapped_shared_files,mapped_shared_bytes,groups')
 for n in (8,16):
  for m in ('empty','large'):
   for b in B:
    xs=[x for x in rows if (int(x['sessions']),x['workload'],x['build'])==(n,m,b)]
    print(n,m,b,*[statistics.median(int(x[k]) for x in xs) for k in ('rss_kib','pss_kib','mapped_shared_files','mapped_shared_bytes')],5,sep=',')
if __name__=='__main__':
 if sys.argv[1]=='summary':summary(pathlib.Path(sys.argv[2]))
 else:out=pathlib.Path(sys.argv[1]);run(out,pathlib.Path(sys.argv[2]));summary(out)
