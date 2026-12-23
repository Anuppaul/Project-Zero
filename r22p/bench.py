"""Matched native lifecycle wall/CPU on tmpfs, external test harness."""
import os,pathlib,tempfile,subprocess,time,statistics,csv,random,resource,sys
R=pathlib.Path(__file__).resolve().parent;P=R.parent
sys.path.insert(0,str(P/'r22o'))
from vectors import ticket
T=(ticket(1,0xffffffff,0),ticket(2,0,1),ticket(3,1,0))
rng=random.Random(22014);rows=[]
with tempfile.TemporaryDirectory(dir='/dev/shm') as temp:
 for rep in (1,2):
  for trial in range(15):
   variants=['O','P'];rng.shuffle(variants)
   for v in variants:
    root=pathlib.Path(temp)/v;root.mkdir()
    d=root/'cache';d.mkdir(mode=0o700);a=root/'anchor';a.mkdir(mode=0o700)
    for j,b in enumerate(T):
     p=d/str(j);p.write_bytes(b);p.chmod(0o600)
    f=os.open(d,os.O_DIRECTORY);af=os.open(a,os.O_DIRECTORY)
    for j,op in enumerate('iur'):
     cmd=[str(P/'r22o/lifecycle'),str(f),op,str(j)] if v=='O' else [str(R/'lifecycle'),str(af),str(f),op,str(j)]
     before=resource.getrusage(resource.RUSAGE_CHILDREN);t=time.perf_counter_ns()
     subprocess.run(cmd,pass_fds=(af,f),check=True)
     wall=time.perf_counter_ns()-t;after=resource.getrusage(resource.RUSAGE_CHILDREN)
     assert (d/'active.pkg').read_bytes()==T[j]
     if v=='P':assert (a/'active.pkg').read_bytes()==T[j]
     rows.append((rep,trial,v,op,wall/1e6,((after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime))*1000))
    os.close(f);os.close(af)
    for p in (a,d):
     for x in p.iterdir():x.unlink()
     p.rmdir()
    root.rmdir()
with (R/'run/transactions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','trial','variant','operation','wall_ms','child_cpu_ms']);w.writerows(rows)
with (R/'run/summary.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','operation','O_wall_ms','P_wall_ms','O_cpu_ms','P_cpu_ms'])
 for rep in (1,2):
  for op in 'iur':
   s=[statistics.median(r[i] for r in rows if r[0]==rep and r[2]==v and r[3]==op) for i in (4,5) for v in ('O','P')]
   w.writerow([rep,op,*[f'{x:.3f}' for x in s]])
print('PASS',len(rows),'launches, exact active/cache records')
