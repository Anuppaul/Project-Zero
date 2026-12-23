"""Matched lifecycle launches on tmpfs; external timing only."""
import os,pathlib,tempfile,subprocess,time,statistics,csv,random,resource
from vectors import ticket,RELEASES
R=pathlib.Path(__file__).resolve().parent;P=R.parent
T=(ticket(1,0xffffffff,0),ticket(2,0,1),ticket(3,1,0))
rng=random.Random(22013);rows=[]
with tempfile.TemporaryDirectory(dir='/dev/shm') as temp:
 for rep in (1,2):
  for trial in range(15):
   variants=['N','O'];rng.shuffle(variants)
   for v in variants:
    d=pathlib.Path(temp)/v;d.mkdir(mode=0o700)
    for j,i in enumerate((0,1,0)):
     p=d/str(j);p.write_bytes(RELEASES[i] if v=='N' else T[j]);p.chmod(0o600)
    fd=os.open(d,os.O_DIRECTORY)
    for j,op in enumerate('iur'):
     cmd=[str(P/'r22n/lifecycle' if v=='N' else R/'lifecycle'),str(fd),op,str(j)]
     before=resource.getrusage(resource.RUSAGE_CHILDREN);t=time.perf_counter_ns()
     subprocess.run(cmd,pass_fds=(fd,),check=True)
     wall=time.perf_counter_ns()-t;after=resource.getrusage(resource.RUSAGE_CHILDREN)
     assert (d/'active.pkg').read_bytes()==(d/str(j)).read_bytes()
     rows.append((rep,trial,v,op,wall/1e6,((after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime))*1000))
    os.close(fd)
    for p in d.iterdir():p.unlink()
    d.rmdir()
with (R/'run/transactions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','trial','variant','operation','wall_ms','child_cpu_ms']);w.writerows(rows)
with (R/'run/summary.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','operation','N_wall_ms','O_wall_ms','N_cpu_ms','O_cpu_ms'])
 for rep in (1,2):
  for op in 'iur':
   s=[statistics.median(r[i] for r in rows if r[0]==rep and r[2]==v and r[3]==op) for i in (4,5) for v in ('N','O')]
   w.writerow([rep,op,*[f'{x:.3f}' for x in s]])
print('PASS',len(rows),'launches, exact complete active record after every operation')
