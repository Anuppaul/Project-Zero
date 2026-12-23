"""Native broker endpoint pin and per-message credential checks with live foreign PID."""
import array,os,pathlib,socket,tempfile,signal,struct,time,subprocess as sp
import test as x
P,U,G=os.getpid(),os.geteuid(),os.getegid()
def foreign_send(path,fds,marker=b'C'):
 pid=os.fork()
 if pid==0:
  try:path.send(fds,marker)
  except BaseException:os._exit(1)
  os._exit(0)
 _,status=os.waitpid(pid,0)
 x.ck(os.WIFEXITED(status) and os.WEXITSTATUS(status)==0,'different live PID sent to inherited broker endpoint')
 return pid
def denial(b,wire):
 try:b.sendall(wire);b.shutdown(socket.SHUT_WR)
 except (BrokenPipeError,ConnectionResetError):pass
 x.ck(x.recv(b)==b'','unauthorized descriptor closed without response')
def smoke(path):
 x.valid(path,0,bytes(32),x.T[0])
def suite():
 with tempfile.TemporaryDirectory() as tmp:
  d,fd=x.root(pathlib.Path(tmp),'authority')
  path=x.Handoff(passcred=False)
  try:
   for bad in ((P+1,U,G),(P,(U+1)%4294967295,G),(P,U,(G+1)%4294967295)):
    p=x.start(path,fd,broker=bad)
    x.finish(p,code=4,sig=0)
    x.ck(list(d.iterdir())==[],'startup mismatch left root unchanged')
   for bad in ((0,U,G),(-1,U,G),(2147483648,U,G),('x',U,G),(P,-1,G),(P,4294967295,G),(P,U,-1),(P,U,4294967295),(P,'',G),(P,U,'')):
    p=x.start(path,fd,broker=bad);x.finish(p,code=1,sig=0)
   # Mandatory broker fields, no permissive legacy form.
   for args in ([],[P],[P,U],[P,U,G,0]):
    p=sp.run([x.R/'authority-handoff',str(path.fileno()),str(fd),'a',str(U),str(U),*map(str,args)],input=x.v.SERVER_SK,pass_fds=(path.fileno(),fd),capture_output=True,timeout=5)
    x.ck((p.returncode,p.stdout,p.stderr)==(1,b'',b''),'required exact argument count')
   x.ck(path.s.getsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED)==0,'receiver initially has no passcred')
   p=x.start(path,fd)
   try:
    end=time.monotonic()+2
    while not path.s.getsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED) and p.poll() is None and time.monotonic()<end:time.sleep(.002)
    x.ck(path.s.getsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED)==1,'native enables credential delivery')
    x.transact(path,op='a',ticket=x.A[0][0],record=x.T[0]);x.idle(p)
    before=(d/'active.pkg').read_bytes()
    for i in range(24):
     a,b=socket.socketpair()
     foreign=foreign_send(path,[a.fileno()]);x.ck(foreign!=P,'sender PID differs')
     a.close()
     with b:denial(b,(x.A[0][1]+i.to_bytes(32,'little')) if i%2 else x.v.query(0,i.to_bytes(32,'little')))
     x.ck((d/'active.pkg').read_bytes()==before and sorted(q.name for q in d.iterdir())==['active.pkg'],'foreign sender cannot update or stage')
     smoke(path);x.idle(p)
    # Valid sender with empty/no descriptor messages: no service termination.
    for marker in (b'',b'C',b'X',b'CC'):
     path.send([],marker);smoke(path);x.idle(p)
    foreign_send(path,[],b'');smoke(path);x.idle(p)
    # Foreign sender with surplus descriptors; all installed copies closed.
    for count in (2,3,8):
     pairs=[socket.socketpair() for _ in range(count)]
     foreign_send(path,[a.fileno() for a,b in pairs])
     for a,b in pairs:
      a.close()
      with b:x.ck(x.recv(b)==b'','foreign surplus descriptor closed')
     smoke(path);x.idle(p)
    # Zero length packet with rights is not EOF; reject and remain available.
    a,b=socket.socketpair();path.send([a.fileno()],b'');a.close()
    with b:x.ck(x.recv(b)==b'','zero-byte descriptor packet denied')
    smoke(path);x.idle(p)
    # Correct explicit credential message is kernel validated and accepted.
    a,b=socket.socketpair()
    path.b.sendmsg([b'C'],[(socket.SOL_SOCKET,socket.SCM_CREDENTIALS,struct.pack('3i',P,U,G)),(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[a.fileno()]))]);a.close()
    with b:
     b.sendall(x.v.query(0,bytes(32)));b.shutdown(socket.SHUT_WR)
     x.ck(x.recv(b)==x.v.response(0,bytes(32),0,x.T[0]),'pinned explicit credential message succeeds')
    x.idle(p);x.transact(path,op='a',ticket=x.A[0][1],record=x.T[1]);x.idle(p)
    x.ck((d/'active.pkg').read_bytes()==x.A[0][1],'correct broker still advances')
   finally:x.finish(p)
  finally:path.close();os.close(fd)
 print('TOTAL',x.checks,'broker-policy assertions')
if __name__=='__main__':suite()
