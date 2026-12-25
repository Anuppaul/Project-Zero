"""Paired fresh process lifecycle comparisons; state reset and verification outside timing."""
from compare import *
import statistics
def main(base):
 heads={'KD':LEGACY,'KW':NATIVE,'C-O0':base/'lifecycle-c-O0','C-O3':base/'lifecycle-c-O3'};rows=[]
 with tempfile.TemporaryDirectory() as td:
  root=pathlib.Path(td);a,b=[stage(root).name for _ in range(2)]
  cases=[('first-activate',None,False,['activate','0',a],state(1,a)),('replacement',state(1,a),False,['activate','1',b],state(2,b,a)),('active-status',state(2,b,a),True,['status'],state(2,b,a)),('active-recover',state(2,b,a),True,['recover'],state(2,b,a)),('rollback',state(2,b,a),False,['rollback','2'],state(3,a))]
  for rep in (1,2):
   for label,prior,residue,args,want in cases:
    for group in range(12):
     order=list(heads);order=order[group%4:]+order[:group%4]
     if rep==2:order.reverse()
     for impl in order:
      put(root,prior,residue);start=time.perf_counter_ns()
      p=sp.Popen([heads[impl],root,*args],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,env={'PATH':'','LC_ALL':'C'})
      o=p.stdout.read();e=p.stderr.read();_,s,u=os.wait4(p.pid,0);wall=(time.perf_counter_ns()-start)/1e6;p.returncode=os.waitstatus_to_exitcode(s);p.stdout.close();p.stderr.close()
      success(sp.CompletedProcess([],p.returncode,o,e),want);assert snap(root)==((want,0o600),(b'partial',0o600) if label=='active-status' else None)
      rows.append((rep,label,group,impl,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss))
 with (R/'run/benchmark.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(('repeat','scenario','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for rep in (1,2):
  for label,*_ in cases:
   for impl in heads:
    v=[r for r in rows if r[:2]==(rep,label) and r[3]==impl];print(rep,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 print('timed launches',len(rows))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
