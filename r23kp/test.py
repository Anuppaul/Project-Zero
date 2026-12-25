"""External package/reproduction, installed verifier parity, package-only lifecycle tests."""
import csv,fcntl,hashlib,json,os,pathlib,random,shutil,stat,subprocess as sp,sys,tempfile
from catalog import R,ROOT,BASENAME,ARCHIVE,VERSION,sha,canonical,directories
from pack import build,verify,files,extract_verified
N=R/'verify-kit';ACK=b'VERIFIED_KIT 1.0.0\n'
def snap(p):
 ret={}
 for q in p.rglob('*'):
  s=q.lstat();typ=stat.S_IFMT(s.st_mode);ret[str(q.relative_to(p))]=(s.st_mode,s.st_uid,s.st_ino,s.st_nlink,s.st_mtime_ns,q.read_bytes() if typ==stat.S_IFREG else os.readlink(q) if typ==stat.S_IFLNK else None)
 return ret
def invoke(p,exe=N,args=(),fd=None,stdout=sp.PIPE,data=b'',cwd=None,env=None):
 own=fd is None;fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY) if own else fd;dummy=None
 try:
  try:os.fstat(3)
  except OSError:dummy=os.open('/dev/null',os.O_RDONLY);assert dummy==3
  return sp.run([exe,*map(str,args)],input=data,stdout=stdout,stderr=sp.PIPE,pass_fds=tuple({fd,3}),preexec_fn=lambda:os.dup2(fd,3,inheritable=True),cwd=cwd,env=env,timeout=35)
 finally:
  if own:os.close(fd)
  if dummy is not None:os.close(dummy)
