import socket,subprocess as sp,pathlib,time
R=pathlib.Path(__file__).resolve().parent
def pair(root,mode):
 a,b=socket.socketpair()
 with a,b:
  x=sp.Popen([root/'writer',str(a.fileno())]+([mode] if mode else []),pass_fds=[a.fileno()]);y=sp.Popen([root/'reader',str(b.fileno())]+([mode] if mode else []),pass_fds=[b.fileno()])
  a.close();b.close()
  try:assert x.wait(timeout=3)==y.wait(timeout=3)==0
  finally:
   for p in (x,y):
    if p.poll() is None:p.kill();p.wait()
if __name__=='__main__':
 for mode in ('b','f',''):
  for _ in range(20):pair(R,mode)
  for role in ('reader','writer'):
   a,b=socket.socketpair()
   with a,b:
    p=sp.Popen([R/role,str(a.fileno())]+([mode] if mode else []),pass_fds=[a.fileno()]);a.close()
    if role=='writer':assert b.recv(4)==b'PZ22'
    b.sendall(b'BAD!');b.shutdown(socket.SHUT_WR);assert p.wait(timeout=3)==1
  a,b=socket.socketpair()
  with a,b:
   t=time.monotonic();p=sp.Popen([R/'reader',str(a.fileno())]+([mode] if mode else []),pass_fds=[a.fileno()]);a.close()
   assert p.wait(timeout=3)==1;elapsed=time.monotonic()-t;assert .9<=elapsed<1.6,elapsed
  print(mode or 'auto','20 successful pairs, 2 malformed counterparts, deadline',round(elapsed,6),'s')
 for args in ([],['2'],['3','x'],['3','bb'],['3','b','x']):
  assert sp.run([R/'reader',*args],timeout=3).returncode==1
 print('5 malformed invocation rejections')
