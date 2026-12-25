"""Independent filesystem cases and byte-for-byte native/C inventory parity."""
import csv,fcntl,importlib.util,json,os,pathlib,shutil,signal,stat,struct,subprocess as sp,sys,tempfile
from layout import R,ROOT,fixture,layout
from decode import decode
spec=importlib.util.spec_from_file_location('kjtest',ROOT/'r23kj/test.py')
# KJ test imports layout by name, so use its helpers via path-isolated module loading.
sys.path.insert(0,str(ROOT/'r23kj'));old=sys.modules.pop('layout');spec2=importlib.util.spec_from_file_location('layout',ROOT/'r23kj/layout.py');kjl=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(kjl);sys.modules['layout']=kjl
KJ=importlib.util.module_from_spec(spec);spec.loader.exec_module(KJ);sys.modules['layout']=old;sys.path.pop(0)
K=KJ.K.K;N=R/'inventory-native';DIRS,FILES=fixture()
def invoke(p,exe=N,fd=None,stdout=sp.PIPE):
 return K.invoke(p,data=b'',exe=exe,fd=fd,stdout=stdout)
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
def main(out,baseline):
 rows=[]
 exes=[N,baseline/'inventory-c-O0',baseline/'inventory-c-O3']
 def run(p,label,check=lambda d:True,fail=False,fd=None):
  before=snap(p);results=[invoke(p,e,fd) for e in exes];a=results[0]
  assert all((x.returncode,x.stdout,x.stderr)==(a.returncode,a.stdout,a.stderr) for x in results),(label,[(x.returncode,len(x.stdout),x.stderr) for x in results])
  assert snap(p)==before,label
  if fail:assert (a.returncode,a.stdout,a.stderr)==(1,b'',b''),(label,a)
  else:
   assert a.returncode==0 and not a.stderr,(label,a);d=decode(a.stdout);assert check(d), (label,d)
  rows.append((label,'pass','native + C O0 + C O3'))
 def item(d,name):return next(x for x in d['records'] if x['name']==name)
 with tempfile.TemporaryDirectory() as td:
  base=pathlib.Path(td)
  def parent(n):p=base/n;p.mkdir(mode=0o700);return p
  p=parent('empty');run(p,'empty',lambda d:d['state']==0 and not d['records'])
  (p/'sentinel').write_bytes(b'keep');run(p,'foreign name ignored',lambda d:d['seen']==1 and d['records']==[])
  p=parent('real');names=[]
  for gen in range(3):
   r=KJ.invoke(p,('install',str(gen)));assert r.returncode==0;rname=r.stdout.splitlines()[0][7:].decode();names.append(rname)
   def real(d):
    assert d['state']==1 and d['generation']==gen+1 and item(d,rname)['status']==1 and item(d,rname)['role']==1
    if gen:assert item(d,names[-2])['role']==2
    if gen==2:assert item(d,names[0])['role']==3
    return True
   run(p,'actual KJ install '+str(gen+1),real)
  r=sp.run([KJ.KD,p,'rollback','3'],capture_output=True);assert r.returncode==0
  run(p,'actual KD rollback',lambda d:d['generation']==4 and item(d,names[1])['role']==1 and item(d,names[2])['role']==3)
  orphan=make_stage(p,100);run(p,'orphan exact stage',lambda d:item(d,orphan.name)['status']==1 and item(d,orphan.name)['role']==4)
  # independent expected fixture mutations on every path
  p=parent('mutations');s=make_stage(p,1);run(p,'frozen fixture',lambda d:item(d,s.name)['status']==1 and item(d,s.name)['role']==4)
  for name,(b,m) in FILES.items():
   f=s/name
   if b:
    x=bytearray(b);x[len(x)//2]^=1;f.write_bytes(x);run(p,'byte '+name,lambda d:item(d,s.name)['status']==3);f.write_bytes(b)
   f.write_bytes(b+b'X');run(p,'size '+name,lambda d:item(d,s.name)['status']==3);f.write_bytes(b)
   f.chmod(0o600 if m!=0o600 else 0o644);run(p,'mode '+name,lambda d:item(d,s.name)['status']==3);f.chmod(m)
   f.unlink();run(p,'missing '+name,lambda d:item(d,s.name)['status']==3);f.write_bytes(b);f.chmod(m)
  for name in DIRS:
   f=s/name;f.chmod(0o755);run(p,'directory mode '+name,lambda d:item(d,s.name)['status']==3);f.chmod(0o700)
   (f/'extra').write_bytes(b'x');run(p,'directory extra '+name,lambda d:item(d,s.name)['status']==3);(f/'extra').unlink()
  name=next(iter(FILES));f=s/name;dest=p/'linked';os.link(f,dest);run(p,'file hardlink',lambda d:item(d,s.name)['status']==3);dest.unlink()
  f.rename(dest);f.symlink_to(dest);run(p,'file symlink',lambda d:item(d,s.name)['status']==3);f.unlink();dest.rename(f)
  f.rename(dest);os.mkfifo(f);run(p,'file FIFO',lambda d:item(d,s.name)['status']==3);f.unlink();dest.rename(f)
  run(p,'restored exact stage',lambda d:item(d,s.name)['status']==1)
  # Canonical active pointer and exact missing references.
  p=parent('state');a=make_stage(p,1);b=make_stage(p,2);write_state(p,2,a.name,b.name)
  run(p,'canonical pointer',lambda d:d['flags']==3 and item(d,b.name)['role']==2)
  shutil.rmtree(b);run(p,'missing previous',lambda d:d['flags']==1 and d['previous']==b.name)
  shutil.rmtree(a);run(p,'missing current and previous',lambda d:d['flags']==0 and d['current']==a.name)
  a=make_stage(p,1);f=p/'.pz-active';valid=f.read_bytes()
  for data in [b'',b'garbage',valid+b'\n',valid.replace(b'2,',b'1,'),valid.replace(b'2,',b'02,'),valid.replace(b'2,',b'0,'),valid.replace(b'2,',b'9223372036854775808,'),valid.replace(b.name.encode(),a.name.encode()),valid.replace(b'.pz-stage-',b'.pz-LINK--',1),b' '*513]:
   f.write_bytes(data);run(p,'invalid state '+str(len(data))+' '+str(data[:40]),lambda d:d['state']==2 and item(d,a.name)['role']==5)
  import random
  rng=random.Random(2311)
  for i in range(128):
   v=bytearray(valid);at=rng.randrange(len(v));v[at]^=1<<rng.randrange(8);f.write_bytes(v)
   run(p,'state sampled bit '+str(i),lambda d:d['state'] in (1,2))
  f.write_bytes(valid);f.chmod(0o644);run(p,'state mode',lambda d:d['state']==2);f.chmod(0o600)
  os.link(f,p/'link');run(p,'state hardlink',lambda d:d['state']==2);(p/'link').unlink()
  f.rename(p/'target');f.symlink_to(p/'target');run(p,'state symlink',lambda d:d['state']==2);f.unlink();(p/'target').rename(f)
  # Journal types, missing receipt, nonce/identity metadata, actual receipt target missing.
  p=parent('journals');a=make_stage(p,1);b=make_stage(p,2);write_state(p,1,a.name)
  j=make_journal(p,3,1,0,a.name);run(p,'done current match',lambda d:item(d,j.name)['status']==1 and item(d,j.name)['role']==1)
  r=make_journal(p,4,2,1,b.name);run(p,'recovered referenced',lambda d:item(d,b.name)['role']==3 and item(d,r.name)['role']==2)
  shutil.rmtree(b);run(p,'missing receipt stage',lambda d:item(d,r.name)['flags']==1)
  c=make_stage(p,3);live=make_journal(p,2,3,1);run(p,'live unidentified',lambda d:item(d,live.name)['status']==2 and item(d,c.name)['role']==5)
  fd=os.open(live,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX);run(p,'live busy',lambda d:item(d,live.name)['status']==4);os.close(fd)
  m=live/'.pz-kj-intent';original=m.read_bytes()
  for pos in (0,8,16,24,32,63):
   x=bytearray(original);x[pos]^=255;m.write_bytes(x);run(p,'intent mutation '+str(pos),lambda d:item(d,live.name)['status']==3);m.write_bytes(original)
  m.chmod(0o644);run(p,'intent mode',lambda d:item(d,live.name)['status']==3);m.chmod(0o600)
  m.unlink();run(p,'markerless live',lambda d:item(d,live.name)['status']==3);m.write_bytes(original);m.chmod(0o600)
  sf=live/'.pz-kj-staged'
  for data in (b'',b'x'*43,c.name.encode()+b'X',c.name.upper().encode()+b'\n',c.name.encode()+b'\nX'):
   sf.write_bytes(data);sf.chmod(0o600);run(p,'receipt malformed '+str(data[:5])+str(len(data)),lambda d:item(d,live.name)['status']==3)
  sf.write_text(c.name+'\n');run(p,'valid live receipt',lambda d:item(d,c.name)['role']==3 and item(d,live.name)['status']==1)
  sf.chmod(0o644);run(p,'receipt mode',lambda d:item(d,live.name)['status']==3);sf.chmod(0o600)
  os.link(sf,p/'receipt-link');run(p,'receipt hardlink',lambda d:item(d,live.name)['status']==3);(p/'receipt-link').unlink()
  sf.rename(p/'receipt-target');sf.symlink_to(p/'receipt-target');run(p,'receipt symlink',lambda d:item(d,live.name)['status']==3);sf.unlink();(p/'receipt-target').rename(sf)
  bad=j.with_name('.pz-kj-done-'+'f'*32);j.rename(bad);run(p,'retired nonce mismatch',lambda d:item(d,bad.name)['status']==3);bad.rename(j)
  (j/'.pz-kj-staged').unlink();run(p,'done missing receipt invalid',lambda d:item(d,j.name)['status']==3)
  live.rename(p/'moved');live.symlink_to(p/'moved');run(p,'journal symlink',lambda d:item(d,live.name)['status']==3);live.unlink();(p/'moved').rename(live)
  # Actual KJ stops/kill at durable intent, transfer, receipt, activation.
  for phase in ('journal-created','intent','stage','receipt','staged-ack','active'):
   p=parent('real-crash-'+phase);exe=base/('probe-'+phase);exe.write_bytes(kjl.layout(phase));exe.chmod(0o755)
   c,f=KJ.stopped(p,exe)
   if phase!='journal-created':run(p,'real busy '+phase,lambda d:item(d,'.pz-kj-install')['status']==4)
   KJ.finish(c,f)
   def interrupted(d):
    r=item(d,'.pz-kj-install')
    assert r['status']==(3 if phase=='journal-created' else 2 if phase in ('intent','stage') else 1)
    if phase=='active':assert r['role']==1 and d['generation']==1
    if phase=='stage':assert any(x['kind']==1 and x['role']==5 and x['status']==1 for x in d['records'])
    return True
   run(p,'real killed '+phase,interrupted)
   if phase!='journal-created':
    assert KJ.recover(p).returncode==0
    run(p,'real recovered '+phase,lambda d:any(x['kind']==4 for x in d['records']) and d['generation']==int(phase=='active'))
  # Known unresolved KI and pending; unknown reserved names suppressed.
  p=parent('residue');s=make_stage(p,1)
  for n,k in [('.pz-ki-work',5),('.pz-ki-retired-'+'0'*32,6),('.pz-ki-quarantine-'+'a'*32,7),('.pz-active.pending',8),('.pz-unknown\nline',9),('.pz-stage-'+'x'*32,9),('.pz-'+'a'*100,9)]:
   (p/n).touch();run(p,'residue '+str(k)+repr(n),lambda d:any(x['kind']==k and x['status']==5 for x in d['records']) and item(d,s.name)['role']==5)
  # Exact bound incl unrelated entries. Parent lock and descriptor failure are fail-closed.
  p=parent('bound')
  for i in range(256):(p/str(i)).touch()
  run(p,'256 entries',lambda d:d['seen']==256 and not d['records']);(p/'overflow').touch();run(p,'257 entries refuse',fail=True)
  p=parent('max-report')
  for i in range(256):(p/('.pz-unknown-'+str(i))).touch()
  run(p,'256 reserved records max output',lambda d:len(d['records'])==256 and d['flags']==4)
  p=parent('authority');fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_SH);run(p,'parent busy shared',fail=True);fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
  fd=os.open(p,os.O_PATH|os.O_DIRECTORY);run(p,'O_PATH authority',fd=fd);os.close(fd)
  with tempfile.TemporaryFile() as f:run(p,'regular fd3',fail=True,fd=f.fileno())
  p.chmod(0o755);run(p,'invalid parent mode',fail=True);p.chmod(0o700)
  before=snap(p)
  for e in exes:
   with open('/dev/full','wb') as f:r=invoke(p,e,stdout=f);assert r.returncode==1 and not r.stderr
  assert before==snap(p);rows.append(('output ENOSPC','pass','all three'))
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','result','implementations'));w.writerows(rows)
 print(len(rows),'native/C/C optimized parity cases passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
