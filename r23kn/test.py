"""Independent filesystem cases and byte-for-byte native/C inventory parity."""
import csv,fcntl,importlib.util,json,os,pathlib,shutil,signal,stat,struct,subprocess as sp,sys,tempfile
from layout import R,ROOT,fixture,layout
spec_d=importlib.util.spec_from_file_location("km_decode",ROOT/"r23km/decode.py");DM=importlib.util.module_from_spec(spec_d);spec_d.loader.exec_module(DM)
import time
spec=importlib.util.spec_from_file_location('kjtest',ROOT/'r23kj/test.py')
# KJ test imports layout by name, so use its helpers via path-isolated module loading.
sys.path.insert(0,str(ROOT/'r23kj'));old=sys.modules.pop('layout');spec2=importlib.util.spec_from_file_location('layout',ROOT/'r23kj/layout.py');kjl=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(kjl);sys.modules['layout']=kjl
KJ=importlib.util.module_from_spec(spec);spec.loader.exec_module(KJ);sys.modules['layout']=old;sys.path.pop(0)
K=KJ.K.K;N=R/'restore-native';DIRS,FILES=fixture()
def invoke(p,args,exe=N,fd=None,stdout=sp.PIPE):
 return KJ.K.invoke(p,args=list(map(str,args)),data=b'',exe=exe,fd=fd,stdout=stdout)
def snap(p):
 ans={}
 for x in p.rglob('*'):
  s=x.lstat();typ=stat.S_IFMT(s.st_mode)
  # Read may update atime; never compare atime.
  ans[str(x.relative_to(p))]=(s.st_mode,s.st_uid,s.st_ino,s.st_nlink,s.st_mtime_ns,x.read_bytes() if typ==stat.S_IFREG else os.readlink(x) if typ==stat.S_IFLNK else None)
 return ans
def make_stage(p,n):
 d=p/('.pz-stage-'+f'{n:032x}');d.mkdir(mode=0o700)
 for name in DIRS[1:]:(d/name).mkdir(mode=0o700)
 for name,(b,m) in FILES.items():f=d/name;f.write_bytes(b);f.chmod(m)
 return d
def make_journal(p,kind,nonce,expected,receipt=None):
 n=nonce.to_bytes(16,'little');name='.pz-kj-install' if kind==2 else ('.pz-kj-done-' if kind==3 else '.pz-kj-recovered-')+n.hex()
 j=p/name;j.mkdir(mode=0o700);ps=p.stat();js=j.stat()
 (j/'.pz-kj-intent').write_bytes(struct.pack('<8sQQQQ16sQ',b'PZKJ001\0',ps.st_dev,ps.st_ino,js.st_dev,js.st_ino,n,expected));(j/'.pz-kj-intent').chmod(0o600)
 if receipt is not None:(j/'.pz-kj-staged').write_bytes(receipt.encode()+b'\n');(j/'.pz-kj-staged').chmod(0o600)
 return j
def write_state(p,g,c,previous=None):
 f=p/'.pz-active';f.write_text(json.dumps(dict(current=c,generation=g,previous=previous),separators=(',',':'))+'\n');f.chmod(0o600)
def target(n,g):return '.pz-kl-q-'+n[10:]+'-'+str(g)
def retain(p,n,g):
 s=make_stage(p,n);q=p/target(s.name,g);s.rename(q);return q
def stopped(p,exe,args):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);dummy=None
 try:
  try:os.fstat(3)
  except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  c=sp.Popen([exe,*map(str,args)],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True))
  end=time.monotonic()+10
  while time.monotonic()<end:
   pid,st=os.waitpid(c.pid,os.WUNTRACED|os.WNOHANG)
   if pid:
    assert os.WIFSTOPPED(st),(exe,st);return c
   time.sleep(.002)
  c.kill();c.wait();raise AssertionError('probe timeout')
 finally:
  os.close(fd)
  if dummy is not None:os.close(dummy)
def finish(c,kill=True):
 c.send_signal(signal.SIGKILL if kill else signal.SIGCONT);out,err=c.communicate(timeout=15);assert not err;return c.returncode,out
def original(q):return '.pz-stage-'+q[9:41]
def ack(q):return ('RESTORED '+original(q)+'\n').encode()
def moved(p,before,q):
 n=original(q);after=snap(p);expected={(n+k[len(q):] if k==q or k.startswith(q+'/') else k):v for k,v in before.items()}
 assert after==expected,(set(after)^set(expected),[(k,after[k],v) for k,v in expected.items() if k in after and after[k]!=v][:1])
 KJ.K.inspect(p/n)
