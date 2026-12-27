"""External owner bridge and candidate-intake qualification; no physical witness."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,socket,fcntl,subprocess as sp,tempfile,pathlib,importlib.util,shutil,json,stat
from pathlib import Path
import owner_session as O
ROOT=O.ROOT
spec=importlib.util.spec_from_file_location('bi_test',ROOT/'r28bi/test.py')
BI=importlib.util.module_from_spec(spec);spec.loader.exec_module(BI)
H,P=BI.H,BI.P
B,G=H.T.B,H.T.G
def refused(f):
 try:f()
 except (ValueError,OSError,TypeError,KeyError,sp.SubprocessError):return
 raise AssertionError('unexpected admission')
def child(sock,ds,mode):
 # Prove parent-side descriptor bridge restores every borrowed target.
 sources=[fcntl.fcntl(f,fcntl.F_DUPFD_CLOEXEC,50) for f in (sock,*ds)]
 for i in range(3,11):
  f=os.open('/dev/null',os.O_RDONLY)
  if f!=i:os.dup2(f,i,inheritable=bool(i%2));os.close(f)
  else:os.set_inheritable(i,bool(i%2))
 before=[(os.fstat(i),os.get_inheritable(i)) for i in range(3,11)]
 with O.pinned(O.PINS) as images,socket.socket(fileno=sources[0]) as s:
  code,out=O.run_session(images,sources[1:],s,mode,bytes.fromhex(os.environ['PZ_TEST_COOKIE']),30)
  assert code==0
  assert before==[(os.fstat(i),os.get_inheritable(i)) for i in range(3,11)]
  sys.stdout.buffer.write(out)
 for f in sources[1:]:os.close(f)
def main(report):
 B.setup_loopback();rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 a=b'a'*32;b=b'B'*32
 one=b'host/unix:0 MIT-MAGIC-COOKIE-1 '+a
 two=b'host:0\tMIT-MAGIC-COOKIE-1\t'+a.upper()+b'  '
 assert O.cookie_from_output(one+b'\n'+two+b'\n','0')==bytes.fromhex(a.decode())
 ok('duplicate xauth records and mixed hex case normalize to one authorized cookie')
 for raw in (b'',one+b'\nhost:0 MIT-MAGIC-COOKIE-1 '+b,one[:-1],one+b' extra',one.replace(b':0',b':1'),one+b'\n'+b'X'*65536,one.replace(b'MIT-MAGIC-COOKIE-1',b'XDM-AUTHORIZATION-1')):
  refused(lambda raw=raw:O.cookie_from_output(raw,'0'))
 for val in ('localhost:0','127.0.0.1:0','unix:0',':-1',':000',':1000',''):
  refused(lambda val=val:O.display_number(val))
 assert O.display_number(':0.1')=='0' and O.display_number(':123')=='123'
 ok('distinct cookies, invalid or unrelated records, remote and malformed display refused')
 with tempfile.TemporaryDirectory() as tmp:
  t=Path(tmp);t.chmod(0o700)
  # Actual xauth reads only an explicitly created test-only authority.
  xa=t/'auth-records';xa.touch(mode=0o600)
  old=os.environ.get('XAUTHORITY')
  try:
   sp.run(['xauth','-f',str(xa),'add',':9','MIT-MAGIC-COOKIE-1',a.decode()],check=True,capture_output=True)
   os.environ['XAUTHORITY']=str(xa)
   assert O.cookie_from_output(O.xauth_output(':9'),'9')==bytes.fromhex(a.decode())
  finally:
   if old is None:os.environ.pop('XAUTHORITY',None)
   else:os.environ['XAUTHORITY']=old
  ok('actual xauth query against generated test authority; stdout never exposed')
  with O.pinned(O.PINS) as images:
   for k,f in images.items():
    assert fcntl.fcntl(f,1034)==15 and fcntl.fcntl(f,fcntl.F_GETFL)&os.O_ACCMODE==os.O_RDONLY
    assert O.digest(os.pread(f,O.PINS[k][1]+1,0))==O.PINS[k][2]
   assert O.native(images['bundle'],[],{},b'bad')==(1,b'')
  ok('eight reviewed native images exact read-only sealed bytes and actual sealed execution')
  c=O.challenge();q=t/'blocked';r=O.collect(c,q,False,False)
  assert r['status']=='BLOCKED' and not r['physical_witness'] and not (q/'manifest.json').exists()
  refused(lambda:O.collect(c,q,False,False));refused(lambda:O.verify(c,q))
  ok('missing owner authorization and physical witness blocked; no reuse or manifest')
  # Actual private Xorg with generated lab-only cookie. This is NOT physical
  # acceptance; candidate assertion is synthetic, confined to temp test files.
  cookie=os.urandom(16);num=next(i for i in range(97,200) if not Path(f'/tmp/.X{i}-lock').exists());port=6000+num
  auth=t/'xorg-auth';auth.write_bytes(B.auth_record(cookie,num));auth.chmod(0o600)
  os.environ.update(DISPLAY=f'127.0.0.1:{num}',XAUTHORITY=str(auth),PZ_TEST_COOKIE=cookie.hex())
  path=t/'candidate';path.mkdir(mode=0o700);root=O.privdir(path)
  for v in O.DIRS:os.mkdir(v,0o700,dir_fd=root)
  children=[];d=None
  with (t/'server.out').open('wb') as log:
   server=sp.Popen(['Xorg',f':{num}','-config',str(B.R/'xorg.conf'),'-noreset','-nolisten','unix','-nolisten','local','-listen','tcp','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=log,stderr=log)
   try:
    def ready():
     if server.poll() is not None:raise AssertionError((t/'server.out').read_text())
     try:socket.create_connection(('127.0.0.1',port),timeout=.2).close();return True
     except OSError:return False
    B.wait(ready);d=G.Display();d.press(0xffc9)
    with O.packet_dirs(root) as ds:
     for mode in O.MODES:
      with socket.create_connection(('127.0.0.1',port),timeout=3) as sock:
       sock.setblocking(True)
       p=sp.Popen([sys.executable,'-B',__file__,'child',str(sock.fileno()),*(str(x) for x in ds),mode],pass_fds=(sock.fileno(),*ds),stdout=sp.PIPE,stderr=sp.PIPE)
      children.append(p);w=B.wait(lambda:d.windows()[0] if d.windows() else None);d.focus(w);d.ring(w,0)
      d.click_canvas(w,435,94);d.ring(w,1);d.click_canvas(w,255,302);d.ring(w,7)
      d.resize(w,740,520);d.ring(w,7)
      d.click_canvas(w,435,154);d.ring(w,3);d.press(0xff0d,0xffe1)
      d.click_canvas(w,435,214);d.ring(w,5);d.click_canvas(w,255,302);d.ring(w,7)
      d.click_canvas(w,80,302);d.ring(w,6);d.click_canvas(w,255,302);d.ring(w,7)
      if mode=='summary':d.click_canvas(w,430,302)
      else:d.press(0xff1b)
      out,err=p.communicate(timeout=20);assert p.returncode==0 and not err,(p.returncode,out,err)
      O.put(root,mode+'.json',out)
      B.wait(lambda:not d.windows())
      ok('actual private Xorg '+mode+' owner bridge exact GUI session, descriptor restoration')
     # Synthetic assertion ONLY to exercise candidate schema, never exported.
     dc=dict(schema=O.SCHEMA,challenge=c,status='SELF_ATTESTED_SESSION_PASS',preflight=O.TARGET,physical_witness=True,accessibility='NOT_CERTIFIED',session_sha256=O.PINS['session'][2])
     O.put(root,'desktop.json',O.line(dc))
     files,stats=O.packet_files(root,ds)
     with O.pinned(('bundle','plan','first','second')) as images:O.packet_semantics(c,files,stats,images,ds)
     O.put(root,'manifest.json',O.line(O.manifest_value(c,files)))
    r=O.verify(c,path);assert r['integrity']=='VERIFIED' and r['native_origin_recheck'] and not r['authenticated'] and not r['gate_promoted']
    ok('original packet live native plan and both stored inspectors independently recheck exact evidence')
    # Copy to new private directory: portable semantics can pass, origin
    # identities cannot be fabricated by copying bytes.
    copy=t/'copy';shutil.copytree(path,copy,copy_function=shutil.copy2)
    r=O.verify(c,copy,True);assert not r['native_origin_recheck'] and not r['gate_promoted']
    refused(lambda:O.verify(c,copy))
    ok('portable content verification distinguished from original inode-bound recheck')
    cf=t/'challenge.json';f=O.privdir(t)
    try:O.put(f,cf.name,O.line(c))
    finally:os.close(f)
    z=sp.run([sys.executable,'-B',str(ROOT/'r28bj/owner_session.py'),'verify',str(cf),str(copy),'--portable','--require-acceptance'],capture_output=True,timeout=20)
    assert z.returncode==3 and not z.stderr and json.loads(z.stdout)['gate_promoted'] is False
    refused(lambda:O.verify(O.challenge(),copy,True))
    ok('reviewer challenge mismatch refused; strict gate intentionally remains exit three')
    # Mutation, extra entries, symlinks, modes, rehashed forged statuses
    # and independent cross-layer semantic inconsistency.
    def repair_manifest():
     fd=O.privdir(copy)
     try:
      with O.packet_dirs(fd) as ds:
       f,_=O.packet_files(fd,ds);(copy/'manifest.json').write_bytes(O.line(O.manifest_value(c,f)))
     finally:os.close(fd)
    target=copy/'summary.json';original=target.read_bytes()
    target.write_bytes(original+b' ');refused(lambda:O.verify(c,copy,True));target.write_bytes(original)
    (copy/'unexpected').touch(mode=0o600);refused(lambda:O.verify(c,copy,True));(copy/'unexpected').unlink()
    target.chmod(0o644);refused(lambda:O.verify(c,copy,True));target.chmod(0o600)
    target.unlink();target.symlink_to('profile.json');refused(lambda:O.verify(c,copy,True));target.unlink();target.write_bytes(original);target.chmod(0o600)
    ok('corrupt bytes, extra roles, public mode and symlink rejected')
    target.write_bytes(original.replace(b'"publisher_exit":0',b'"publisher_exit":8'));repair_manifest();refused(lambda:O.verify(c,copy,True));target.write_bytes(original);repair_manifest()
    q=copy/'events'/'summary';b0=q.read_bytes();body=bytearray(b0[:-32]);body[96+20]^=1;q.write_bytes(bytes(body)+O.sha(body));repair_manifest();refused(lambda:O.verify(c,copy,True));q.write_bytes(b0);repair_manifest()
    q=copy/'authority'/'summary';b0=q.read_bytes();q.write_bytes(b0[:-1]+bytes([b0[-1]^1]));repair_manifest();refused(lambda:O.verify(c,copy,True));q.write_bytes(b0);repair_manifest()
    assert O.verify(c,copy,True)['integrity']=='VERIFIED'
    ok('rehashed non-success status, inner envelope mutation and journal mismatch refuse candidate')
   finally:
    os.close(root)
    if d is not None:
     try:d.close(d.d)
     except Exception:pass
    for p in children:
     if p.poll() is None:p.kill();p.wait()
    if server.poll() is None:server.terminate();server.wait(timeout=5)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':
 if sys.argv[1]=='child':child(int(sys.argv[2]),tuple(map(int,sys.argv[3:7])),sys.argv[7])
 else:main(Path(sys.argv[1]).resolve())
