"""Matched launch-inclusive transactions; independent socket oracle; no native code generation."""
import csv,sys,os,time,socket,subprocess as sp,tempfile,statistics,pathlib,random,concurrent.futures
from test import R,MAX,header,receipt,record,readall,stop,exe,source
B=('native','dynamic','static','process');COUNTS=(1,8,16);SIZES=(0,65536,MAX);GROUPS=8
def transaction(build,n,d,ack,cd,pool,measure='time'):
 pairs=[socket.socketpair() for _ in range(n)];ps=[]
 process=build=='process'
 ins=[tempfile.TemporaryFile() for _ in range(n if process else 1)]
 outs=[tempfile.TemporaryFile() for _ in ins]
 try:
  wire=header(len(d))+d
  want=b''.join(record(i,d,ack) for i in range(n))
  for f in ins:f.write(d if process else source([d]*n));f.seek(0)
  t=time.perf_counter_ns()
  if process:
   for i,(a,b) in enumerate(pairs):
    ps.append(sp.Popen([R.parent/'r22e'/'client',str(a.fileno()),'b'],pass_fds=[a.fileno()],stdin=ins[i],stdout=outs[i]))
  else:
   fds=[a.fileno() for a,b in pairs]
   ps.append(sp.Popen([exe(build,cd),*map(str,fds)],pass_fds=fds,stdin=ins[0],stdout=outs[0]))
  for a,b in pairs:a.close()
  startup=None
  if measure=='startup':
   assert n==1 and d==b''
   b=pairs[0][1];b.settimeout(3);h=bytearray()
   while len(h)<16:
    x=b.recv(16-len(h));assert x;h+=x
   startup=time.perf_counter_ns()-t;assert h==header(0)
   assert readall(b)==b'';b.sendall(ack);b.shutdown(socket.SHUT_WR)
  else:
   def peer(i):
    b=pairs[i][1];assert readall(b)==wire
    if measure!='memory':b.sendall(ack);b.shutdown(socket.SHUT_WR)
   for f in [pool.submit(peer,i) for i in range(n)]:f.result(timeout=4)
  if measure=='memory':
   time.sleep(.02);rss=pss=0;libs=set()
   for p in ps:
    proc=pathlib.Path(f'/proc/{p.pid}')
    vals={l.split(':')[0]:int(l.split()[1]) for l in (proc/'smaps_rollup').read_text().splitlines() if l.startswith(('Rss:','Pss:'))}
    rss+=vals['Rss'];pss+=vals['Pss']
    for l in (proc/'maps').read_text().splitlines():
     c=l.split(maxsplit=5)
     if len(c)==6 and c[5].startswith('/') and ('.so' in pathlib.Path(c[5]).name or 'ld-linux' in c[5]):libs.add(c[5])
   for a,b in pairs:b.sendall(ack);b.shutdown(socket.SHUT_WR)
  cpu=0
  for p in ps:
   pid,st,ru=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(st);assert pid==p.pid and p.returncode==0,(build,n,len(d),p.returncode)
   cpu+=round((ru.ru_utime+ru.ru_stime)*1e9)
  wall=time.perf_counter_ns()-t
  for f in outs:f.seek(0);assert f.read()==(ack if process else want)
  if measure=='memory':return rss,pss,len(libs),sum(os.stat(p).st_size for p in libs)
  if measure=='startup':return startup
  return wall,cpu
 finally:
  for p in ps:stop(p)
  for a,b in pairs:a.close();b.close()
  for f in ins+outs:f.close()
def write(path,cols,rows):
 with open(path,'w') as f:w=csv.writer(f);w.writerow(cols);w.writerows(rows)
