"""Fresh matched decoder and maintained app timing, external setup/validation excluded."""
from test import *
import statistics,time
def main(base):
 rows=[]
 v2=(R/'app/logcount-v2').read_bytes()
 def measure(argv,source):
  source.seek(0);start=time.perf_counter_ns();p=sp.Popen(argv,stdin=source,stdout=sp.PIPE,stderr=sp.PIPE,env={'PATH':'','LC_ALL':'C'})
  o=p.stdout.read();e=p.stderr.read();_,st,u=os.wait4(p.pid,0);wall=(time.perf_counter_ns()-start)/1e6;p.returncode=os.waitstatus_to_exitcode(st);p.stdout.close();p.stderr.close();assert (p.returncode,e)==(0,b'')
  return o,wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td);dest=t/'decoded'
  small=(R/'app/logcount-v2.pzb').read_bytes();big=wire(m(LIMIT,['h'+v2.hex(),'h61','c1,'+str(LIMIT-len(v2)-1)]))
  logs=b'INFO boot\nWARN queue\nERROR stop\nDEBUG trace\nother\n'
  for rep in (1,2):
   for label,data,want in [('decode-app',small,v2),('decode-1MiB-copy',big,v2+b'a'*(LIMIT-len(v2))),('app-small',logs,oracle(logs,2)),('app-large',logs*20000,oracle(logs*20000,2))]:
    if label.startswith('decode'):heads={'native':N,'C-O0':base/'decode-c-O0','C-O3':base/'decode-c-O3'}
    else:heads={'native':R/'app/logcount-v2','C-O0':base/'logcount-v2-c-O0','C-O3':base/'logcount-v2-c-O3'}
    with tempfile.TemporaryFile() as f:
     f.write(data);f.flush()
     for group in range(15):
      order=list(heads);order=order[group%3:]+order[:group%3]
      if rep==2:order.reverse()
      for impl in order:
       o,w,c,r=measure([heads[impl],dest] if label.startswith('decode') else [heads[impl]],f)
       if label.startswith('decode'):assert not o and dest.read_bytes()==want;dest.unlink()
       else:assert o==want
       rows.append((rep,label,group,impl,w,c,r))
 with (R/'run/benchmark.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(('repeat','workload','group','implementation','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for rep in (1,2):
  for label in ('decode-app','decode-1MiB-copy','app-small','app-large'):
   for impl in ('native','C-O0','C-O3'):
    v=[r for r in rows if r[:2]==(rep,label) and r[3]==impl];print(rep,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 print('timed launches',len(rows))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
