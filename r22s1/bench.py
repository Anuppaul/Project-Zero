"""Matched Q per-transaction worker vs persistent S1 handoff, external harness."""
import pathlib,os,tempfile,time,resource,csv,statistics,socket,subprocess as sp
import test as x
R=pathlib.Path(__file__).resolve().parent;Q=R.parent/'r22q'
rows=[];cpu=[]
def total():r=resource.getrusage(resource.RUSAGE_CHILDREN);return (r.ru_utime+r.ru_stime)*1000
def standalone(fd,op,ticket,record):
 a,b=socket.socketpair()
 p=sp.Popen([Q/'authority',str(a.fileno()),str(fd),'a'],pass_fds=(a.fileno(),fd),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE);a.close()
 p.stdin.write(x.v.SERVER_SK);p.stdin.close()
 with b:
  q=sp.run([Q/'client',str(b.fileno()),'a',op],input=ticket,pass_fds=(b.fileno(),),capture_output=True,timeout=7)
 assert (q.returncode,q.stdout,q.stderr)==(0,record,b'') and p.wait(timeout=7)==0
with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
 for rep in (1,2):
  for variant in (('Q','S1') if rep==1 else ('S1','Q')):
   d,fd=x.root(pathlib.Path(tmp),f'{rep}-{variant}')
   begin=total();start_batch=time.perf_counter_ns()
   if variant=='S1':e=x.Handoff();p=x.start(e,fd)
   for i in range(1,46):
    rec=x.v.transition(i,0xffffffff if i==1 else i%2,0 if i==1 else 1-i%2);ticket=x.v.advance(0,rec)
    for op in ('a','q'):
     start=time.perf_counter_ns()
     if variant=='Q':standalone(fd,op,ticket if op=='a' else b'',rec)
     else:x.transact(e,op=op,ticket=ticket if op=='a' else b'',record=rec)
     rows.append((rep,i,op,variant,(time.perf_counter_ns()-start)/1e6))
     assert (d/'active.pkg').read_bytes()==ticket
   if variant=='S1':x.finish(p);e.close()
   cpu.append((rep,variant,90,(time.perf_counter_ns()-start_batch)/1e6,total()-begin));os.close(fd)
with (R/'run/transactions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','sequence','operation','variant','wall_ms']);w.writerows(rows)
with (R/'run/summary.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','operation','Q_wall_median_ms','S1_wall_median_ms'])
 for rep in (1,2):
  for op in ('a','q'):
   w.writerow([rep,op,*[f'{statistics.median(r[4] for r in rows if (r[0],r[2],r[3])==(rep,op,v)):.3f}' for v in ('Q','S1')]])
with (R/'run/batch.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','variant','operations','batch_wall_ms','reaped_child_cpu_ms']);w.writerows(cpu)
print('PASS',len(rows)//2,'matched pairs;',len(rows),'transactions; batch CPU includes service startup and reaping')
