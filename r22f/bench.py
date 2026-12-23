"""Matched independent wire clients, launch-inclusive batch wall/CPU, live memory."""
import csv,sys,os,time,socket,subprocess as sp,tempfile,statistics,pathlib,random,concurrent.futures
from test import R,MAX,header,receipt,record,readall,stop,exe
B=('native','dynamic','static','process'); COUNTS=(1,8); SIZES=(0,65536,MAX); GROUPS=12
def transaction(build, n, d, ack, cd, pool, memory=False):
 pairs=[socket.socketpair() for _ in range(n)];ps=[]; outs=[tempfile.TemporaryFile() for _ in range(n if build=='process' else 1)]
 try:
  wire=header(len(d))+d
  expect=[record(i,d,ack) for i in range(n)]
  t=time.perf_counter_ns()
  if build=='process':
   for i,(a,b) in enumerate(pairs):
    ps.append(sp.Popen([R.parent/'r22e'/'server',str(a.fileno()),'b'],pass_fds=[a.fileno()],stdout=outs[i]))
  else:
   fds=[a.fileno() for a,b in pairs]
   ps.append(sp.Popen([exe(build,cd),*map(str,fds)],pass_fds=fds,stdout=outs[0]))
  for a,b in pairs:a.close()
  def send(i):
   b=pairs[i][1];b.settimeout(3);b.sendall(wire)
   if not memory:b.shutdown(socket.SHUT_WR);assert readall(b)==ack
  for f in [pool.submit(send,i) for i in range(n)]:f.result(timeout=4)
  if memory:
   time.sleep(.02);rss=pss=0;libs=set()
   for p in ps:
    proc=pathlib.Path(f'/proc/{p.pid}')
    vals={l.split(':')[0]:int(l.split()[1]) for l in (proc/'smaps_rollup').read_text().splitlines() if l.startswith(('Rss:','Pss:'))}
    rss+=vals['Rss'];pss+=vals['Pss']
    for l in (proc/'maps').read_text().splitlines():
     c=l.split(maxsplit=5)
     if len(c)==6 and c[5].startswith('/') and ('.so' in pathlib.Path(c[5]).name or 'ld-linux' in c[5]):libs.add(c[5])
   for a,b in pairs:b.shutdown(socket.SHUT_WR);assert readall(b)==ack
  cpu=0
  for p in ps:
   pid,st,ru=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(st);assert pid==p.pid and p.returncode==0
   cpu+=round((ru.ru_utime+ru.ru_stime)*1e9)
  wall=time.perf_counter_ns()-t
  for i,f in enumerate(outs):f.seek(0);assert f.read()==(d if build=='process' else b''.join(expect))
  return (rss,pss,len(libs),sum(os.stat(p).st_size for p in libs)) if memory else (wall,cpu)
 finally:
  for p in ps:stop(p)
  for a,b in pairs:a.close();b.close()
  for f in outs:f.close()
def write(path,cols,rows):
 with open(path,'w') as f:w=csv.writer(f);w.writerow(cols);w.writerows(rows)
def run(out,cd):
 rng=random.Random(2207);ds={n:rng.randbytes(n) for n in SIZES};acks={n:receipt(d) for n,d in ds.items()}
 if hasattr(os,'sched_setaffinity'):os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 rows=[];mem=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
  [f.result() for f in [pool.submit(time.sleep,.01) for _ in range(8)]]
  for r in (1,2):
   for n in COUNTS:
    for size in SIZES:
     for g in range(GROUPS):
      order=[B[(g+i)%4] for i in range(4)]
      if (g//4+r)%2:order.reverse()
      for b in order:rows.append((r,n,size,g,b,*transaction(b,n,ds[size],acks[size],cd,pool)))
  for size in (0,MAX):
   for k in range(5):
    for b in B:mem.append((8,size,k,b,*transaction(b,8,ds[size],acks[size],cd,pool,True)))
 write(out/'transactions.csv',('repeat','sessions','bytes_per_session','group','build','wall_ns','server_cpu_ns'),rows)
 write(out/'memory.csv',('sessions','bytes_per_session','observation','build','rss_kib','pss_kib','mapped_shared_files','mapped_shared_bytes'),mem)
def summary(out):
 rows=list(csv.DictReader(open(out/'transactions.csv')))
 keys={(int(x['repeat']),int(x['sessions']),int(x['bytes_per_session']),int(x['group']),x['build']) for x in rows}
 assert len(keys)==len(rows) and keys=={(r,n,s,g,b) for r in (1,2) for n in COUNTS for s in SIZES for g in range(GROUPS) for b in B}
 print('repeat,sessions,bytes_per_session,build,median_wall_ns,median_server_cpu_ns,aggregate_MiB_s,groups')
 for r in (1,2):
  for n in COUNTS:
   for s in SIZES:
    for b in B:
     xs=[x for x in rows if (int(x['repeat']),int(x['sessions']),int(x['bytes_per_session']),x['build'])==(r,n,s,b)]
     assert all(int(x['wall_ns'])>0 and int(x['server_cpu_ns'])>=0 for x in xs)
     w=statistics.median(int(x['wall_ns']) for x in xs);c=statistics.median(int(x['server_cpu_ns']) for x in xs)
     print(r,n,s,b,w,c,f'{n*s*1e9/(1048576*w):.3f}',GROUPS,sep=',')
 rows=list(csv.DictReader(open(out/'memory.csv')))
 keys={(int(x['sessions']),int(x['bytes_per_session']),int(x['observation']),x['build']) for x in rows}
 assert len(keys)==len(rows) and keys=={(8,s,k,b) for s in (0,MAX) for k in range(5) for b in B}
 print('sessions,bytes_per_session,build,median_rss_kib,median_pss_kib,mapped_shared_files,mapped_shared_bytes,observations')
 for s in (0,MAX):
  for b in B:
   xs=[x for x in rows if int(x['bytes_per_session'])==s and x['build']==b]
   print(8,s,b,*[statistics.median(int(x[k]) for x in xs) for k in ('rss_kib','pss_kib','mapped_shared_files','mapped_shared_bytes')],5,sep=',')
if __name__=='__main__':
 if sys.argv[1]=='summary':summary(pathlib.Path(sys.argv[2]))
 else:
  out=pathlib.Path(sys.argv[1]);run(out,pathlib.Path(sys.argv[2]));summary(out)
