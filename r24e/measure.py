"""External native-only resource measurements; no C baseline, no code generation."""
import argparse,csv,json,os,random,statistics,subprocess,tempfile,time
from pathlib import Path
from test import oracle
def main(exe,output):
 exe=exe.resolve();output.mkdir(parents=True,exist_ok=True)
 data={'empty':b'','typical':('name,value,notes\r\n'+'বাংলা,42,"a,b"\r\n'*200).encode(),'max':b'a,'*32768}
 plan=[(k,i) for k in data for i in range(30)];random.Random(2405).shuffle(plan);rows=[]
 for k,i in plan:
  b=data[k]
  with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
   inp.write(b);inp.seek(0)
   start=time.perf_counter_ns();pid=os.posix_spawn(str(exe),[str(exe)],{},file_actions=[(os.POSIX_SPAWN_DUP2,inp.fileno(),0),(os.POSIX_SPAWN_DUP2,out.fileno(),1),(os.POSIX_SPAWN_DUP2,err.fileno(),2)])
   _,status,ru=os.wait4(pid,0);elapsed=time.perf_counter_ns()-start
   out.seek(0);err.seek(0)
   assert os.waitstatus_to_exitcode(status)==0 and out.read()==oracle(b)[1] and err.read()==b''
   rows.append((k,i,len(b),elapsed,int(ru.ru_utime*1e6),int(ru.ru_stime*1e6),ru.ru_maxrss))
 with (output/'measurements.csv').open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['workload','trial','input_bytes','spawn_to_exit_ns','user_us','system_us','wait4_maxrss_kib']);w.writerows(rows)
 s={}
 for k,b in data.items():
  rs=[x for x in rows if x[0]==k];s[k]={'trials':len(rs),'input_bytes':len(b),'wall_median_us':round(statistics.median(x[3] for x in rs)/1000,1),'wall_p95_us':round(sorted(x[3] for x in rs)[28]/1000,1),'cpu_median_us':statistics.median(x[4]+x[5] for x in rs),'wait4_maxrss_median_kib':statistics.median(x[6] for x in rs)}
 # Sample actual running native process while waiting on stdin, not inherited launcher RSS.
 p=subprocess.Popen([exe],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={})
 try:
  time.sleep(.05);assert p.poll() is None
  maps=Path(f'/proc/{p.pid}/maps').read_text().splitlines()
  summarized=[]
  for line in maps:
   parts=line.split(maxsplit=5);lo,hi=(int(x,16) for x in parts[0].split('-'))
   name=parts[5] if len(parts)==6 else '[anonymous]'
   if name==str(exe):name='csv-profile-v2'
   elif not name.startswith('['):name='[other-file]'
   summarized.append({'name':name,'perms':parts[1],'mapped_kib':(hi-lo)//1024})
  roll={}
  for line in Path(f'/proc/{p.pid}/smaps_rollup').read_text().splitlines():
   if line.startswith(('Rss:','Pss:','Private_Clean:','Private_Dirty:')):k,v=line.split(':',1);roll[k+'_kib']=int(v.strip().split()[0])
  p.stdin.close();out=p.stdout.read();err=p.stderr.read();assert p.wait(timeout=5)==0 and out==oracle(b'')[1] and not err
 finally:
  if p.poll() is None:p.kill();p.wait()
 result={'method':'90 native-only posix_spawn to wait4 trials, shuffled; wall includes spawn and I/O; wait4 maxrss may include pre-exec accounting; separate blocked stdin procfs snapshot','elf_bytes':exe.stat().st_size,'workloads':s,'blocked_stdin_maps':summarized,'blocked_stdin_smaps_rollup':roll}
 (output/'measurements.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();main(a.exe,a.out)
