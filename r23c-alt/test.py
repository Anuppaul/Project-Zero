"""External fixtures and benchmarks; never generates executable instructions."""
import argparse,csv,errno,fcntl,hashlib,os,pathlib,random,resource,shutil,signal,struct,subprocess as sp,tempfile,time
R=pathlib.Path(__file__).resolve().parent
NAMES={'c':'store-check','s':'store-snapshot'}
SOURCES={'c':R.parent/'r21c2/check','s':R.parent/'r21c2/snapshot'}
PINS={'c':'ba8c08a6c33a4dbcc5d73134afc42dc29b3beb45969c937df01093545aa68e7e','s':'9a9cd168afb6774511a0e8edb8f73c77b6f53cecceb82fcd1e58281aef1bc55a'}
N=0
def ck(cond,msg):
 global N
 assert cond,msg
 N+=1
def setup(base):
 root=base/'profile';root.mkdir();(root/'bin').mkdir();data=base/'data';data.mkdir(mode=0o700)
 for k,v in SOURCES.items():
  ck(hashlib.sha256(v.read_bytes()).hexdigest()==PINS[k],('source pin',k))
  target=root/'bin'/NAMES[k];target.write_bytes(v.read_bytes());target.chmod(0o755)
 return root,data
def crc32c(b):
 c=0xffffffff
 for x in b:
  c^=x
  for _ in range(8): c=(c>>1)^(0x82f63b78 if c&1 else 0)
 return c^0xffffffff
def image(n):
 records=[]
 for i in range(1,n+1):
  v=bytes((i+j)%256 for j in range(64));r=bytearray(4096)
  struct.pack_into('<QI4sQII',r,0,i,1,b'PZT1',i,len(v),0);r[32:32+len(v)]=v
  struct.pack_into('<I',r,4092,crc32c(r[:4092]));records.append(r)
 return b'PZTV1\0\0\0'+struct.pack('<Q',n)+b''.join(records)
def cmd(root,data,k,kind='launch'):
 return [str(R/kind),str(root),k,str(data)] if kind!='direct' else [str(root/'bin'/NAMES[k]),str(data)]
def run(args):
 p=sp.run(args,input=b'',capture_output=True,timeout=5)
 return p.returncode,p.stdout,p.stderr
def expect(root,data,k,status=0,out=b'',kind='launch'):
 got=run(cmd(root,data,k,kind));ck(got==(status,out,b''),(k,kind,got[0],len(got[1]),got[2][:100],status,len(out)))
def stop(p):
 deadline=time.monotonic()+3
 while time.monotonic()<deadline:
  pid,status=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
  if pid:
   if os.WIFSTOPPED(status):return
   p.returncode=os.waitstatus_to_exitcode(status);raise AssertionError(('checkpoint early exit',p.returncode))
  time.sleep(.001)
 raise AssertionError('checkpoint timeout')
def status_kib(pid):
 fields={}
 for line in pathlib.Path(f'/proc/{pid}/status').read_text().splitlines():
  if line.startswith(('VmRSS:','VmHWM:','VmSize:','RssAnon:','RssFile:')):
   k,v=line.split(':');fields[k]=int(v.split()[0])
 return fields
def memory_row(pid,kind,key):
 row={'kind':kind,'selector':key,**status_kib(pid)}
 try:
  for line in pathlib.Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
   if line.startswith(('Pss:','Private_Dirty:')):k,v=line.split(':');row[k]=int(v.split()[0])
 except OSError: pass
 return row
