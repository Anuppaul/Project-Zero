"""External matched healthy fresh-process timing; same pinned KI/KD children."""
import csv,os,pathlib,statistics,subprocess as sp,sys,tempfile,time
from test import R,N,PACK,check_reply
HEADS={'native':[N],'external':[sys.executable,R/'external.py']}
def main():
 rows=[]
 with tempfile.TemporaryDirectory() as d:
  base=pathlib.Path(d)
  for repeat in range(1,3):
   for initial in (0,1):
    for pair in range(20):
     for impl in list(HEADS)[::1 if pair%2==0 else -1]:
      p=base/f'{repeat}-{initial}-{pair}-{impl}';p.mkdir(mode=0o700)
      prev=None
      if initial:
       from test import invoke
       prev=check_reply(p,invoke(p),1)
      with tempfile.TemporaryFile() as src:
       src.write(PACK);src.seek(0);fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
       try:
        try:os.fstat(3)
        except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
        start=time.perf_counter_ns()
        child=sp.Popen([*HEADS[impl],'install',str(initial)],stdin=src,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
        _,st,u=os.wait4(child.pid,0);child.returncode=os.waitstatus_to_exitcode(st);wall=(time.perf_counter_ns()-start)/1e6
        o,e=child.communicate();check_reply(p,sp.CompletedProcess([],child.returncode,o,e),initial+1,prev)
        rows.append((repeat,initial,pair,impl,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss))
       finally:
        os.close(fd)
        if dummy is not None:os.close(dummy)
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','initial_generation','pair','impl','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for repeat in (1,2):
  for initial in (0,1):
   for impl in HEADS:
    v=[r for r in rows if r[:2]==(repeat,initial) and r[3]==impl];print(repeat,initial,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 print('timed launches',len(rows))
if __name__=='__main__':main()
