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
 rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 B.setup_loopback()
 secret=bytes(range(16));jail=exe.parent
 # Non-secret deterministic test cookie exact framing on the real socket.
 auth=bytes.fromhex('6c000b000000120010000000')+b'MIT-MAGIC-COOKIE-1'+b'\0\0'+secret
 # Path framing and connection-failure precedence require no successful Unix socket.
 for label,arg,inp,code in [
  ('empty selector','',secret,1),('relative selector','relative',secret,1),
  ('108-byte selector','/'+'a'*107,secret,1),('nonexistent path','/pz-nonexistent',secret,3),
  ('invalid short cookie before path attempt','/pz-nonexistent',b'x'*15,1),
  ('invalid long cookie before path attempt','/pz-nonexistent',b'x'*17,1),
  ('maximum 107-byte nonexistent path','/'+'s'*106,secret,3)]:
  p=launch(exe,arg,inp);finish(p,code);ok('native '+label)
 # Frozen v4 performed socket/connect before cookie framing. v5 deliberately changes precedence.
 p=launch(jail/'v4.elf','/pz-nonexistent',b'x'*15);finish(p,3);ok('frozen v4 prior connection-before-cookie precedence reproduced')
 with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as listener:
  listener.bind(('127.0.0.1',0));listener.listen(1)
  p=launch(exe,'fd',secret,listener.fileno());finish(p,3);no_activity(listener);ok('borrowed IPv4 listening socket refused before write')
 file=jail/'sentinel';file.write_bytes(b'unchanged')
 with file.open('r+b') as f:
  p=launch(exe,'fd',secret,f.fileno());finish(p,3);assert file.read_bytes()==b'unchanged';ok('borrowed regular file rejected without mutation')
 file.unlink()
 rd,wr=os.pipe()
 try:
  p=launch(exe,'fd',secret,wr);finish(p,3);no_activity(rd);ok('borrowed pipe rejected without bytes')
 finally:os.close(rd);os.close(wr)
 with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as a:
  p=launch(exe,'fd',secret,a.fileno());finish(p,3);ok('borrowed unconnected stream refused')
 a,b=socket.socketpair();b.close()
 with a:
  # A closed peer still yields a connected socket; send failure is exit 3.
  p=launch(exe,'fd',secret,a.fileno());finish(p,3);ok('borrowed disconnected peer write failure exit 3')
 a,b=socket.socketpair()
 with a,b:
  a.setblocking(False);before=fcntl.fcntl(a,fcntl.F_GETFL)
  p=launch(exe,'fd',secret,a.fileno());finish(p,3);assert fcntl.fcntl(a,fcntl.F_GETFL)==before;no_activity(b);ok('borrowed nonblocking stream refused without mutation or bytes')
  a.setblocking(True);flags=fcntl.fcntl(a,fcntl.F_GETFL)
  p=launch(exe,'fd',secret,a.fileno());b.settimeout(4);assert P.take(b,48)==auth;b.shutdown(socket.SHUT_WR);finish(p,3);assert fcntl.fcntl(a,fcntl.F_GETFL)==flags;ok('borrowed connected blocking Unix exact frame and flags unchanged')
 # Connected datagram pair, prove no actual bytes to peer.
 a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_DGRAM)
 with a,b:
  p=launch(exe,'fd',secret,a.fileno());finish(p,3);no_activity(b);ok('connected datagram peer receives no bytes')
 for family,host,label in [(socket.AF_INET,'127.0.0.1','IPv4'),(socket.AF_INET6,'::1','IPv6')]:
  with socket.socket(family,socket.SOCK_STREAM) as listener:
   listener.bind((host,0));listener.listen(1)
   with socket.socket(family,socket.SOCK_STREAM) as a:
    a.connect(listener.getsockname())
    with listener.accept()[0] as b:
     p=launch(exe,'fd',secret,a.fileno());b.settimeout(4);assert P.take(b,48)==auth;b.shutdown(socket.SHUT_WR);finish(p,3);ok('borrowed connected blocking '+label+' exact auth frame')
 # fd3 nonexistent: ensure no output, normal exit. stdin validation still first.
 p=launch(exe,'fd',secret);finish(p,3);ok('missing borrowed descriptor refused')
 Path(report).write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*map(lambda s:Path(s).resolve(),sys.argv[1:]))
