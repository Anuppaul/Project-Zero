"""External test oracle; actual native UID checks and signed authority transitions."""
import pathlib,os,sys,struct,tempfile,subprocess as sp,socket,signal,time,fcntl
import regression as x
R=pathlib.Path(__file__).resolve().parent
v=x.v
U=os.getuid(); OTHER=(U+1)%4294967295
nonce=bytes(range(32))
def start(s,fd,dep,qu,au):
 p=sp.Popen([R/('authority-service' if x.MODE=='listener' else 'authority-handoff'),str(s.fileno()),str(fd),'ab'[dep],str(qu),str(au)],pass_fds=(s.fileno(),fd),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
 try:p.stdin.write(v.SERVER_SK);p.stdin.close()
 except BrokenPipeError:pass
 return p
def snapshot(d):
 return {p.name:(p.read_bytes(),p.stat().st_ino,p.stat().st_mode,p.stat().st_mtime_ns) for p in d.iterdir()}
def req(path,wire,expected):
 x.ck(x.request(path,wire)==expected,'response mismatch')
def deny(path,wire,d):
 before=snapshot(d);req(path,wire,b'');x.ck(snapshot(d)==before,'denied state mutation')
def query(dep,record=None):
 return v.response(dep,nonce,0 if record is not None else 2,record if record is not None else bytes(v.REC))
def adv(dep,rec):return v.advance(dep,rec)+nonce
def mutate(w,at):
 b=bytearray(w);b[at]^=1;return bytes(b)
def shut(p):
 x.finish(p)
def endpoint(t,tag):
 if x.MODE=='handoff':
  s=x.Handoff();return s,s
 path=t/(tag+'.sock');return x.make_listener(path),path
def close_endpoint(s,path):
 s.close()
 if x.MODE=='listener':path.unlink()
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp)
  for dep in (0,1):
   d,fd=x.root(t,'dep'+str(dep));r1=v.transition(1,0xffffffff,0);r2=v.transition(2,0,1);r3=v.transition(3,1,0)
   q=v.query(dep,nonce);a1,a2,a3=[adv(dep,r) for r in (r1,r2,r3)]
   s,path=endpoint(t,'endpoint'+str(dep))
   try:
    # Query role alone, no active record. A valid independent signature is insufficient.
    p=start(s,fd,dep,U,OTHER)
    try:
     req(path,q,query(dep));deny(path,a1,d);x.ck(not list(d.iterdir()),'empty directory remains empty')
     for wire in (a1[:-1],a1+b'x',mutate(a1,32),mutate(a1,v.TICKET-1),mutate(q,24),mutate(q,33),v.query(1-dep,nonce)):
      deny(path,wire,d)
     req(path,q,query(dep))
    finally:shut(p)
    # Advance role alone, cannot query but can submit a separately signed transition.
    p=start(s,fd,dep,OTHER,U)
    try:
     deny(path,q,d);deny(path,mutate(a1,v.TICKET-1),d)
     req(path,a1,v.response(dep,nonce,0,r1));x.ck((d/'active.pkg').read_bytes()==a1[:-32],'exact active 1')
     deny(path,q,d)
     before=snapshot(d);req(path,a1,v.response(dep,nonce,1,r1));x.ck(snapshot(d)==before,'stale ticket no mutation')
     for wire in (mutate(a2,24),mutate(a2,33),mutate(a2,v.TICKET-1),a2[:-1],a2+b'x'):
      deny(path,wire,d)
    finally:shut(p)
    # Query-only with committed active and existing stale stage. Neither may change.
    (d/'stage.pkg').write_bytes(b'sentinel stage')
    p=start(s,fd,dep,U,OTHER)
    try:
     req(path,q,query(dep,r1))
     for wire in (a1,a2,a3,mutate(a2,v.TICKET-1),v.advance(1-dep,r2)+nonce):
      deny(path,wire,d)
     # Denial must precede root flock. Hold an independent lock and verify immediate close.
     lockfd=os.open(d,os.O_DIRECTORY)
     try:
      fcntl.flock(lockfd,fcntl.LOCK_EX|fcntl.LOCK_NB);begin=time.monotonic();deny(path,a2,d)
      x.ck(time.monotonic()-begin<2,'denied advance waited for root lock')
     finally:os.close(lockfd)
     req(path,q,query(dep,r1))
    finally:shut(p)
    # Neither role: no worker even for an incomplete request.
    p=start(s,fd,dep,OTHER,(OTHER+1)%4294967295)
    try:
     for wire in (q,a2,a1):deny(path,wire,d)
     with x.connect(path) as peer:
      try:peer.sendall(b'x')
      except BrokenPipeError:pass
      x.ck(x.recv(peer)==b'','no-role closes incomplete request')
     x.ck(x.children(p)==[],'no-role peer not forked')
    finally:shut(p)
    # Equal roles explicitly recover S1 behavior with exact state and response.
    p=start(s,fd,dep,U,U)
    try:
     req(path,q,query(dep,r1));req(path,a2,v.response(dep,nonce,0,r2));req(path,q,query(dep,r2))
     x.ck((d/'active.pkg').read_bytes()==a2[:-32] and not (d/'stage.pkg').exists(),'exact next active')
     req(path,a3,v.response(dep,nonce,0,r3));req(path,q,query(dep,r3))
     x.ck((d/'active.pkg').read_bytes()==a3[:-32],'exact third active')
    finally:shut(p)
    # CLI parses each role separately, rejects non-decimal/out-of-range.
    for bad in ('','-1','+1',' 1','1 ','x','4294967295','4294967296','00000000000'):
     for qu,au in ((bad,U),(U,bad)):
      p=start(s,fd,dep,qu,au);x.ck(p.wait(timeout=7)==1,('invalid role',qu,au,p.returncode))
    p=start(s,fd,dep,U,'4294967294')
    try:req(path,q,query(dep,r3))
    finally:shut(p)
   finally:close_endpoint(s,path);os.close(fd)
 print('PASS',x.checks,'role-policy assertions; actual kernel peer UID tested against matching and unequal policy UIDs in both deployments')