def order(r,g):
 o=[B[(g+i)%4] for i in range(4)]
 if (g//4+r)%2:o.reverse()
 return o
def run(out,cd):
 rng=random.Random(2208);ds={n:rng.randbytes(n) for n in SIZES};acks={n:receipt(d) for n,d in ds.items()}
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 rows=[];mem=[];starts=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
  for f in [pool.submit(time.sleep,.01) for _ in range(16)]:f.result()
  for r in (1,2):
   for n in COUNTS:
    for size in SIZES:
     for g in range(GROUPS):
      for b in order(r,g):rows.append((r,n,size,g,b,*transaction(b,n,ds[size],acks[size],cd,pool)))
     print('repeat',r,'sessions',n,'bytes',size,'complete',flush=True)
  for r in (1,2):
   for g in range(16):
    for b in order(r,g):starts.append((r,g,b,transaction(b,1,ds[0],acks[0],cd,pool,'startup')))
  for n in (8,16):
   for size in (0,MAX):
    for k in range(5):
     for b in order(1,k):mem.append((n,size,k,b,*transaction(b,n,ds[size],acks[size],cd,pool,'memory')))
 write(out/'transactions.csv',('repeat','sessions','bytes_per_session','group','build','wall_ns','client_cpu_ns'),rows)
 write(out/'startup.csv',('repeat','group','build','first_header_ns'),starts)
 write(out/'memory.csv',('sessions','bytes_per_session','observation','build','rss_kib','pss_kib','mapped_shared_files','mapped_shared_bytes'),mem)
def summary(out):
 rows=list(csv.DictReader(open(out/'transactions.csv')))
 keys={(int(x['repeat']),int(x['sessions']),int(x['bytes_per_session']),int(x['group']),x['build']) for x in rows}
 assert len(keys)==len(rows) and keys=={(r,n,s,g,b) for r in (1,2) for n in COUNTS for s in SIZES for g in range(GROUPS) for b in B}
 vals=[]
 for r in (1,2):
  for n in COUNTS:
   for s in SIZES:
    for b in B:
     xs=[x for x in rows if (int(x['repeat']),int(x['sessions']),int(x['bytes_per_session']),x['build'])==(r,n,s,b)]
     assert all(int(x['wall_ns'])>0 and int(x['client_cpu_ns'])>=0 for x in xs)
     w=statistics.median(int(x['wall_ns']) for x in xs);c=statistics.median(int(x['client_cpu_ns']) for x in xs)
     vals.append((r,n,s,b,w,c,f'{n*s*1e9/(1048576*w):.3f}',GROUPS))
 write(out/'summary.csv',('repeat','sessions','bytes_per_session','build','median_wall_ns','median_client_cpu_ns','aggregate_MiB_s','groups'),vals)
 rows=list(csv.DictReader(open(out/'memory.csv')))
 keys={(int(x['sessions']),int(x['bytes_per_session']),int(x['observation']),x['build']) for x in rows}
 assert len(keys)==len(rows) and keys=={(n,s,k,b) for n in (8,16) for s in (0,MAX) for k in range(5) for b in B}
 vals=[]
 for n in (8,16):
  for s in (0,MAX):
   for b in B:
    xs=[x for x in rows if (int(x['sessions']),int(x['bytes_per_session']),x['build'])==(n,s,b)]
    vals.append((n,s,b,*[statistics.median(int(x[k]) for x in xs) for k in ('rss_kib','pss_kib','mapped_shared_files','mapped_shared_bytes')],5))
 write(out/'memory-summary.csv',('sessions','bytes_per_session','build','median_rss_kib','median_pss_kib','mapped_shared_files','mapped_shared_bytes','observations'),vals)
 rows=list(csv.DictReader(open(out/'startup.csv')))
 keys={(int(x['repeat']),int(x['group']),x['build']) for x in rows}
 assert len(keys)==len(rows) and keys=={(r,g,b) for r in (1,2) for g in range(16) for b in B}
 vals=[(r,b,statistics.median(int(x['first_header_ns']) for x in rows if (int(x['repeat']),x['build'])==(r,b)),16) for r in (1,2) for b in B]
 write(out/'startup-summary.csv',('repeat','build','median_first_header_ns','groups'),vals)
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1])
 if len(sys.argv)>2:run(out,pathlib.Path(sys.argv[2]))
 summary(out)