def main(out,baseline):
 rows=[];exes=[N,baseline/'restore-c-O0',baseline/'restore-c-O3']
 def ok(label,impl='native + C O0 + C O3'):rows.append((label,'pass',impl))
 def reject(p,label,args,fd=None):
  before=snap(p)
  for e in exes:
   r=invoke(p,args,e,fd);assert (r.returncode,r.stdout,r.stderr)==(1,b'',b''),(label,e,r)
   assert snap(p)==before,label
  ok(label)
 def observe(p,label,args,want):
  before=snap(p)
  for e in exes:
   r=invoke(p,args,e);assert (r.returncode,r.stdout,r.stderr)==(0,want,b''),(label,e,r);assert snap(p)==before
  ok(label)
 def restore(p,q,g,e,fd=None):
  before=snap(p);r=invoke(p,(g,q.name),e,fd);assert (r.returncode,r.stdout,r.stderr)==(0,ack(q.name),b''),(q,g,e,r);moved(p,before,q.name)
 with tempfile.TemporaryDirectory() as td:
  base=pathlib.Path(td);seq=0
  def parent():
   nonlocal seq;seq+=1;p=base/str(seq);p.mkdir(mode=0o700);return p
  # Actual KL followed by independent KM inventory and actual KN restoration; preserve exact inode/tree.
  for encoded,g in ((0,0),(0,2),(1,1),(2,5),(9223372036854775807,9223372036854775807)):
   for e in exes:
    p=parent();s=make_stage(p,1);name=s.name
    if encoded:
     a=make_stage(p,2);b=make_stage(p,3);write_state(p,encoded,a.name,b.name if encoded>=2 else None)
    r=KJ.K.invoke(p,args=[str(encoded),name],data=b'',exe=ROOT/'r23kl/quarantine-native');assert r.returncode==0
    q=p/target(name,encoded)
    if g!=encoded:
     if not encoded:a=make_stage(p,2);b=make_stage(p,3)
     write_state(p,g,a.name,b.name)
    (p/'foreign').write_bytes(b'unchanged')
    inv=KJ.K.invoke(p,args=[],data=b'',exe=ROOT/'r23km/inventory-native');assert inv.returncode==0;d=DM.decode(inv.stdout);assert not d['flags']&4 and d['generation']==g and any(x['kind']==10 and x['name']==q.name and x['role']==6 for x in d['records'])
    restore(p,q,g,e)
    inv=KJ.K.invoke(p,args=[],data=b'',exe=ROOT/'r23km/inventory-native');assert inv.returncode==0;d=DM.decode(inv.stdout);assert not d['flags']&4 and d['generation']==g and all(x['name']!=q.name for x in d['records']) and any(x['name']==name and x['role']==4 for x in d['records'])
    r=invoke(p,(g,q.name),e);assert (r.returncode,r.stdout,r.stderr)==(1,b'',b'')
    r=invoke(p,('inspect',q.name),e);assert r.stdout==('OBSERVED_STAGE '+name+'\n').encode()
   ok(f'actual KL/KM/KN round trip retained {encoded} current {g}')
  p=parent();q=retain(p,1,0);name=original(q.name)
  observe(p,'inspect exact retained',('inspect',q.name),('RETAINED '+q.name+'\n').encode())
  for g in ('1','00','01','-1','+0','','0x','9223372036854775808','9'*20):reject(p,'stale or invalid expected '+repr(g),(g,q.name))
  for n in ('','.','..','../'+q.name,q.name+'/',q.name.upper(),q.name[:-1],q.name+'0',q.name[:-1]+'-1',name,'.pz-kl-q-'+'g'*32+'-0','.pz-kl-q-'+'a'*32+'-9223372036854775808'):
   reject(p,'invalid or absent retained name '+repr(n),(0,n))
  for args in ((),(0,),('inspect',),(0,q.name,'extra'),('restore',q.name)):reject(p,'wrong arguments '+repr(args),args)
  # Current and previous references, valid and invalid receipts, duplicate nonce, future and unknown.
  a=make_stage(p,2);b=make_stage(p,3);write_state(p,2,a.name,b.name)
  reject(p,'stale current generation',(0,q.name))
  write_state(p,2,name,b.name);reject(p,'current references retained original',(2,q.name))
  write_state(p,2,a.name,name);reject(p,'previous references retained original',(2,q.name))
  write_state(p,2,a.name,b.name)
  for k in (2,3,4):
   j=make_journal(p,k,k,0,name);reject(p,'receipt references retained '+str(k),(2,q.name));shutil.rmtree(j)
  j=make_journal(p,3,4,0,'.pz-stage-'+'f'*32);reject(p,'missing unrelated receipt stage',(2,q.name));shutil.rmtree(j)
  j=make_journal(p,4,5,0,None);reject(p,'unidentified recovered journal',(2,q.name));shutil.rmtree(j)
  j=make_journal(p,2,6,0,a.name);reject(p,'live journal valid receipt',(2,q.name));shutil.rmtree(j)
  j=make_journal(p,3,7,0,a.name);f=j/'.pz-kj-intent';v=f.read_bytes()
  for pos in (0,8,16,24,32,63):
   w=bytearray(v);w[pos]^=255;f.write_bytes(w);reject(p,'intent corruption '+str(pos),(2,q.name));f.write_bytes(v)
  fd=os.open(j,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX);reject(p,'busy retired journal',(2,q.name));os.close(fd)
  shutil.rmtree(j)
  s=make_stage(p,1);reject(p,'original stage collision',(2,q.name));reject(p,'inspect both names',('inspect',q.name));shutil.rmtree(s)
  for kind in ('regular','symlink','fifo'):
   x=p/name
   if kind=='regular':x.write_bytes(b'keep')
   elif kind=='symlink':x.symlink_to(q)
   else:os.mkfifo(x)
   reject(p,'destination collision '+kind,(2,q.name));x.unlink()
  q2=p/target(name,1);shutil.copytree(q,q2);reject(p,'duplicate selected nonce',(2,q.name));shutil.rmtree(q2)
  q3=retain(p,8,3);reject(p,'unrelated future retained generation',(2,q.name));shutil.rmtree(q3)
  q3=retain(p,8,0);q4=p/target(original(q3.name),1);shutil.copytree(q3,q4);reject(p,'unrelated duplicate retained nonce',(2,q.name));shutil.rmtree(q4)
  r=make_stage(p,8);reject(p,'unrelated source and retained conflict',(2,q.name));shutil.rmtree(r);shutil.rmtree(q3)
  for n in ('.pz-active.pending','.pz-ki-work','.pz-ki-retired-'+'0'*32,'.pz-ki-quarantine-'+'a'*32,'.pz-unknown','.pz-kl-q-'+'a'*32+'-00'):
   f=p/n;f.touch();reject(p,'unresolved residue '+n,(2,q.name));f.unlink()
  f=p/'.pz-active';v=f.read_bytes()
  for data in (b'',b'garbage',v+b'\n',v.replace(b'2,',b'1,'),v.replace(b'2,',b'02,'),v.replace(b'2,',b'9223372036854775808,')):
   f.write_bytes(data);reject(p,'invalid active '+repr(data[:20])+str(len(data)),(2,q.name))
  f.write_bytes(v);f.chmod(0o644);reject(p,'state mode',(2,q.name));f.chmod(0o600)
  b.rename(p/'missing');reject(p,'missing previous',(2,q.name));(p/'missing').rename(b)
  a.rename(p/'missing');reject(p,'missing current',(2,q.name));(p/'missing').rename(a)
  p=parent();q=retain(p,1,1);reject(p,'selected retained encoded future',(0,q.name))
  # All frozen files/topology.
  p=parent();q=retain(p,1,0)
  for path,(data,mode) in FILES.items():
   f=q/path
   if data:
    w=bytearray(data);w[len(w)//2]^=1;f.write_bytes(w);reject(p,'retained content '+path,(0,q.name));f.write_bytes(data)
   f.write_bytes(data+b'X');reject(p,'retained size '+path,(0,q.name));f.write_bytes(data)
   f.chmod(0o600 if mode!=0o600 else 0o644);reject(p,'retained mode '+path,(0,q.name));f.chmod(mode)
   f.unlink();reject(p,'retained missing '+path,(0,q.name));f.write_bytes(data);f.chmod(mode)
  for path in DIRS:
   f=q/path;f.chmod(0o755);reject(p,'directory mode '+path,(0,q.name));f.chmod(0o700)
   (f/'extra').touch();reject(p,'directory extra '+path,(0,q.name));(f/'extra').unlink()
  f=q/next(iter(FILES));os.link(f,p/'linked');reject(p,'retained hardlink',(0,q.name));(p/'linked').unlink()
  f.rename(p/'file');f.symlink_to(p/'file');reject(p,'retained symlink',(0,q.name));f.unlink();(p/'file').rename(f)
  f.rename(p/'file');os.mkfifo(f);reject(p,'retained FIFO',(0,q.name));f.unlink();(p/'file').rename(f)
  a=make_stage(p,2);(a/'extra').touch();reject(p,'unrelated corrupt stage',(0,q.name));shutil.rmtree(a)
  a=retain(p,2,0);(a/'extra').touch();reject(p,'unrelated corrupt retained',(0,q.name));shutil.rmtree(a)
  q.rename(p/'moved');q.symlink_to(p/'moved');reject(p,'retained root symlink',(0,q.name));q.unlink();(p/'moved').rename(q)
  # Inspect only pair, not mutation authorization.
  (q/'extra').touch();reject(p,'inspect invalid retained',('inspect',q.name));(q/'extra').unlink()
  missing=target('.pz-stage-'+'f'*32,0);reject(p,'inspect both absent',('inspect',missing))
  p=parent();q=retain(p,1,0)
  for i in range(256):(p/str(i)).touch()
  reject(p,'257 parent entries',(0,q.name));(p/'255').unlink()
  observe(p,'inspect local pair despite large namespace',('inspect',q.name),('RETAINED '+q.name+'\n').encode())
  fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_SH);reject(p,'parent lock busy',(0,q.name));os.close(fd)
  p.chmod(0o755);reject(p,'wrong parent mode',(0,q.name));p.chmod(0o700)
  with tempfile.TemporaryFile() as f:reject(p,'regular fd3',(0,q.name),f.fileno())
  for e in exes:
   p=parent();q=retain(p,1,0)
   for i in range(255):(p/str(i)).touch()
   fd=os.open(p,os.O_PATH|os.O_DIRECTORY)
   try:restore(p,q,0,e,fd)
   finally:os.close(fd)
  ok('256 entries and O_PATH authority')
  # Real KJ live and recovery plus real installed active/previous.
  p=parent();q=retain(p,1,0)
  for gen in range(3):assert KJ.invoke(p,('install',str(gen))).returncode==0
  restore(p,q,3,N);ok('real KJ installed stages protect state, restore unrelated','native integration')
  probes={}
  for phase in ('before-rename','after-rename','after-sync','fail-sync'):
   exe=base/('probe-'+phase);exe.write_bytes(layout(phase));exe.chmod(0o755);probes[phase]=exe
  for phase in ('before-rename','after-rename','after-sync'):
   p=parent();q=retain(p,1,0);before=snap(p);c=stopped(p,probes[phase],(0,q.name))
   reject(p,'lock held '+phase,('inspect',q.name));rc,o=finish(c);assert rc==-signal.SIGKILL and not o
   if phase=='before-rename':assert snap(p)==before;want=('RETAINED '+q.name+'\n').encode()
   else:moved(p,before,q.name);want=('OBSERVED_STAGE '+original(q.name)+'\n').encode()
   observe(p,'actual kill '+phase,('inspect',q.name),want)
  p=parent();q=retain(p,1,0);c=stopped(p,probes['before-rename'],(0,q.name));(p/original(q.name)).write_bytes(b'KEEP COLLISION');before=snap(p);rc,o=finish(c,False);assert rc==1 and not o and snap(p)==before;ok('kernel no-replace late collision','native')
  p=parent();q=retain(p,1,0);before=snap(p);r=invoke(p,(0,q.name),probes['fail-sync']);assert r.returncode==1 and not r.stdout;moved(p,before,q.name);observe(p,'injected fsync error preserves destination',('inspect',q.name),('OBSERVED_STAGE '+original(q.name)+'\n').encode())
  for e in exes:
   p=parent();q=retain(p,1,0);before=snap(p)
   with open('/dev/full','wb') as f:r=invoke(p,(0,q.name),e,stdout=f)
   assert r.returncode==1 and not r.stderr;moved(p,before,q.name)
  ok('ack ENOSPC retains destination')
  for e in exes:
   p=parent();q=retain(p,1,0);before=snap(p);rd,wr=os.pipe();os.close(rd)
   try:
    r=invoke(p,(0,q.name),e,stdout=wr);assert r.returncode==1 and not r.stderr;moved(p,before,q.name)
   finally:os.close(wr)
  ok('ack EPIPE retains destination')
  p=parent();q=retain(p,1,0);exe=base/'kj-stage';exe.write_bytes(kjl.layout('stage'));exe.chmod(0o755)
  c,f=KJ.stopped(p,exe);reject(p,'actual busy KJ journal',(0,q.name));KJ.finish(c,f);reject(p,'actual killed KJ journal',(0,q.name));assert KJ.recover(p).returncode==0;reject(p,'actual recovered unidentified journal',(0,q.name))
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','result','implementations'));w.writerows(rows)
 print(len(rows),'guarded restoration cases passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
