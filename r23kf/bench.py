"""Fresh process paired wall/CPU and blocked-stdin RSS/PSS measurements."""
import csv,os,pathlib,statistics,subprocess as sp,sys,tempfile,time
from test import RAW,INDEX,MEMBERS,mutate
R=pathlib.Path(__file__).resolve().parent
HEADS={'native':[R/'ustar-native'],'oracle':[sys.executable,R/'strict_oracle.py']}
def measure(head,src,out,want):
 src.seek(0);out.seek(0);out.truncate(0)
 t=time.perf_counter_ns();p=sp.Popen(head,stdin=src,stdout=out,stderr=sp.PIPE)
 _,status,u=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status)
 wall=(time.perf_counter_ns()-t)/1e6
 _,err=p.communicate();out.seek(0)
 assert (p.returncode,out.read(),err)==((0,want,b'') if want is not None else (1,b'',b''))
 return wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss
def memory(pid):
 vals={}
 for line in pathlib.Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
  if line.startswith(('Rss:','Pss:')):k,v,*_=line.split();vals[k.rstrip(':')]=int(v)
 return vals['Rss'],vals['Pss']
def main():
 rows=[];rss=[]
 cases=[('valid',RAW,INDEX),('early-bad-header',mutate(RAW,0,RAW[0]^1),None),('late-bad-payload',mutate(RAW,MEMBERS[-1].offset_data,RAW[MEMBERS[-1].offset_data]^1),None)]
 for repeat in (1,2):
  for label,data,want in cases:
   with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as out:
    src.write(data);src.flush()
    for pair in range(30):
     order=list(HEADS)[::1 if pair%2==0 else -1]
     for impl in order:rows.append((repeat,label,pair,impl,*measure(HEADS[impl],src,out,want)))
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','scenario','pair','impl','wall_ms','cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for i in range(10):
  ps={k:sp.Popen(v,stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=sp.PIPE) for k,v in HEADS.items()}
  try:
   time.sleep(.1)
   for k,p in ps.items():assert p.poll() is None;rss.append((i,k,*memory(p.pid)))
  finally:
   for p in ps.values():p.kill();p.communicate(timeout=5)
 with (R/'run/live-memory.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('group','impl','rss_kib','pss_kib'));w.writerows(rss)
 for repeat in (1,2):
  for label,_,_ in cases:
   for impl in HEADS:
    v=[r for r in rows if r[0]==repeat and r[1]==label and r[3]==impl]
    print(repeat,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 for impl in HEADS:print('blocked input memory',impl,*[statistics.median(r[i] for r in rss if r[1]==impl) for i in (2,3)])
 print('timed launches',len(rows),'live observations',len(rss))
if __name__=='__main__':main()
