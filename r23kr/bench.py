"""Matched wall timing: fixed inventory, explicit retain, exact restore."""
import statistics
from test import *
def main(base):
 heads={'native':NATIVE,'C-O0':base/'recover-c-O0','C-O3':base/'recover-c-O3'};rows=[]
 with tempfile.TemporaryDirectory() as td:
  p=pathlib.Path(td);p.chmod(0o700)
  for rep in (1,2):
   for cmd in ('inventory','retain','restore'):
    for group in range(20):
     order=list(heads);order=order[group%3:]+order[:group%3]
     if rep==2:order.reverse()
     for impl in order:
      if cmd=='inventory':
       exact(p/STAGE);exact(p/NAMES[2]);exact(p/NAMES[3]);(p/NAMES[4]).mkdir(mode=0o700);data=b'';args=['inventory'];want=report(p,[1,0,1,1,2]);before=snap(p)
      else:
       src=p/(STAGE if cmd=='retain' else NAMES[2]);dst=p/(NAMES[2] if cmd=='retain' else STAGE)
       if cmd=='retain':src.mkdir(mode=0o700);(src/'residue').write_bytes(b'PARTIAL')
       else:exact(src)
       data=token(src);args=[cmd+'-0'];want=ack(cmd,0);before=snap(src)
      start=time.perf_counter_ns();r=invoke(p,heads[impl],args,data);ms=(time.perf_counter_ns()-start)/1e6
      check(r,want)
      if cmd=='inventory':assert snap(p)==before
      else:assert token(dst)==data and snap(dst)==before and not src.exists()
      clear(p);rows.append((rep,cmd,group,impl,ms))
 with (R/'run/benchmark.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(['repeat','workload','group','implementation','wall_ms']);w.writerows(rows)
 for rep in (1,2):
  for cmd in ('inventory','retain','restore'):
   for impl in heads:print(rep,cmd,impl,round(statistics.median(r[4] for r in rows if r[:2]==(rep,cmd) and r[3]==impl),3))
 print('timed launches',len(rows))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
