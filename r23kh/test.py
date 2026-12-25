"""External signed stage acceptance, exact artifact and namespace checks."""
import csv,gzip,hashlib,io,json,os,pathlib,random,re,stat,subprocess as sp,sys,tarfile,tempfile
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r23d'));from oracle import packet,check
sys.path.insert(0,str(ROOT/'r23f'));import stage as S
PACK=packet();NATIVE=R/'stage-native'
NAME=re.compile(rb'\.pz-stage-[0-9a-f]{32}\n\Z')
with tarfile.open(fileobj=io.BytesIO(gzip.decompress((ROOT/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz').read_bytes()))) as t:
 FILES={'profile/'+m.name:(t.extractfile(m).read(),m.mode) for m in t}
FILES['tools/verify-profile']=((ROOT/'r23b/verify-profile').read_bytes(),0o755)
FILES['tools/launch-static']=((ROOT/'r23c/launch-static').read_bytes(),0o755)
DIRS={'profile','tools','profile/bin','profile/data','profile/lib','profile/licenses','profile/reference','profile/tools'}
def tree(root):
 result={}
 for p in root.rglob('*'):
  s=p.lstat();rel=str(p.relative_to(root))
  if stat.S_ISDIR(s.st_mode):result[rel]=('dir',stat.S_IMODE(s.st_mode),s.st_uid)
  elif stat.S_ISREG(s.st_mode):result[rel]=('file',stat.S_IMODE(s.st_mode),s.st_uid,s.st_nlink,p.read_bytes())
  else:result[rel]=('other',s.st_mode)
 return result
def inspect(root):
 s=root.lstat();assert stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==0o700 and s.st_uid==os.geteuid()
 want={p:('dir',0o700,os.geteuid()) for p in DIRS}
 want.update({p:('file',m,os.geteuid(),1,b) for p,(b,m) in FILES.items()})
 assert tree(root)==want
 p=sp.run([ROOT/'r23b/verify-profile',root/'profile'],capture_output=True,timeout=10)
 assert (p.returncode,p.stdout,p.stderr)==(0,b'',b'')
def invoke(parent,data=PACK,exe=NATIVE,fd=None,stdout=sp.PIPE,env=None,umask=None):
 # Explicit fd3 adapter. Keep original fd3 open through Popen close_fds, then dup parent.
 own=fd is None
 if own:fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
 # fd3 may not be present if caller arranged descriptors differently; ensure it is valid.
 opened=None
 try:
  try:os.fstat(3)
  except OSError:opened=os.open('/dev/null',os.O_RDONLY);assert opened==3
  with tempfile.TemporaryFile() as f:
   f.write(data);f.seek(0)
   def pre():
    os.dup2(fd,3,inheritable=True)
    if umask is not None:os.umask(umask)
   return sp.run([exe],stdin=f,stdout=stdout,stderr=sp.PIPE,pass_fds=tuple({3,fd}),preexec_fn=pre,timeout=25,env=env)
 finally:
  if own:os.close(fd)
  if opened is not None:os.close(opened)
def accept(p,parent):
 assert p.returncode==0 and p.stderr==b'' and NAME.fullmatch(p.stdout),(p.returncode,p.stdout,p.stderr)
 root=parent/p.stdout.strip().decode();inspect(root);return root
def refuse(p,parent,before):
 assert (p.returncode,p.stdout,p.stderr)==(1,b'',b''),(p.returncode,p.stdout,p.stderr)
 assert tree(parent)==before
def main(out,seed):
 rows=[];rng=random.Random(seed)
 with tempfile.TemporaryDirectory() as td:
  parent=pathlib.Path(td);(parent/'keep').write_bytes(b'sentinel')
  # Pre-existing candidate-like directory and state sentinel may never be touched.
  old=parent/('.pz-stage-'+'0'*32);old.mkdir(mode=0o700);(old/'keep').write_bytes(b'old')
  (parent/'.pz-active').write_bytes(b'not stage authority')
  before=tree(parent)
  def case(label,data,valid=False):
   assert check(data)==valid,label
   p=invoke(parent,data)
   if valid:
    root=accept(p,parent);import shutil;shutil.rmtree(root);assert tree(parent)==before
   else:refuse(p,parent,before)
   rows.append((label,'accept' if valid else 'reject'))
  for i in range(5):case('healthy '+str(i),PACK,True)
  for i in range(256):
   for bit in range(8):
    b=PACK[:i]+bytes([PACK[i]^(1<<bit)])+PACK[i+1:];case(f'envelope {i}/{bit}',b)
  for i in range(350):
   at=rng.randrange(256,len(PACK));bit=rng.randrange(8)
   case(f'payload {at}/{bit}',PACK[:at]+bytes([PACK[at]^(1<<bit)])+PACK[at+1:])
  for i in (0,1,47,48,191,192,255,256,10372,51384,56261,len(PACK)-1):case('trunc '+str(i),PACK[:i])
  for b in (b'\0',b'x',b'\0'*4096,PACK):case('surplus '+str(len(b)),PACK+b)
  for i in range(20):
   b=bytearray(PACK)
   for _ in range(4):b[rng.randrange(len(b))]^=1<<rng.randrange(8)
   case('multi '+str(i),bytes(b))
  # Parent mode/descriptor restrictions and restrictive caller umasks.
  for mode in (0o755,0o777,0o500,0o711):
   parent.chmod(mode);refuse(invoke(parent),parent,before);parent.chmod(0o700);rows.append(('parent mode '+oct(mode),'reject'))
  with tempfile.TemporaryFile() as f:refuse(invoke(parent,fd=f.fileno()),parent,before);rows.append(('regular fd3','reject'))
  for u in (0,0o777,0o022,0o077):
   root=accept(invoke(parent,umask=u),parent);import shutil;shutil.rmtree(root);assert tree(parent)==before;rows.append(('umask '+oct(u),'accept'))
  # O_PATH is a valid explicit directory authority.
  fd=os.open(parent,os.O_PATH|os.O_DIRECTORY)
  try:root=accept(invoke(parent,fd=fd),parent);import shutil;shutil.rmtree(root);rows.append(('O_PATH parent','accept'))
  finally:os.close(fd)
  root=accept(invoke(parent,env={'PATH':str(parent),'LD_PRELOAD':'/not-real.so','LD_LIBRARY_PATH':str(parent)}),parent);import shutil;shutil.rmtree(root);assert tree(parent)==before;rows.append(('hostile env','accept'))
  # Real stdout I/O failure cleans up stage and doesn't change preexisting tree.
  with open('/dev/full','wb') as full:
   p=invoke(parent,stdout=full);assert p.returncode==1 and p.stderr==b'' and tree(parent)==before;rows.append(('ack ENOSPC','reject'))
  # Independent R23-F baseline: exact same namespace/file bytes.
  with tempfile.TemporaryFile() as f:
   f.write(PACK);f.seek(0);ext=S.stage(f.fileno(),parent)
  nat=accept(invoke(parent),parent);assert tree(ext)==tree(nat);inspect(ext);rows.append(('unmodified F stage parity','accept'))
  shutil.rmtree(ext);shutil.rmtree(nat);assert tree(parent)==before
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('case','result'));w.writerows(rows)
 print(len(rows),'primary signed stage cases passed;',sum(x[1]=='accept' for x in rows),'accepted',sum(x[1]=='reject' for x in rows),'rejected')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
