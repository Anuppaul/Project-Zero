"""End-to-end native client/authority socketpair transactions with exact oracle."""
import pathlib,os,subprocess as sp,socket,tempfile,time,csv,statistics,resource
import vectors as v
R=pathlib.Path(__file__).resolve().parent
T=[v.transition(1,0xffffffff,0),v.transition(2,0,1),v.transition(3,1,0)]
A=[v.advance(0,x) for x in T];rows=[]
with tempfile.TemporaryDirectory(dir='/dev/shm') as root:
 for rep in (1,2):
  for trial in range(15):
   d=pathlib.Path(root)/f'{rep}-{trial}';d.mkdir(mode=0o700);fd=os.open(d,os.O_DIRECTORY)
   for j,rec in enumerate(T):
    for op in ('a','q'):
     before=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.perf_counter_ns()
     a,b=socket.socketpair()
     p=sp.Popen([R/'authority',str(a.fileno()),str(fd),'a'],pass_fds=(a.fileno(),fd),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE);a.close()
     p.stdin.write(v.SERVER_SK);p.stdin.close()
     q=sp.run([R/'client',str(b.fileno()),'a',op],pass_fds=(b.fileno(),),input=A[j] if op=='a' else b'',capture_output=True,timeout=7);b.close()
     rc=p.wait(timeout=7);wall=time.perf_counter_ns()-start;after=resource.getrusage(resource.RUSAGE_CHILDREN)
     assert (rc,q.returncode,q.stdout,q.stderr)==(0,0,rec,b'') and (d/'active.pkg').read_bytes()==A[j]
     rows.append((rep,trial,j+1,op,wall/1e6,((after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime))*1000))
   os.close(fd);(d/'active.pkg').unlink();d.rmdir()
with (R/'run/transactions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','trial','sequence','operation','wall_ms','combined_child_cpu_ms']);w.writerows(rows)
with (R/'run/summary.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','operation','wall_median_ms','cpu_median_ms'])
 for rep in (1,2):
  for op in ('a','q'):
   group=[r for r in rows if r[0]==rep and r[3]==op]
   w.writerow([rep,op,*[f'{statistics.median(r[i] for r in group):.3f}' for i in (4,5)]])
print('PASS',len(rows),'transactions;',2*len(rows),'native launches; exact response and authority state')
