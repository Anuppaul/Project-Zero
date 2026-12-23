"""Matched native-only lifecycle comparison, external timing on tmpfs."""
import os,pathlib,tempfile,subprocess,time,statistics,csv,random,resource
R=pathlib.Path(__file__).resolve().parent;P=R.parent
V0=(P/'r22h/network-sdk.bin').read_bytes();V1=(P/'r22j/network-sdk-v1.1.bin').read_bytes()
rng=random.Random(22011);rows=[]
with tempfile.TemporaryDirectory(dir='/dev/shm') as temp:
 for rep in (1,2):
  for trial in range(15):
   variants=['M','N'];rng.shuffle(variants)
   for variant in variants:
    d=pathlib.Path(temp)/variant;d.mkdir(mode=0o700)
    for n,b in [('old',V0),('new',V1)]:
     (d/n).write_bytes(((P/('r22l/v0.manifest' if n=='old' else 'r22l/v1.manifest')).read_bytes())+b);(d/n).chmod(0o600)
    fd=os.open(d,os.O_DIRECTORY)
    for op,n,want in [('i','old',V0),('u','new',V1),('r','old',V0)]:
     cmd=[str(P/'r22m/lifecycle'),str(fd),op,n] if variant=='M' else [str(R/'lifecycle'),str(fd),op,n]
     before=resource.getrusage(resource.RUSAGE_CHILDREN);t=time.perf_counter_ns()
     p=subprocess.run(cmd,pass_fds=(fd,),check=True)
     elapsed=time.perf_counter_ns()-t;after=resource.getrusage(resource.RUSAGE_CHILDREN)
     assert (d/'active.pkg').read_bytes()==(want if variant=='M' else (d/n).read_bytes())
     rows.append((rep,trial,variant,op,elapsed/1e6,((after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime))*1000))
    os.close(fd)
    for p in d.iterdir():p.unlink()
    d.rmdir()
with (R/'run/transactions.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','trial','variant','operation','wall_ms','child_cpu_ms']);w.writerows(rows)
with (R/'run/summary.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['repeat','operation','M_wall_ms','N_wall_ms','M_cpu_ms','N_cpu_ms'])
 for rep in (1,2):
  for op in 'iur':
   s=[statistics.median(r[i] for r in rows if r[0]==rep and r[2]==v and r[3]==op) for i in (4,5) for v in ('M','N')]
   w.writerow([rep,op,*[f'{x:.3f}' for x in s]])
print('PASS',len(rows),'launches, exact active bytes after each')
