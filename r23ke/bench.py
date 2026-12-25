"""Matched external fresh-process benchmark on valid inputs, no setup in timer."""
import csv,gzip,os,pathlib,random,statistics,subprocess as sp,sys,tempfile,time
R=pathlib.Path(__file__).resolve().parent
F=R.parent/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
HEADS={'native':[R/'gunzip-native'],'oracle':[sys.executable,R/'oracle-cli.py'],'gzip':['gzip','-dc']}
def measure(head,src,output,want):
 src.seek(0);output.seek(0);output.truncate(0)
 t=time.perf_counter_ns();p=sp.Popen(head,stdin=src,stdout=output,stderr=sp.PIPE)
 _,s,u=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(s)
 wall=(time.perf_counter_ns()-t)/1e6
 _,e=p.communicate();output.seek(0);assert p.returncode==0 and not e and output.read()==want
 return wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss
def memory(pid):
 vals={}
 for line in pathlib.Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
  if line.startswith(('Rss:','Pss:')):k,v,*_=line.split();vals[k.rstrip(':')]=int(v)
 return vals['Rss'],vals['Pss']
def main():
 rows=[];rss=[]
 raw=random.Random(2306).randbytes(3*1024*1024)
 cases=[('frozen',F.read_bytes()),('four-mib-repeat',gzip.compress(b'A'*(4*1024*1024),mtime=0)),('three-mib-stored',gzip.compress(raw,compresslevel=0,mtime=0))]
 for repeat in (1,2):
  for label,compressed in cases:
   want=gzip.decompress(compressed)
   with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as output:
    src.write(compressed);src.flush()
    for pair in range(20):
     order=list(HEADS);order=order[pair%3:]+order[:pair%3]
     for impl in order:
      wall,cpu,peak=measure(HEADS[impl],src,output,want)
      rows.append((repeat,label,pair,impl,wall,cpu,peak))
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','scenario','pair','impl','wall_ms','cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for i in range(10):
  ps={k:sp.Popen(v,stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=sp.PIPE) for k,v in HEADS.items()}
  try:
   time.sleep(.10)
   for k,p in ps.items():assert p.poll() is None;rss.append((i,k,*memory(p.pid)))
  finally:
   for p in ps.values():p.kill();p.communicate(timeout=5)
 with (R/'run/live-memory.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('group','impl','rss_kib','pss_kib'));w.writerows(rss)
 for repeat in (1,2):
  for label,_ in cases:
   for impl in HEADS:
    v=[r for r in rows if r[0]==repeat and r[1]==label and r[3]==impl]
    print(repeat,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 for impl in HEADS:print('blocked input memory',impl,*[statistics.median(r[i] for r in rss if r[1]==impl) for i in (2,3)])
 print('timed launches',len(rows),'live observations',len(rss))
if __name__=='__main__':main()
