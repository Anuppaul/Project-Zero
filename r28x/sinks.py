"""Actual loopback TCP and filesystem FIFO stdout; synthetic display peer only."""
import importlib.util,os,socket,sys,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen_export',R.parent/'r28w/export_test.py')
E=importlib.util.module_from_spec(spec);spec.loader.exec_module(E)
from workflow import B
def connected(exe,rd,wr,nonblock):
 os.set_blocking(wr,not nonblock);before=E.flags(wr);p,a=E.D.launch(exe,stdout=wr)
 try:
  E.D.setup(a);assert not E.ready(rd)
  E.action(a,435,94,b'Export writes');assert not E.ready(rd)
  E.action(a);assert E.exact(rd,21)==E.ROW and not E.ready(rd)
  E.action(a,80,302,b'Export writes');E.action(a);assert E.exact(rd,21)==E.ZERO and not E.ready(rd)
  E.D.wm(a);E.D.finish(p,0);assert E.flags(wr)==before
 finally:
  if p.poll() is None:p.kill();p.wait()
  a.close()
def refused(exe,fd):
 before=E.flags(fd);p,a=E.D.launch(exe,stdout=fd)
 try:
  E.D.setup(a);E.action(a,status=b'Export failed.');E.action(a,435,94,b'Export writes');E.D.wm(a);E.D.finish(p,0);assert E.flags(fd)==before
 finally:
  if p.poll() is None:p.kill();p.wait()
  a.close()
def main(exe,report):
 rows=[]
 def ok(n):rows.append(n);print(n,flush=True)
 B.setup_loopback()
 for family,host,name in [(socket.AF_INET,'127.0.0.1','IPv4'),(socket.AF_INET6,'::1','IPv6')]:
  with socket.socket(family,socket.SOCK_STREAM) as listener:
   listener.bind((host,0));listener.listen(1)
   refused(exe,listener.fileno());assert not E.ready(listener.fileno());ok(name+' listening sink rejected before transfer')
   with socket.socket(family,socket.SOCK_STREAM) as unconnected:
    refused(exe,unconnected.fileno());ok(name+' unconnected sink rejected')
   for nonblock in (False,True):
    with socket.socket(family,socket.SOCK_STREAM) as out:
     out.connect(listener.getsockname())
     with listener.accept()[0] as peer:
      connected(exe,peer.fileno(),out.fileno(),nonblock);ok(name+(' nonblocking' if nonblock else ' blocking')+' connected sink exact rows and flags')
   with socket.socket(family,socket.SOCK_STREAM) as out:
    out.connect(listener.getsockname())
    with listener.accept()[0] as peer:
     out.shutdown(socket.SHUT_WR);refused(exe,out.fileno());assert peer.recv(1)==b'';ok(name+' shutdown write sink refused without row')
 with tempfile.TemporaryDirectory() as t:
  path=Path(t)/'export.fifo';os.mkfifo(path,0o600)
  for nonblock in (False,True):
   rd=os.open(path,os.O_RDONLY|os.O_NONBLOCK);wr=os.open(path,os.O_WRONLY|os.O_NONBLOCK)
   try:connected(exe,rd,wr,nonblock);ok('named FIFO '+('nonblocking' if nonblock else 'blocking')+' sink exact rows and flags')
   finally:os.close(rd);os.close(wr)
 Path(report).write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