def suite():
 global N
 mem=[]
 with tempfile.TemporaryDirectory(prefix='pz23c-') as td:
  base=pathlib.Path(td);root,data=setup(base);journal=data/'versions.pzt'
  # Correctness independent of direct executable; direct run serves exact parity reference.
  good=[image(n) for n in (1,3,32)]
  bad=[b'',good[0][:-1],good[0]+b'x',b'X'+good[0][1:],good[0][:100]+bytes([good[0][100]^1])+good[0][101:]]
  for case,expected in [(None,4)]+[(x,0) for x in good]+[(x,1) for x in bad]:
   if case is None:journal.unlink(missing_ok=True)
   else:journal.write_bytes(case)
   for k in NAMES:
    out=case if expected==0 and k=='s' else b''
    for kind in ('direct','launch'):expect(root,data,k,expected,out,kind)
    ck(not journal.exists() if case is None else journal.read_bytes()==case,('store unchanged',k))
  journal.write_bytes(good[0])
  for fd in (0,1,2):
   p=sp.run(cmd(root,data,'c'),stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,preexec_fn=lambda:os.close(fd),timeout=5)
   ck(p.returncode==125,('closed standard FD',fd,p.returncode))
  for tail in ([],[str(root)],[str(root),'c'],[str(root),'c',str(data),'extra'],*[ [str(root),s,str(data)] for s in ('','a','cc','ss','C','/','../c') ]):
   ck(run([str(R/'launch'),*tail])==(64,b'',b''),('invalid CLI',tail))
  for p in (base/'absent',journal):
   for k in NAMES:expect(p,data,k,125)
  alias=base/'alias';alias.symlink_to(root,target_is_directory=True)
  for k in NAMES:expect(alias,data,k,125)
  alias.unlink()
  # Source attacks. Restore exact frozen bytes on every case.
  for k,name in NAMES.items():
   p=root/'bin'/name;original=p.read_bytes();other=SOURCES['s' if k=='c' else 'c'].read_bytes()
   def restore():
    if p.is_symlink() or p.is_file() or (p.exists() and not p.is_dir()):p.unlink()
    elif p.is_dir():p.rmdir()
    p.write_bytes(original);p.chmod(0o755)
   for mutant in (other,original[:-1],original+b'\0',b''):
    p.write_bytes(mutant);expect(root,data,k,125);restore()
   for mode in (0o644,0o700,0o777,0o4755):
    p.chmod(mode);expect(root,data,k,125);restore()
   p.unlink();expect(root,data,k,125);restore()
   p.unlink();p.symlink_to(SOURCES[k]);expect(root,data,k,125);restore()
   p.unlink();os.mkfifo(p,0o755);expect(root,data,k,125);restore()
   p.unlink();p.mkdir(mode=0o755);expect(root,data,k,125);restore()
   hard=base/'hard';os.link(p,hard);expect(root,data,k,125);hard.unlink();restore()
   for i in range(len(original)):
    b=bytearray(original);b[i]^=1;p.write_bytes(b);expect(root,data,k,125)
   restore();expect(root,data,k,0,good[0] if k=='s' else b'')
  saved=root/'bin-old';(root/'bin').rename(saved);(root/'bin').symlink_to(saved,target_is_directory=True)
  for k in NAMES:expect(root,data,k,125)
  (root/'bin').unlink();saved.rename(root/'bin')
  # Checkpoint post-seal/post-hash, mutate original inode and replace pathname before exec.
  for i in range(12):
   k='c' if i%2==0 else 's';path=root/'bin'/NAMES[k];orig=path.read_bytes()
   p=sp.Popen(cmd(root,data,k,'launch-diag'),stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
   try:
    stop(p);ck(True,'native checkpoint stopped');mem.append(memory_row(p.pid,'diagnostic-stopped',k))
    fds=pathlib.Path(f'/proc/{p.pid}/fd');matches=[f for f in fds.iterdir() if 'memfd:pz-verified-component' in os.readlink(f)]
    ck(len(matches)==1,'one sealed snapshot')
    with open(matches[0],'rb',buffering=0) as f:
     ck(f.read()==orig,'exact sealed bytes');ck(fcntl.fcntl(f,1034)&15==15,'four kernel seals')
    fd=os.open(matches[0],os.O_RDWR)
    try:
     for action in (lambda:os.pwrite(fd,b'X',0),lambda:os.ftruncate(fd,0),lambda:os.ftruncate(fd,len(orig)+1)):
      try:action()
      except OSError as e:ck(e.errno==errno.EPERM,('sealed mutation errno',e.errno))
      else:raise AssertionError('sealed mutation allowed')
    finally:os.close(fd)
    if i%3==0:path.write_bytes(b'X'*len(orig))
    elif i%3==1:
     path.rename(base/'old');path.write_bytes(SOURCES['s' if k=='c' else 'c'].read_bytes());path.chmod(0o755)
    else:
     path.unlink();path.symlink_to(SOURCES['s' if k=='c' else 'c'])
    p.send_signal(signal.SIGCONT);out,err=p.communicate(timeout=5)
    ck((p.returncode,out,err)==(0,good[0] if k=='s' else b'',b''),'exact post-substitution behavior')
   finally:
    if p.poll() is None:p.kill();p.wait()
    path.unlink(missing_ok=True);path.write_bytes(orig);path.chmod(0o755);(base/'old').unlink(missing_ok=True)
  # Production snapshot blocks on full pipe; inspect actual exec image and memory before drain.
  journal.write_bytes(good[-1])
  for kind in ('direct','launch'):
   for i in range(10):
    p=sp.Popen(cmd(root,data,'s',kind),stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
    try:
     deadline=time.monotonic()+3
     while time.monotonic()<deadline:
      exe=os.readlink(f'/proc/{p.pid}/exe')
      if ('memfd:pz-verified-component' in exe if kind=='launch' else exe.endswith('store-snapshot')):break
      time.sleep(.001)
     else:raise AssertionError(('production executable image not observed',kind,exe))
     ck(True,('actual exec identity',kind))
     time.sleep(.008)
     if kind=='launch':
      links=[os.readlink(f) for f in pathlib.Path(f'/proc/{p.pid}/fd').iterdir()]
      ck(not any('memfd:pz-verified-component' in f for f in links),'memfd CLOEXEC')
      ck(pathlib.Path(f'/proc/{p.pid}/environ').read_bytes()==b'','empty child environment')
     mem.append(memory_row(p.pid,'production-'+kind,'s'))
     out,err=p.communicate(timeout=5);ck((p.returncode,out,err)==(0,good[-1],b''),'large snapshot')
    finally:
     if p.poll() is None:p.kill();p.wait()
 print('Final assertions:',N,'(including 3668 single-byte executable mutations, 12 checkpoint substitutions, 20 production memory launches)')
 return mem
def write_csv(path,rows):
 fields=list(dict.fromkeys(k for row in rows for k in row))
 with path.open('w',newline='') as f:w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
def bench():
 rows=[]
 with tempfile.TemporaryDirectory(prefix='pz23c-bench-') as td:
  root,data=setup(pathlib.Path(td));journal=data/'versions.pzt'
  rng=random.Random(2303)
  for repeat in (1,2):
   for count in (1,32):
    expected=image(count);journal.write_bytes(expected)
    for k in ('c','s'):
     for pair in range(40):
      order=['direct','launch'];rng.shuffle(order)
      for kind in order:
       before=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.perf_counter_ns()
       p=sp.Popen(cmd(root,data,k,kind),stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
       first=os.read(p.stdout.fileno(),1);first_ns=time.perf_counter_ns()
       rest,err=p.communicate(timeout=5);end=time.perf_counter_ns()
       after=resource.getrusage(resource.RUSAGE_CHILDREN)
       ck((p.returncode,first+rest,err)==(0,expected if k=='s' else b'',b''),'bench correctness')
       rows.append(dict(repeat=repeat,records=count,selector=k,pair=pair,kind=kind,order=order.index(kind),wall_ms=(end-start)/1e6,first_output_ms=(first_ns-start)/1e6 if first else '',cpu_ms=(after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)*1000))
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=pathlib.Path,default=R/'run');p.add_argument('--bench',action='store_true');args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
 write_csv(args.output/'memory.csv',suite())
 if args.bench:
  rows=bench();write_csv(args.output/'benchmark.csv',rows);print('Timed launches:',len(rows))
