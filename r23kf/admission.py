"""Real frozen native admission + independent consumer + KE decoder + KF parser."""
import gzip,hashlib,os,pathlib,runpy,subprocess as sp,tempfile
from strict_oracle import verify
R=pathlib.Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23jc-abs/test.py'));S=T['S'];packet=T['packet']
n=0
def ok(cond):
 global n
 assert cond;n+=1
record=packet()
with tempfile.TemporaryFile() as f:
 f.write(record);f.seek(0);fd=S.admit(f.fileno())
 try:
  cat,archive,verifier,launcher=S.artifacts(fd)
  ok(hashlib.sha256(cat).hexdigest()=='313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f')
  ok(hashlib.sha256(archive).hexdigest()=='d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f')
  p=sp.run([R.parent/'r23ke/gunzip-native'],input=archive,capture_output=True,timeout=5)
  raw=gzip.decompress(archive);ok((p.returncode,p.stdout,p.stderr)==(0,raw,b''))
  q=sp.run([R/'ustar-native'],input=p.stdout,capture_output=True,timeout=5)
  want=verify(raw);ok(want is not None and (q.returncode,q.stdout,q.stderr)==(0,want,b''))
  files,modes=S.verified_archive(cat,archive);ok(len(files)==len(modes)==31)
  for row in q.stdout.decode().splitlines()[1:]:
   name,pos,size,mode=row.split('\t');pos=int(pos);size=int(size)
   ok(raw[pos:pos+size]==files[name] and int(mode,8)==modes[name])
 finally:os.close(fd)
for at in (0,48,192,256,10372,59325):
 damaged=bytearray(record);damaged[at]^=1
 with tempfile.TemporaryFile() as f:
  f.write(damaged);f.seek(0)
  try:fd=S.admit(f.fileno())
  except S.Refusal:ok(True)
  else:os.close(fd);raise AssertionError('tampered admission accepted')
# Valid gzip wrapper/integrity is not sufficient for TAR identity.
bad=bytearray(raw);bad[512]^=1
p=sp.run([R.parent/'r23ke/gunzip-native'],input=gzip.compress(bad,mtime=0),capture_output=True,timeout=5)
ok((p.returncode,p.stdout,p.stderr)==(0,bytes(bad),b''))
q=sp.run([R/'ustar-native'],input=p.stdout,capture_output=True,timeout=5)
ok((q.returncode,q.stdout,q.stderr)==(1,b'',b''))
print(n,'signed-admission/decoder/catalog/index integration assertions passed')
print('index SHA-256',hashlib.sha256(want).hexdigest())
