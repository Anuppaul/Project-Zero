"""Matched S4/S5 role-gate overhead, equal roles, same authenticated workload."""
import pathlib,os,tempfile,time,resource,csv,statistics,subprocess as sp
import test as x
R=pathlib.Path(__file__).resolve().parent
rows=[];cpu=[]
def total():
 r=resource.getrusage(resource.RUSAGE_CHILDREN);return (r.ru_utime+r.ru_stime)*1000
with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
 for rep in (1,2):
  for variant in (('S4','S5') if rep==1 else ('S5','S4')):
   d,fd=x.root(pathlib.Path(tmp),f'{rep}-{variant}')
   begin=total();start_batch=time.perf_counter_ns()
   e=x.Handoff()
   if variant=='S5':p=x.start(e,fd)
   else:
    p=sp.Popen([R.parent/'r22s4/authority-handoff',str(e.fileno()),str(fd),'a',str(os.getuid()),str(os.getuid()),str(os.getpid()),str(os.geteuid()),str(os.getegid())],pass_fds=(e.fileno(),fd),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
    p.stdin.write(x.v.SERVER_SK);p.stdin.close()
   try:
    for i in range(1,46):
     rec=x.v.transition(i,0xffffffff if i==1 else i%2,0 if i==1 else 1-i%2);ticket=x.v.advance(0,rec)
     for op in ('a','q'):
      start=time.perf_counter_ns()
      x.transact(e,op=op,ticket=ticket if op=='a' else b'',record=rec)
      rows.append((rep,i,op,variant,(time.perf_counter_ns()-start)/1e6))
      assert (d/'active.pkg').read_bytes()==ticket
   finally:x.finish(p);e.close();os.close(fd)
   cpu.append((rep,variant,90,(time.perf_counter_ns()-start_batch)/1e6,total()-begin))
for name,header,data in [
 ('transactions.csv',['repeat','sequence','operation','variant','wall_ms'],rows),
 ('summary.csv',['repeat','operation','S4_wall_median_ms','S5_wall_median_ms'],[(r,o,*[f'{statistics.median(x[4] for x in rows if (x[0],x[2],x[3])==(r,o,v)):.3f}' for v in ('S4','S5')]) for r in (1,2) for o in ('a','q')]),
 ('batch.csv',['repeat','variant','operations','batch_wall_ms','reaped_child_cpu_ms'],cpu)]:
 with (R/'run'/name).open('w') as f:
  w=csv.writer(f);w.writerow(header);w.writerows(data)
print('PASS',len(rows)//2,'matched pairs;',len(rows),'transactions')
