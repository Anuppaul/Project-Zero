"""Deterministic real Linux transport/admission tests; synthetic peer is not Xorg."""
import fcntl,importlib.util,os,select,socket,subprocess as sp,sys,time
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen_peer',R.parent/'r28t/peer_test.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
spec=importlib.util.spec_from_file_location('frozen_xorg',R.parent/'r24d/gui_test.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
def launch(exe,arg,cookie=None,fd=None):
 args=['chroot',str(exe.parent),'/'+exe.name,arg]
 if fd is None:p=sp.Popen(args,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,close_fds=True)
 else:
  try:keep=os.dup(3)
  except OSError:keep=None
  os.dup2(fd,3)
  try:p=sp.Popen(args,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(3,))
  finally:
   if keep is not None:os.dup2(keep,3);os.close(keep)
   elif fd!=3:os.close(3)
 if cookie is not None:
  try:p.stdin.write(cookie);p.stdin.close()
  except BrokenPipeError:
   # Early native argument/connect refusal can exit before pipe flush;
   # finish() still checks exact status/output, valid peer cases require a frame.
   try:p.stdin.close()
   except BrokenPipeError:pass
  p.stdin=None
 return p
def finish(p,code):
 try:assert p.wait(timeout=5)==code and not p.stdout.read() and not p.stderr.read(),('unexpected code',p.returncode,code)
 finally:
  if p.poll() is None:p.kill();p.wait()
def no_activity(obj):assert not select.select([obj],[],[],.10)[0]
def main(exe,report):
 try:
  probe=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);probe.close()
 except PermissionError as e:
  report.write_text(f'BLOCKED: AF_UNIX socket creation errno {e.errno}\n')
  print(report.read_text(),end='',flush=True);return 3
 rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 secret=bytes(range(16));jail=exe.parent
 auth=bytes.fromhex('6c000b000000120010000000')+b'MIT-MAGIC-COOKIE-1'+b'\0\0'+secret
 path=jail/'ptest.sock'
 with socket.socket(socket.AF_UNIX) as listener:
  cwd=os.getcwd()
  try:
   os.chdir(jail);listener.bind(path.name)
  finally:os.chdir(cwd)
  listener.listen(8);listener.settimeout(4)
  try:
   for label,cookie in [('short',b'x'*15),('oversized',b'x'*17)]:
    p=launch(exe,'/ptest.sock',cookie);finish(p,1);no_activity(listener);ok('invalid '+label+' cookie makes no connection')
   p=launch(exe,'/ptest.sock')
   try:
    p.stdin.write(secret);p.stdin.flush();no_activity(listener);assert p.poll() is None;ok('exact cookie without EOF does not connect')
    p.stdin.close();p.stdin=None
    a,_=listener.accept()
    with a:
     a.settimeout(4);assert P.take(a,48)==auth
    finish(p,3);ok('EOF admits actual Unix connection and exact MIT cookie frame')
   finally:
    if p.poll() is None:p.kill();p.wait()
   p=launch(exe,'/ptest.sock',b'')
   with listener.accept()[0] as a:
    a.settimeout(4);assert P.take(a,12)==bytes.fromhex('6c000b000000000000000000')
   finish(p,3);ok('empty cookie sends exact no-auth header to synthetic local peer')
   # Borrowed listening socket must not accept or write.
   p=launch(exe,'fd',secret,listener.fileno());finish(p,3);no_activity(listener);ok('borrowed listening Unix socket rejected before write')
  finally:pass
 # Closed listener leaves filesystem socket; connect must refuse.
 p=launch(exe,'/ptest.sock',secret);finish(p,3);ok('stale Unix socket inode refused')
 path.unlink()
 # Real socket pathname exactly 107 bytes, not only a symlink alias.
 name='s'*106;cwd=os.getcwd()
 with socket.socket(socket.AF_UNIX) as listener:
  try:
   os.chdir(jail);listener.bind(name)
  finally:os.chdir(cwd)
  listener.listen(1);listener.settimeout(4)
  p=launch(exe,'/'+name,secret)
  with listener.accept()[0] as a:
   a.settimeout(4);assert P.take(a,48)==auth
  finish(p,3);ok('actual 107-byte Unix listener pathname and exact auth frame')
  p=launch(exe,'/'+name+'x',secret);finish(p,1);no_activity(listener);ok('108-byte pathname refused before connection')
 (jail/name).unlink()
 report.write_text('\n'.join(rows)+'\n')
 return 0
if __name__=='__main__':raise SystemExit(main(*map(lambda s:Path(s).resolve(),sys.argv[1:])))
