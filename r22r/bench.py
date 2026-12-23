"""Matched transaction benchmark, Q transport vs R1 transport + cache durability."""
import pathlib,sys,os,socket,subprocess as sp,tempfile,time,csv,statistics,resource
R=pathlib.Path(__file__).resolve().parent;Q=R.parent/'r22q'
sys.path.insert(0,str(Q))
import vectors as v
T=[v.transition(1,0xffffffff,0),v.transition(2,0,1),v.transition(3,1,0)]
A=[v.advance(0,r) for r in T];rows=[]
with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
 for rep in (1,2):
  for trial in range(15):
   roots={}
   for variant in ('q','r1'):
    ad=pathlib.Path(tmp)/f'{rep}-{trial}-{variant}';ad.mkdir(mode=0o700)
    cd=ad/'cache';cd.mkdir(mode=0o700)
    roots[variant]=(ad,os.open(ad,os.O_DIRECTORY),cd,os.open(cd,os.O_DIRECTORY))
   for i,rec in enumerate(T):
    for op in ('a','q'):
     for variant in (('q','r1') if (trial+i+rep)%2 else ('r1','q')):
      ad,afd,cd,cfd=roots[variant]
      before=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.perf_counter_ns()
      a,b=socket.socketpair()
      p=sp.Popen([Q/'authority',str(a.fileno()),str(afd),'a'],pass_fds=(a.fileno(),afd),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE);a.close()
      p.stdin.write(v.SERVER_SK);p.stdin.close()
      args=[Q/'client',str(b.fileno())] if variant=='q' else [R/'cache',str(b.fileno()),str(cfd)]
      fds=(b.fileno(),) if variant=='q' else (b.fileno(),cfd)
      q=sp.run(args+['a',op],pass_fds=fds,input=A[i] if op=='a' else b'',capture_output=True,timeout=7);b.close()
      rc=p.wait(timeout=7);wall=time.perf_counter_ns()-start;after=resource.getrusage(resource.RUSAGE_CHILDREN)
      assert (rc,q.returncode,q.stdout,q.stderr)==(0,0,rec,b'') and (ad/'active.pkg').read_bytes()==A[i]
      if variant=='r1':assert (cd/'cache.pkg').read_bytes()==rec
      rows.append((rep,trial,i+1,op,variant,wall/1e6,((after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime))*1000))
   for _,afd,_,cfd in roots.values():os.close(afd);os.close(cfd)
with (R/'run/transactions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','trial','sequence','operation','variant','wall_ms','combined_child_cpu_ms']);w.writerows(rows)
with (R/'run/summary.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','operation','variant','wall_median_ms','cpu_median_ms'])
 for rep in (1,2):
  for op in ('a','q'):
   for variant in ('q','r1'):
    group=[r for r in rows if (r[0],r[3],r[4])==(rep,op,variant)]
    w.writerow([rep,op,variant,*[f'{statistics.median(r[i] for r in group):.3f}' for i in (5,6)]])
print('PASS',len(rows)//2,'matched pairs;',len(rows),'transactions;',len(rows)*2,'native launches')
