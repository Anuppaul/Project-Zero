"""Matched transaction, first-header startup and separate live memory observation."""
import csv,sys,os,time,socket,subprocess as sp,tempfile,statistics,pathlib,random
from test import R,MAX,BUILDS,exe,header,receipt,readall,stop
SIZES=(0,4096,65536,MAX);GROUPS=30;START_GROUPS=30
def args(build,role,fd,cd):
 return [exe(build,role,cd),str(fd)]+(['b'] if build=='native' else [])
def wait4(p):
 pid,st,ru=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(st);assert pid==p.pid and p.returncode==0
 return round((ru.ru_utime+ru.ru_stime)*1e9)
def timed(build,d,expected,cd):
 with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as sink,tempfile.TemporaryFile() as ack:
  src.write(d);src.seek(0);a,b=socket.socketpair();x=y=None
  try:
   with a,b:
    t=time.perf_counter_ns()
    x=sp.Popen(args(build,'server',a.fileno(),cd),pass_fds=[a.fileno()],stdout=sink)
    y=sp.Popen(args(build,'client',b.fileno(),cd),pass_fds=[b.fileno()],stdin=src,stdout=ack)
    a.close();b.close();cpu=wait4(y)+wait4(x);elapsed=time.perf_counter_ns()-t
   sink.seek(0);ack.seek(0);assert sink.read()==d and ack.read()==expected
   return elapsed,cpu
  finally:stop(x,y)
def startup(build,cd):
 a,b=socket.socketpair();p=None
 try:
  with a,b,tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as ack:
   b.settimeout(3);t=time.perf_counter_ns();p=sp.Popen(args(build,'client',a.fileno(),cd),pass_fds=[a.fileno()],stdin=src,stdout=ack);a.close()
   got=bytearray()
   while len(got)<16:
    v=b.recv(16-len(got));assert v;got.extend(v)
   elapsed=time.perf_counter_ns()-t
   assert got==header(0) and readall(b)==b''
   expected=receipt(b'');b.sendall(expected);b.shutdown(socket.SHUT_WR)
   assert p.wait(timeout=3)==0;ack.seek(0);assert ack.read()==expected
   return elapsed
 finally:stop(p)
def mem_snapshot(p):
 maps=pathlib.Path(f'/proc/{p.pid}/maps').read_text()
 libs=set()
 for l in maps.splitlines():
  cols=l.split(maxsplit=5)
  if len(cols)==6 and cols[5].startswith('/') and ('.so' in pathlib.Path(cols[5]).name or 'ld-linux' in cols[5]):libs.add(cols[5])
 roll=pathlib.Path(f'/proc/{p.pid}/smaps_rollup').read_text()
 values={line.split(':',1)[0]:int(line.split()[1]) for line in roll.splitlines() if line.startswith(('Rss:','Pss:'))}
 return values['Rss'],values['Pss'],len(libs),sum(os.stat(x).st_size for x in libs)
def memory(build,role,d,expected,cd):
 a,b=socket.socketpair();p=None
 try:
  with a,b,tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as sink:
   src.write(d);src.seek(0)
   p=sp.Popen(args(build,role,a.fileno(),cd),pass_fds=[a.fileno()],stdin=src,stdout=sink);a.close()
   if role=='server':
    # Full request delivered; withhold EOF so receiver waits after touching payload pages.
    b.sendall(header(len(d))+d)
   else:assert readall(b)==header(len(d))+d
   time.sleep(.02);assert p.poll() is None
   values=mem_snapshot(p)
   if role=='server':b.shutdown(socket.SHUT_WR);assert readall(b)==expected
   else:b.sendall(expected);b.shutdown(socket.SHUT_WR)
   assert p.wait(timeout=3)==0;sink.seek(0);assert sink.read()==(d if role=='server' else expected)
   return values
 finally:stop(p)
def order(group):
 a=[(group+i)%3 for i in range(3)]
 if group//3%2:a.reverse()
 return a
def write(path,columns,rows):
 with open(path,'w') as f:w=csv.writer(f);w.writerow(columns);w.writerows(rows)
