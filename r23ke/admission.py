"""External fixture glue: real frozen R23-E signed admission and independent consumption."""
import gzip,hashlib,os,pathlib,runpy,subprocess as sp,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23jc-abs/test.py'));S=T['S'];packet=T['packet']
n=0
def ok(cond):
 global n
 assert cond;n+=1
record=packet()
with tempfile.TemporaryFile() as f:
 f.write(record);f.seek(0)
 fd=S.admit(f.fileno())
 try:
  cat,archive,verifier,launcher=S.artifacts(fd)
  ok(hashlib.sha256(archive).hexdigest()=='d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f')
  ok(len(archive)==41012)
  p=sp.run([R/'gunzip-native'],input=archive,capture_output=True,timeout=5)
  want=gzip.decompress(archive)
  ok((p.returncode,p.stdout,p.stderr)==(0,want,b''));ok(len(want)==194560)
  # Independently verify exact catalog and archive under existing frozen R23-F policy.
  files,modes=S.verified_archive(cat,archive);ok(len(files)==31 and len(modes)==31)
 finally:os.close(fd)
for at in (0,48,192,256,10372,59325):
 damaged=bytearray(record);damaged[at]^=1
 with tempfile.TemporaryFile() as f:
  f.write(damaged);f.seek(0)
  try:
   fd=S.admit(f.fileno())
  except S.Refusal:ok(True)
  else:os.close(fd);raise AssertionError('tampered admission accepted')
print(n,'signed-admission/decoder integration assertions passed')
print('decoded SHA-256',hashlib.sha256(want).hexdigest())