def result(r):return r.returncode,r.stdout,r.stderr
def main(out,baseline):
 rows=[];exes=[N,baseline/'verify-c-O0',baseline/'verify-c-O3']
 def ok(label,impl='native + C O0 + C O3'):rows.append((label,'pass',impl))
 def run(p,label,want=0,args=(),fd=None):
  b=snap(p)
  for e in exes:
   r=invoke(p,e,args,fd);assert result(r)==(want,ACK if want==0 else b'',b''),(label,e,r)
   assert snap(p)==b,label
  ok(label)
 def external_reject(label,items):
  try:verify(*items)
  except ValueError:ok(label,'external package checks')
  else:raise AssertionError(label)
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td);dist=t/'download';dist.mkdir()
  items=tuple((R/'dist'/n).read_bytes() for n in (ARCHIVE,'release.json','SHA256SUMS'))
  assert build()==items==build();ok('deterministic repeated canonical archive and descriptor','external package checks')
  for n,b in zip((ARCHIVE,'release.json','SHA256SUMS'),items):(dist/n).write_bytes(b)
  assert sp.run(['sha256sum','-c','SHA256SUMS'],cwd=dist,capture_output=True).returncode==0;ok('host checksum verification prior to extraction','external package checks')
  for pos in (0,10,len(items[0])//2,len(items[0])-1):
   b=bytearray(items[0]);b[pos]^=1;external_reject('archive byte mutation '+str(pos),(bytes(b),*items[1:]))
  for b in (items[0][:-1],items[0]+b'X',b'',b'\x00'*1024):external_reject('archive length/canonical mutation '+str(len(b)),(b,*items[1:]))
  external_reject('descriptor changed',(items[0],items[1]+b' ',items[2]));external_reject('checksum changed',(items[0],items[1],items[2].replace(b'4',b'0',1)))
  # Even a re-computed attacker-controlled descriptor/checksum cannot authorize noncanonical release.
  bad=items[0]+b'X';doc=json.loads(items[1]);doc['archive']['bytes']=len(bad);doc['archive']['sha256']=sha(bad)
  external_reject('self-consistent untrusted archive rejected',(bad,canonical(doc),(sha(bad)+'  '+ARCHIVE+'\n').encode()))
  try:extract_verified(bad,items[1],items[2],t/'bad-extract')
  except ValueError:assert not (t/'bad-extract').exists();ok('invalid extraction never writes','external package checks')
  else:raise AssertionError('bad extract')
  # Standard verified distribution installation, no source tree or interpreter needed by runtime.
  dest=t/'install';dest.mkdir(mode=0o700)
  sp.run(['tar','-xzf',str(dist/ARCHIVE),'-C',str(dest),'--no-same-owner','--same-permissions'],check=True)
  p=dest/BASENAME;f=files()
  assert set(x.relative_to(p).as_posix() for x in p.rglob('*') if x.is_file())==set(f)
  for n,(b,m,_) in f.items():assert (p/n).read_bytes()==b and stat.S_IMODE((p/n).stat().st_mode)==m
  descriptor=json.loads(items[1]);assert {e['path']:e['sha256'] for e in descriptor['members']}=={n:sha(b) for n,(b,m,s) in f.items()}
  manifest=json.loads((p/'manifest.json').read_bytes());assert len(manifest['commands'])==11 and len(manifest['components'])==5 and manifest['version']==VERSION
  ok('archive exact members modes, release descriptor and capability manifest','external package checks')
  run(p,'healthy installed catalog')
  p2=t/'external-extract';extract_verified(*items,p2);run(p2,'independent exclusive extraction')
  try:extract_verified(*items,p2)
  except FileExistsError:ok('existing extraction destination refused','external package checks')
  else:raise AssertionError('replacement allowed')
  # Every integrity subject individually tested for content, mode, size, missing; self bytes covered by external pin.
  for n,(b,m,_) in f.items():
   q=p/n
   if n!='bin/verify-kit':
    v=bytearray(b);v[len(v)//2]^=1;q.write_bytes(v);run(p,'file bytes '+n,1);q.write_bytes(b)
   q.write_bytes(b+b'X');run(p,'file size '+n,1);q.write_bytes(b)
   q.chmod(0o600 if m!=0o600 else 0o644);run(p,'file mode '+n,1);q.chmod(m)
   q.unlink();run(p,'file missing '+n,1);q.write_bytes(b);q.chmod(m)
  for d in directories(f):
   q=p/d;q.chmod(0o755);run(p,'directory mode '+repr(d),1);q.chmod(0o700)
   (q/'extra').write_bytes(b'extra');run(p,'directory extra '+repr(d),1);(q/'extra').unlink()
  q=p/'manifest.json';external=t/'outside';os.link(q,external);run(p,'manifest hardlink',1);external.unlink()
  q.rename(external);q.symlink_to(external);run(p,'manifest symlink',1);q.unlink();external.rename(q)
  q.rename(external);os.mkfifo(q);run(p,'manifest FIFO',1);q.unlink();external.rename(q)
  q=p/'docs/r23ko';q.rename(external);q.symlink_to(external);run(p,'directory symlink',1);q.unlink();external.rename(q)
  q=p/'bin/sdk-native';b=q.read_bytes();rng=random.Random(23016)
  for i in range(48):
   v=bytearray(b);at=rng.randrange(len(v));v[at]^=1<<rng.randrange(8);q.write_bytes(v);run(p,'sampled native payload bit '+str(i),1)
  q.write_bytes(b)
  run(p,'restored exact catalog')
  # Explicit negative trust-boundary case: same-size self replacement is not independently hashed.
  q=p/'bin/verify-kit';b=q.read_bytes();v=bytearray(b);v[-1]^=1;q.write_bytes(v);run(p,'self bytes excluded; trust external archive pin',0);q.write_bytes(b)
  run(p,'extra argument rejected',1,('extra',))
  with tempfile.TemporaryFile() as fd:run(p,'regular fd3 refused',1,fd=fd.fileno())
  fd=os.open(p,os.O_PATH|os.O_DIRECTORY);run(p,'O_PATH authority',0,fd=fd);os.close(fd)
  fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX);run(p,'exclusive lock refusal',1);os.close(fd)
  for e in exes:
   with open('/dev/full','wb') as ff:r=invoke(p,e,stdout=ff);assert r.returncode==1 and not r.stderr
  ok('ack output failure')
  # Native runtime from extracted kit only, FD3 distinct state parent, unrelated cwd and empty PATH.
  sandbox=t/'runtime-cwd';sandbox.mkdir(mode=0o700);state=t/'state';state.mkdir(mode=0o700)
  before=snap(p);native=p/'bin/sdk-native';env={'PATH':'','HOME':str(sandbox),'LC_ALL':'C'}
  r=invoke(p,p/'bin/verify-kit',cwd=sandbox,env=env);assert result(r)==(0,ACK,b'');ok('extracted native verifier standalone empty PATH','packaged native')
  def cmd(args,want=None,data=b''):
   r=invoke(state,native,args,cwd=sandbox,env=env,data=data);assert r.returncode==0 and not r.stderr,(args,r)
   if want is not None:assert r.stdout==want,(args,r.stdout,want)
   ok('packaged '+args[0]+' '+(' '.join(str(x) for x in args[1:]) if args[0] not in ('activate','quarantine','restore','inspect-quarantine','inspect-restore') else 'explicit stage'), 'packaged native')
   return r.stdout
  cmd(('status',),b'{"current":null,"generation":0,"previous":null}\n')
  cmd(('recover-install',),b'CLEAN\n')
  reply=cmd(('install',0),data=(p/'fixtures/r23a-lab-release.pzsdk').read_bytes());a=reply.splitlines()[0][7:].decode();assert json.loads(reply.splitlines()[1][7:])['generation']==1
  # Only fixture orchestration uses Python, not native runtime; copy the actually installed exact stage.
  b='.pz-stage-'+'1'*32;c='.pz-stage-'+'2'*32
  shutil.copytree(state/a,state/b);shutil.copytree(state/a,state/c)
  cmd(('activate',1,b));assert json.loads((state/'.pz-active').read_bytes())['generation']==2
  inv=cmd(('inventory',));assert inv.startswith(b'PZKM002\0') and c.encode() in inv
  q='.pz-kl-q-'+c[10:]+'-2';inode=(state/c).stat().st_ino
  cmd(('quarantine',2,c),('QUARANTINED '+q+'\n').encode());assert (state/q).stat().st_ino==inode
  cmd(('inspect-quarantine',2,c),('OBSERVED '+q+'\n').encode())
  cmd(('inspect-restore',q),('RETAINED '+q+'\n').encode())
  cmd(('restore',2,q),('RESTORED '+c+'\n').encode());assert (state/c).stat().st_ino==inode and not (state/q).exists()
  cmd(('rollback',2));assert json.loads((state/'.pz-active').read_bytes())==dict(current=a,generation=3,previous=None)
  pending=state/'.pz-active.pending';pending.write_bytes(b'partial');pending.chmod(0o600)
  cmd(('recover-state',));assert not pending.exists();assert snap(p)==before;ok('packaged runtime never mutates kit, no cwd outputs','packaged native')
  assert not list(sandbox.iterdir())
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','result','implementations'));w.writerows(rows)
 print(len(rows),'versioned kit checks passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
