"""Real broker process creates control socket; harness retains duplicate peer after death."""
import array,csv,os,pathlib,signal,socket,tempfile,time
import test as x
from lifecycle import stopped
R=pathlib.Path(__file__).resolve().parent
rows=[]
def sendfds(s,fds,marker=b'C'):
 s.sendmsg([marker],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',fds))])
def recvfds(s,n):
 msg,anc,flags,_=s.recvmsg(1,socket.CMSG_SPACE(n*4))
 assert msg==b'C' and not flags & (socket.MSG_TRUNC|socket.MSG_CTRUNC)
 vals=[]
 for level,typ,data in anc:
  assert (level,typ)==(socket.SOL_SOCKET,socket.SCM_RIGHTS)
  a=array.array('i');a.frombytes(data);vals.extend(a)
 assert len(vals)==n
 return vals
class Relay(x.Handoff):
 def __init__(self):
  parent,child=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
  pid=os.fork()
  if pid==0:
   try:
    parent.close();a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
    sendfds(child,[a.fileno(),b.fileno()]);a.close()
    while True:
     # Relay one transaction descriptor on the peer endpoint created by this broker.
     f=recvfds(child,1)[0]
     try:sendfds(b,[f]);child.send(b'K')
     finally:os.close(f)
   except BaseException:os._exit(1)
  child.close();self.pid=pid;self.setup=parent;parent.settimeout(3)
  a,b=recvfds(parent,2);self.s=socket.socket(fileno=a);self.b=socket.socket(fileno=b)
 def send(self,fds,marker=b'C'):
  assert len(fds)==1 and marker==b'C'
  sendfds(self.setup,fds);assert self.setup.recv(1)==b'K'
 def launch(self,fd):
  p=x.start(self,fd,broker=(self.pid,os.geteuid(),os.getegid()))
  self.s.close() # Native process is sole receiving endpoint holder.
  return p
 def kill(self):
  if self.pid is not None:
   os.kill(self.pid,signal.SIGKILL);_,st=os.waitpid(self.pid,0)
   x.ck(os.WIFSIGNALED(st) and os.WTERMSIG(st)==signal.SIGKILL,'actual pinned broker killed')
   self.pid=None
 def close(self):
  self.kill();self.setup.close();self.s.close();self.b.close()
def exact(d):
 return {p.name:p.read_bytes() for p in d.iterdir()}
def finish_revoked(p,started,scenario):
 rc=p.wait(timeout=2);elapsed=time.monotonic()-started
 x.ck((rc,p.stdout.read(),p.stderr.read())==(0,b'',b''),'clean lifetime revocation')
 x.ck(elapsed<2,'prompt revocation')
 rows.append((scenario,elapsed))
def no_response(s):
 x.ck(x.recv(s)==b'','closed without signed reply')
def suite():
 with tempfile.TemporaryDirectory() as tmp:
  d,fd=x.root(pathlib.Path(tmp),'authority')
  try:
   # Startup with already-dead original peer: both control endpoints are retained.
   relay=Relay()
   try:
    dead=relay.pid;relay.kill()
    p=x.start(relay,fd,broker=(dead,os.geteuid(),os.getegid()))
    x.finish(p,code=4,sig=0);x.ck(exact(d)=={},'dead broker startup closed before mutation')
   finally:relay.close()
   # Establish committed state via independent broker, then death while idle.
   relay=Relay()
   try:
    p=relay.launch(fd)
    x.transact(relay,op='a',ticket=x.A[0][0],record=x.T[0]);x.idle(p)
    before=exact(d);start=time.monotonic();relay.kill();finish_revoked(p,start,'idle')
    x.ck(relay.b.fileno()>=0,'foreign holder retains peer endpoint')
    a,b=socket.socketpair()
    try:
     try:sendfds(relay.b,[a.fileno()]);raise AssertionError('dead service accepted holder packet')
     except (BrokenPipeError,ConnectionResetError):x.ck(True,'holder cannot submit after revocation')
    finally:a.close();b.close()
    x.ck(exact(d)==before,'idle death preserved state')
   finally:relay.close()
   # Worker waiting for EOF, and worker stopped; active supervisor revokes.
   for mode in ('active-blocked','active-stopped'):
    relay=Relay()
    try:
     p=relay.launch(fd)
     x.valid(relay,0,bytes(32),x.T[0]);x.idle(p)
     with relay.connect() as s:
      s.sendall(x.A[0][1]+bytes(32)) # no EOF so no commit
      k=x.wait_child(p)
      if mode=='active-stopped':os.kill(k,signal.SIGSTOP);stopped(k)
      start=time.monotonic();relay.kill();finish_revoked(p,start,mode)
      no_response(s);x.ck(not pathlib.Path(f'/proc/{k}').exists(),'worker reaped by parent')
      x.ck(exact(d)==before,'incomplete transaction preserved state')
    finally:relay.close()
   # Queue a fully valid advance while parent stopped; broker dies before admission.
   relay=Relay()
   try:
    p=relay.launch(fd);x.valid(relay,0,bytes(32),x.T[0]);x.idle(p)
    os.kill(p.pid,signal.SIGSTOP);stopped(p.pid)
    with relay.connect() as s:
     s.sendall(x.A[0][1]+bytes(32));s.shutdown(socket.SHUT_WR)
     relay.kill()
     start=time.monotonic();os.kill(p.pid,signal.SIGCONT);finish_revoked(p,start,'queued-dead-before-admission')
     no_response(s);x.ck(exact(d)==before,'queued signed advance never admitted')
   finally:
    if p.poll() is None:os.kill(p.pid,signal.SIGCONT);x.finish(p)
    relay.close()
   # Worker independently observes broker death while the supervisor cannot run.
   relay=Relay()
   try:
    p=relay.launch(fd);x.valid(relay,0,bytes(32),x.T[0]);x.idle(p)
    with relay.connect() as s:
     s.sendall(x.A[0][1]+bytes(32));k=x.wait_child(p)
     os.kill(p.pid,signal.SIGSTOP);stopped(p.pid)
     relay.kill();start=time.monotonic();s.shutdown(socket.SHUT_WR);no_response(s)
     elapsed=time.monotonic()-start;rows.append(('worker-independent-check',elapsed))
     x.ck(elapsed<2,'worker independently detected death before lock')
     x.ck(exact(d)==before,'worker did not mutate')
     start=time.monotonic();os.kill(p.pid,signal.SIGCONT);finish_revoked(p,start,'resume-after-worker-exit')
     x.ck(not pathlib.Path(f'/proc/{k}').exists(),'worker reaped')
   finally:
    if p.poll() is None:os.kill(p.pid,signal.SIGCONT);x.finish(p)
    relay.close()
   # New independent broker recovery.
   relay=Relay()
   try:
    p=relay.launch(fd);x.valid(relay,0,bytes(32),x.T[0])
    x.transact(relay,op='a',ticket=x.A[0][1],record=x.T[1]);x.ck(exact(d)=={'active.pkg':x.A[0][1]},'new broker next signed advance')
    x.finish(p)
   finally:relay.close()
  finally:os.close(fd)
 with (R/'run/broker-lifetime.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['scenario','elapsed_s']);w.writerows(rows)
 print('TOTAL',x.checks,'broker-lifetime assertions')
if __name__=='__main__':suite()
