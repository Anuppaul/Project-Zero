"""Matched first/replacement signed install timing; fixture setup and validation outside timing."""
from parity import *
import statistics
def main(base):
 heads={'KJ':LEGACY,'KX':N,'C-O0':base/'install-c-O0','C-O3':base/'install-c-O3'};rows=[]
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td)
  for rep in (1,2):
   for initial in (0,1):
    for group in range(10):
     order=list(heads);order=order[group%4:]+order[:group%4]
     if rep==2:order.reverse()
     for impl in order:
      p=t/'parent';p.mkdir(mode=0o700);prev=check_reply(p,invoke(p),1) if initial else None
      fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
      try:
       try:os.fstat(3)
       except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
       with tempfile.TemporaryFile() as f:
        f.write(PACK);f.seek(0);start=time.perf_counter_ns()
        c=sp.Popen([heads[impl],'install',str(initial)],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True),cwd='/tmp',env={'PATH':'','LC_ALL':'C'})
        o=c.stdout.read();e=c.stderr.read();_,s,u=os.wait4(c.pid,0);wall=(time.perf_counter_ns()-start)/1e6;c.returncode=os.waitstatus_to_exitcode(s);c.stdout.close();c.stderr.close()
       check_reply(p,sp.CompletedProcess([],c.returncode,o,e),initial+1,prev)
       rows.append((rep,initial,group,impl,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss))
      finally:
       os.close(fd)
       if dummy is not None:os.close(dummy)
      shutil.rmtree(p)
 with (R/'run/benchmark.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(('repeat','initial_generation','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for rep in (1,2):
  for initial in (0,1):
   for impl in heads:
    v=[r for r in rows if r[:2]==(rep,initial) and r[3]==impl];print(rep,initial,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 print('timed launches',len(rows))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
