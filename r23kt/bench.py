"""Paired fresh process benchmarking, identical fixtures, wall/CPU/wait4 RSS."""
import statistics
from test import *
def main(base):
 heads={'R23-B':LEGACY,'native-FD':NATIVE,'C-O0':base/'verify-c-O0','C-O3':base/'verify-c-O3'};rows=[]
 with tempfile.TemporaryDirectory() as td:
  root=pathlib.Path(td);jobs={}
  for label,mutation in [('healthy',None),('early-reject','ABI.md'),('late-reject','tools/smoke.py')]:
   p=root/label;make(p)
   if mutation:
    q=p/mutation;b=bytearray(q.read_bytes());b[len(b)//2]^=1;q.write_bytes(b)
   jobs[label]=(p,2 if mutation else 0)
  for rep in (1,2):
   for label,(p,want) in jobs.items():
    before=snap(p)
    for group in range(20):
     order=list(heads);order=order[group%4:]+order[:group%4]
     if rep==2:order.reverse()
     fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
     try:
      try:os.fstat(3)
      except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
      for impl in order:
       args=[heads[impl],p] if impl=='R23-B' else [heads[impl]]
       start=time.perf_counter_ns()
       c=sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True),cwd='/tmp',env={'PATH':''})
       out=c.stdout.read();err=c.stderr.read();_,st,u=os.wait4(c.pid,0);c.returncode=os.waitstatus_to_exitcode(st);wall=(time.perf_counter_ns()-start)/1e6
       assert (c.returncode,out,err)==(want,b'',b'');c.stdout.close();c.stderr.close()
       rows.append((rep,label,group,impl,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss))
     finally:
      os.close(fd)
      if dummy is not None:os.close(dummy)
    assert snap(p)==before
 with (R/'run/benchmark.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(['repeat','workload','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib']);w.writerows(rows)
 for rep in (1,2):
  for label in jobs:
   for impl in heads:
    v=[r for r in rows if r[:2]==(rep,label) and r[3]==impl]
    print(rep,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 print('timed launches',len(rows))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
