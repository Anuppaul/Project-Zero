"""Matched P local-anchor vs R2 authenticated transport activation and consumer operations."""
import pathlib,os,tempfile,time,resource,csv,statistics
import test as x
R=pathlib.Path(__file__).resolve().parent
rows=[]
with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
 t=pathlib.Path(tmp);ad,afd=x.root(t,'authority');cd,cfd=x.root(t,'cache');pa,pafd=x.root(t,'local-anchor');pc,pcfd=x.root(t,'local-cache')
 for rep in (1,2):
  for trial in range(15):
   for i in (0,1): # alternate real authorized minor; reset trusted lab state outside timed region
    if i==0:
     if (ad/'active.pkg').exists():(ad/'active.pkg').unlink()
    x.advance(afd,cfd,0,i)
    x.put(pa/'active.pkg',x.T[i]);x.put(pc/'active.pkg',x.T[i])
    for app,body in (('exchange',b'abc'),('exchange',bytes(range(256))*256),('ping',b'')):
     for variant in (('P','R2') if (rep+trial+i)%2 else ('R2','P')):
      before=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.perf_counter_ns()
      if variant=='R2':
       p,s=x.authority(afd);q,d=x.launch(s,cfd,0,app,body)
      else:q,d=x.launch(None,pcfd,0,app,body,variant='P',anchor=pafd)
      x.finish(q,d,app,body,minor=i)
      if variant=='R2':assert p.wait(timeout=7)==0
      wall=time.perf_counter_ns()-start;after=resource.getrusage(resource.RUSAGE_CHILDREN)
      rows.append((rep,trial,i,app,len(body),variant,wall/1e6,((after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime))*1000))
 for fd in (afd,cfd,pafd,pcfd):os.close(fd)
with (R/'run/transactions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','trial','minor','app','payload_bytes','variant','wall_ms','combined_child_cpu_ms']);w.writerows(rows)
with (R/'run/summary.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','app','payload_bytes','variant','wall_median_ms','cpu_median_ms'])
 for rep in (1,2):
  for app,size in (('exchange',3),('exchange',65536),('ping',0)):
   for variant in ('P','R2'):
    g=[r for r in rows if (r[0],r[3],r[4],r[5])==(rep,app,size,variant)]
    w.writerow([rep,app,size,variant,*[f'{statistics.median(r[i] for r in g):.3f}' for i in (6,7)]])
print('PASS',len(rows)//2,'pairs;',len(rows),'operations;',len(rows)//2*3,'timed native launches')
