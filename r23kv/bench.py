"""Matched fresh-process KI/KV/C comparison; fixture setup and verification outside timing."""
import statistics,time
from parity import *
def main(base):
 heads={'KI':LEGACY,'KV':NATIVE,'C-O0':base/'sync-c-O0','C-O3':base/'sync-c-O3'};rows=[]
 bad=PACK[:192]+bytes([PACK[192]^1])+PACK[193:]
 with tempfile.TemporaryDirectory() as td:
  p=pathlib.Path(td);fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
  try:
   try:os.fstat(3)
   except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
   for rep in (1,2):
    for label,data in [('healthy',PACK),('bad-signature',bad),('recover',b'')]:
     for group in range(20):
      order=list(heads);order=order[group%4:]+order[:group%4]
      if rep==2:order.reverse()
      for impl in order:
       if label=='recover':
        refused(invoke(p,data=b''));snap=tree(p/WORK)
       with tempfile.TemporaryFile() as f:
        f.write(data);f.seek(0);start=time.perf_counter_ns()
        c=sp.Popen([heads[impl],'recover' if label=='recover' else 'create'],stdin=f,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True),cwd='/tmp',env={'PATH':''})
        out=c.stdout.read();err=c.stderr.read();_,st,u=os.wait4(c.pid,0);c.returncode=os.waitstatus_to_exitcode(st);wall=(time.perf_counter_ns()-start)/1e6;c.stdout.close();c.stderr.close()
       r=sp.CompletedProcess([],c.returncode,out,err)
       if label=='healthy':shutil.rmtree(good(r,p))
       elif label=='recover':
        assert r.returncode==0 and not err and QNAME.fullmatch(out);q=p/out.strip().decode();assert tree(q)==snap;shutil.rmtree(q)
       else:refused(r);shutil.rmtree(quarantine(p))
       assert not list(p.iterdir());rows.append((rep,label,group,impl,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss))
  finally:
   os.close(fd)
   if dummy is not None:os.close(dummy)
 with (R/'run/benchmark.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(['repeat','workload','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib']);w.writerows(rows)
 for rep in (1,2):
  for label in ('healthy','bad-signature','recover'):
   for impl in heads:
    v=[r for r in rows if r[:2]==(rep,label) and r[3]==impl]
    print(rep,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 print('timed launches',len(rows))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
