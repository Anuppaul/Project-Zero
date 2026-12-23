import socket,subprocess as sp,pathlib
R=pathlib.Path(__file__).resolve().parent
for _ in range(20):
 a,b=socket.socketpair()
 with a,b:
  x=sp.Popen([R/'writer',str(a.fileno())],pass_fds=[a.fileno()]);y=sp.Popen([R/'reader',str(b.fileno())],pass_fds=[b.fileno()])
  a.close();b.close()
  assert x.wait(timeout=3)==y.wait(timeout=3)==0
for role in ('reader','writer'):
 a,b=socket.socketpair()
 with a,b:
  p=sp.Popen([R/role,str(a.fileno())],pass_fds=[a.fileno()]);a.close()
  if role=='writer':assert b.recv(4)==b'PZ22'
  b.sendall(b'BAD!');b.shutdown(socket.SHUT_WR)
  assert p.wait(timeout=3)==1
print('20 independent native consumer pairs and 2 malformed counterpart cases passed')
