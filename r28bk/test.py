"""Lab-only key generation and review, never physical or owner acceptance."""
if not __debug__:raise RuntimeError('Assertions required')
import contextlib,fcntl,importlib.util,io,json,os,pathlib,shutil,subprocess as sp,sys,tempfile
import review_ledger as L
B=L.B
spec=importlib.util.spec_from_file_location('bj_test',B.ROOT/'r28bj/test.py')
BJ=importlib.util.module_from_spec(spec);spec.loader.exec_module(BJ)
def refused(f):
 try:f()
 except (ValueError,OSError,TypeError,KeyError,sp.SubprocessError):return
 raise AssertionError('unexpected admission')
def key(p,n):
 k=p/(n+'.key');u=p/(n+'.pub')
 sp.run(['/usr/bin/openssl','genpkey','-algorithm','ED25519','-outform','DER','-out',k],check=True,capture_output=True)
 sp.run(['/usr/bin/openssl','pkey','-inform','DER','-in',k,'-pubout','-outform','DER','-out',u],check=True,capture_output=True)
 k.chmod(0o600);u.chmod(0o600);return k,u
def main(report):
 rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp);t.chmod(0o700)
  o,op=key(t,'owner');r,rp=key(t,'reviewer');x,xp=key(t,'other')
  pin=L.digest(L.keybytes(L.public(op)));ledger=t/'ledger';a0=t/'anchor0.json';a1=t/'anchor1.json';a2=t/'anchor2.json'
  refused(lambda:L.initialize(t/'bad',op,rp,o,'0'*64,t/'bad.json'))
  refused(lambda:L.initialize(t/'same',op,op,o,pin,t/'same.json'))
  refused(lambda:L.initialize(t/'wrong',op,rp,x,pin,t/'wrong.json'))
  o.chmod(0o644);refused(lambda:L.initialize(t/'mode',op,rp,o,pin,t/'mode.json'));o.chmod(0o600)
  assert L.initialize(ledger,op,rp,o,pin,a0)['sequence']==0
  assert L.verify(ledger,pin,a0)['sequence']==0
  refused(lambda:L.verify(ledger,'0'*64,a0))
  ok('Ed25519 owner-pinned genesis, distinct reviewer, wrong key and unsafe private mode rejected')
  seen=[];original=B.verify
  cfile=t/'challenge.json';packet=t/'packet'
  def capture(c,path,portable=False):
   v=original(c,path,portable)
   if not portable and not seen:
    seen.append(c);L.write_path(cfile,L.line(c));shutil.copytree(path,packet)
    out=L.append(ledger,pin,a0,r,cfile,path,False,'REVIEWED_CANDIDATE')
    assert out['sequence']==1 and not out['gate_promoted']
   return v
  try:
   B.verify=capture
   with contextlib.redirect_stdout(io.StringIO()):BJ.main(t/'prior.txt')
  finally:B.verify=original
  assert len(seen)==1 and (t/'prior.txt').read_bytes()==(B.ROOT/'r28bj/tests.txt').read_bytes()
  assert original(seen[0],packet,True)['integrity']=='VERIFIED'
  ok('actual private Xorg BJ candidate, exact origin recheck and all twelve prior test groups retained')
  refused(lambda:L.verify(ledger,pin,a0))
  refused(lambda:L.append(ledger,pin,a0,r,cfile,packet,True,'REVIEWED_CANDIDATE'))
  refused(lambda:L.checkpoint(ledger,pin,a0,a1,x))
  assert L.checkpoint(ledger,pin,a0,a1,o)['sequence']==1
  refused(lambda:L.checkpoint(ledger,pin,a0,a1,o))
  assert L.verify(ledger,pin,a1)['sequence']==1
  refused(lambda:L.verify(ledger,pin,a0))
  ok('pending review blocks verification and further append until separate owner checkpoint')
  refused(lambda:L.append(ledger,pin,a1,r,cfile,packet,True,'REVIEWED_CANDIDATE'))
  refused(lambda:L.append(ledger,pin,a1,r,cfile,packet,False,'REVIEWED_CANDIDATE'))
  ok('same challenge or manifest replay and copied-origin claim refused')
  # Synthetic rechallenge of existing lab bytes for two-entry chain tests only;
  # not a second physical event or real acceptance.
  c2=B.challenge();cfile2=t/'challenge2.json';L.write_path(cfile2,L.line(c2))
  p2=t/'packet2';shutil.copytree(packet,p2)
  d=json.loads((p2/'desktop.json').read_bytes());d['challenge']=c2;(p2/'desktop.json').write_bytes(L.line(d))
  fd=B.privdir(p2)
  try:
   with B.packet_dirs(fd) as ds:
    files,_=B.packet_files(fd,ds);(p2/'manifest.json').write_bytes(L.line(B.manifest_value(c2,files)))
  finally:os.close(fd)
  refused(lambda:L.append(ledger,pin,a1,x,cfile2,p2,True,'REJECTED_CANDIDATE'))
  bad=p2/'summary.json';old=bad.read_bytes();bad.write_bytes(old+b' ')
  refused(lambda:L.append(ledger,pin,a1,r,cfile2,p2,True,'REJECTED_CANDIDATE'));bad.write_bytes(old)
  assert L.append(ledger,pin,a1,r,cfile2,p2,True,'REJECTED_CANDIDATE')['sequence']==2
  refused(lambda:L.verify(ledger,pin,a1))
  assert L.checkpoint(ledger,pin,a1,a2,o)['sequence']==2
  v=L.verify(ledger,pin,a2);assert v['sequence']==2 and not v['authenticated_physical_witness'] and not v['gate_promoted'] and not v['project_complete']
  with L.locked(ledger) as fd:
   s=L.scan(fd,pin)
   assert [e['verification'] for e in s['entries']]==['ORIGIN_NATIVE_RECHECK','PORTABLE_CONTENT']
   assert [e['decision'] for e in s['entries']]==['REVIEWED_CANDIDATE','REJECTED_CANDIDATE']
   for e,c,p in zip(s['entries'],(cfile,cfile2),(packet,p2)):
    assert e['challenge_sha256']==L.digest(c.read_bytes()) and e['packet_manifest_sha256']==L.digest((p/'manifest.json').read_bytes())
  ok('two real signed records, portable mode and explicit rejection, challenge and manifest exact digest binding')
  copy=t/'mutated';shutil.copytree(ledger,copy);e=copy/L.filename(2);raw=e.read_bytes()
  doc=json.loads(raw);doc['payload']['gate_promoted']=True;e.write_bytes(L.line(doc));refused(lambda:L.verify(copy,pin,a2))
  doc=json.loads(raw);doc['signature']=('1' if doc['signature'][0]=='0' else '0')+doc['signature'][1:];e.write_bytes(L.line(doc));refused(lambda:L.verify(copy,pin,a2))
  e.write_bytes(raw);e.chmod(0o644);refused(lambda:L.verify(copy,pin,a2));e.chmod(0o600)
  e.unlink();e.symlink_to(L.filename(1));refused(lambda:L.verify(copy,pin,a2));e.unlink();e.write_bytes(raw);e.chmod(0o600)
  hard=t/'hard.json';os.link(e,hard);refused(lambda:L.verify(copy,pin,a2));hard.unlink()
  extra=copy/'extra.json';extra.touch(mode=0o600);refused(lambda:L.verify(copy,pin,a2));extra.unlink()
  e.write_bytes((copy/L.filename(1)).read_bytes());refused(lambda:L.verify(copy,pin,a2));e.write_bytes(raw)
  p=copy/'policy.json';pr=p.read_bytes();d=json.loads(pr);d['payload']['reviewer_public']=L.public(xp);p.write_bytes(L.line(d));refused(lambda:L.verify(copy,pin,a2));p.write_bytes(pr)
  ok('altered review, signature, policy, reordered sequence, extra file, mode, symlink and hardlink rejected')
  e.unlink();refused(lambda:L.verify(copy,pin,a2))
  assert L.verify(copy,pin,a1)['sequence']==1
  ok('latest external checkpoint detects truncation; paired stale checkpoint counterexample explicitly retained')
  anchorbad=t/'anchorbad.json';d=json.loads(a2.read_bytes());d['payload']['head_sha256']='0'*64;L.write_path(anchorbad,L.line(d));refused(lambda:L.verify(ledger,pin,anchorbad))
  d=json.loads(a2.read_bytes());refused(lambda:L.verify_signed('review',d,L.public(op)))
  fd=B.privdir(ledger)
  try:
   fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);refused(lambda:L.verify(ledger,pin,a2))
  finally:os.close(fd)
  ok('forged checkpoint, signature domain substitution and competing writer lock rejected')
  p=sp.run([sys.executable,'-B',str(B.ROOT/'r28bk/review_ledger.py'),'verify',str(ledger),'--owner-pin',pin,'--checkpoint',str(a2),'--require-acceptance'],capture_output=True,timeout=30)
  assert p.returncode==3 and not p.stderr and json.loads(p.stdout)['gate_promoted'] is False
  p=sp.run([sys.executable,'-B',str(B.ROOT/'r28bk/review_ledger.py'),'verify',str(ledger),'--owner-pin','0'*64,'--checkpoint',str(a2)],capture_output=True,timeout=30)
  assert p.returncode==1 and not p.stdout and pin.encode() not in p.stderr
  ok('CLI valid strict acceptance exits three; wrong trust pin fails closed without private material')
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