def run(out,cd):
 out.mkdir(exist_ok=True,parents=True)
 if hasattr(os,'sched_setaffinity'):os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 rng=random.Random(2206);fixtures={n:rng.randbytes(n) for n in SIZES};receipts={n:receipt(d) for n,d in fixtures.items()}
 rows=[];starts=[];mem=[]
 for repeat in (1,2):
  for n in SIZES:
   for g in range(GROUPS):
    for i in order(g):
     b=BUILDS[i];wall,cpu=timed(b,fixtures[n],receipts[n],cd);rows.append((repeat,n,g,b,wall,cpu))
  for g in range(START_GROUPS):
   for i in order(g):
    b=BUILDS[i];starts.append((repeat,g,b,startup(b,cd)))
 for role in ('client','server'):
  for n in (0,MAX):
   for i in range(5):
    for b in BUILDS:mem.append((role,n,i,b,*memory(b,role,fixtures[n],receipts[n],cd)))
 write(out/'transactions.csv',('repeat','bytes','group','build','wall_ns','child_cpu_ns'),rows)
 write(out/'startup.csv',('repeat','group','build','first_header_ns'),starts)
 write(out/'memory.csv',('role','bytes','observation','build','rss_kib','pss_kib','mapped_shared_files','mapped_shared_bytes'),mem)
def read(p):return list(csv.DictReader(open(p)))
def summary(out):
 rows=read(out/'transactions.csv');groups={}
 for row in rows:
  k=tuple(int(row[x]) for x in ('repeat','bytes','group'));b=row['build'];v=(int(row['wall_ns']),int(row['child_cpu_ns']))
  assert b in BUILDS and v[0]>0 and v[1]>=0 and b not in groups.setdefault(k,{})
  groups[k][b]=v
 assert set(groups)=={(r,n,g) for r in (1,2) for n in SIZES for g in range(GROUPS)} and all(set(x)==set(BUILDS) for x in groups.values())
 print('repeat,bytes,build,median_wall_ns,median_child_cpu_ns,median_goodput_MiB_s,groups')
 for r in (1,2):
  for n in SIZES:
   for b in BUILDS:
    vals=[groups[r,n,g][b] for g in range(GROUPS)];w=statistics.median(x[0] for x in vals);c=statistics.median(x[1] for x in vals);rate=n*1e9/(1048576*w)
    print(r,n,b,w,c,f'{rate:.3f}',GROUPS,sep=',')
def extra_summary(out):
 rows=read(out/'startup.csv');seen={(int(x['repeat']),int(x['group']),x['build']) for x in rows}
 assert len(seen)==len(rows)==2*START_GROUPS*3 and seen=={(r,g,b) for r in (1,2) for g in range(START_GROUPS) for b in BUILDS}
 print('repeat,build,first_header_median_ns,groups')
 for r in (1,2):
  for b in BUILDS:print(r,b,statistics.median(int(x['first_header_ns']) for x in rows if int(x['repeat'])==r and x['build']==b),START_GROUPS,sep=',')
 mem=read(out/'memory.csv');seen={(x['role'],int(x['bytes']),int(x['observation']),x['build']) for x in mem}
 assert len(seen)==len(mem)==60 and seen=={(role,n,i,b) for role in ('client','server') for n in (0,MAX) for i in range(5) for b in BUILDS}
 print('role,bytes,build,rss_median_kib,pss_median_kib,mapped_shared_files,mapped_shared_bytes,observations')
 for role in ('client','server'):
  for n in (0,MAX):
   for b in BUILDS:
    vals=[x for x in mem if x['role']==role and int(x['bytes'])==n and x['build']==b]
    print(role,n,b,*[statistics.median(int(x[k]) for x in vals) for k in ('rss_kib','pss_kib','mapped_shared_files','mapped_shared_bytes')],5,sep=',')
if __name__=='__main__':
 if sys.argv[1]=='summary':summary(pathlib.Path(sys.argv[2]));extra_summary(pathlib.Path(sys.argv[2]))
 else:out=pathlib.Path(sys.argv[1]);run(out,pathlib.Path(sys.argv[2]));summary(out);extra_summary(out)
