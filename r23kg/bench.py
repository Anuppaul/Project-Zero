"""Matched fresh-process measurements for native vs external same-components chain."""
import csv,os,pathlib,socket,statistics,subprocess as sp,sys,tempfile,time
from test import NATIVE,BASE,PACK,INDEX,receive,authority,flip
from fault import children
R=pathlib.Path(__file__).resolve().parent
HEADS={'native':NATIVE,'external':BASE}
def measure(head,src,valid):
 src.seek(0);a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
 with a,b:
  start=time.perf_counter_ns();p=sp.Popen(head,stdin=src,stdout=b,stderr=sp.PIPE);b.close()
  _,status,u=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status)
  index,fd=receive(a);wall=(time.perf_counter_ns()-start)/1e6
  _,err=p.communicate()
  if valid:
   assert (p.returncode,err,index)==(0,b'',INDEX) and fd is not None
   try:authority(fd)
   finally:os.close(fd)
  else:assert (p.returncode,err,index,fd)==(1,b'',b'',None)
  return wall,1000*(u.ru_utime+u.ru_stime),u.ru_maxrss
def memory(pid):
 vals={}
 for line in pathlib.Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
  if line.startswith(('Rss:','Pss:')):k,v,*_=line.split();vals[k.rstrip(':')]=int(v)
 return vals['Rss'],vals['Pss']
def main():
 rows=[];rss=[]
 for repeat in (1,2):
  for label,data,valid in [('healthy',PACK,True),('bad-signature',flip(PACK,192,0),False)]:
   with tempfile.TemporaryFile() as f:
    f.write(data);f.flush()
    for pair in range(25):
     for impl in list(HEADS)[::1 if pair%2==0 else -1]:rows.append((repeat,label,pair,impl,*measure(HEADS[impl],f,valid)))
 with (R/'run/benchmark.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('repeat','scenario','pair','impl','wall_ms','wait4_cpu_ms','wait4_maxrss_kib'));w.writerows(rows)
 for i in range(10):
  for impl,head in HEADS.items():
   a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
   with a,b:
    p=sp.Popen(head,stdin=sp.PIPE,stdout=b,stderr=sp.PIPE);b.close()
    try:
     deadline=time.monotonic()+2
     while time.monotonic()<deadline:
      cc=children(p.pid)
      if len(cc)==1:
       try:
        if 'memfd:' in os.readlink(f'/proc/{cc[0]}/exe'):break
       except FileNotFoundError:pass
      time.sleep(.002)
     else:raise AssertionError('blocked admission not observed')
     time.sleep(.1) # allow the dynamic child to settle on open stdin
     assert p.poll() is None
     rss.append((i,impl,*memory(p.pid),*memory(cc[0])))
    finally:
     p.stdin.close();p.stdin=None;p.communicate(timeout=15)
 with (R/'run/live-memory.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('group','impl','parent_rss_kib','parent_pss_kib','child_rss_kib','child_pss_kib'));w.writerows(rss)
 for repeat in (1,2):
  for label in ('healthy','bad-signature'):
   for impl in HEADS:
    v=[r for r in rows if r[0]==repeat and r[1]==label and r[3]==impl]
    print(repeat,label,impl,*[round(statistics.median(r[i] for r in v),3) for i in (4,5,6)])
 for impl in HEADS:print('blocked parent/child memory',impl,*[statistics.median(r[i] for r in rss if r[1]==impl) for i in (2,3,4,5)])
 print('timed launches',len(rows),'live observations',len(rss))
if __name__=='__main__':main()
