"""Independent native role-policy assertions, real kernel SO_PEERCRED via FD handoff."""
import os,pathlib,tempfile,signal
import test as x
U=os.getuid()
OTHER=(U+1)%4294967295
assert U!=OTHER
def state(d):
 return {p.name:p.read_bytes() for p in d.iterdir()}
def reject(path,wire,d,before):
 x.ck(x.request(path,wire)==b'','denied stream closes without response')
 x.ck(state(d)==before,'denied operation leaves directory unchanged')
def suite():
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp);d,fd=x.root(t,'authority');path=x.Handoff()
  try:
   p=x.start(path,fd,uid=U,advance_uid=OTHER)
   try:
    x.valid(path,0,bytes(32),bytes(x.v.REC),2)
    for i in range(25):
     reject(path,x.A[0][0]+i.to_bytes(32,'little'),d,{})
    x.idle(p)
   finally:x.finish(p)
   p=x.start(path,fd,uid=OTHER,advance_uid=U)
   try:
    reject(path,x.v.query(0,bytes(32)),d,{})
    x.transact(path,op='a',ticket=x.A[0][0],record=x.T[0])
    before=state(d)
    x.ck(before=={'active.pkg':x.A[0][0]},'advance-only creates authenticated state')
    for i in range(25):reject(path,x.v.query(0,i.to_bytes(32,'little')),d,before)
    x.transact(path,op='a',ticket=x.A[0][1],record=x.T[1])
    before=state(d)
    x.ck(before=={'active.pkg':x.A[0][1]},'advance-only progresses')
   finally:x.finish(p)
   p=x.start(path,fd,uid=U,advance_uid=OTHER)
   try:
    for i in range(25):
     reject(path,x.A[0][2]+i.to_bytes(32,'little'),d,before)
     x.valid(path,0,i.to_bytes(32,'little'),x.T[1])
    # Deny even if a stage exists; query-only cannot remove or overwrite it via advance.
    stage=d/'stage.pkg';stage.write_bytes(b'untouched');prior=state(d)
    reject(path,x.A[0][2]+bytes(32),d,prior)
    stage.unlink();x.idle(p)
   finally:x.finish(p)
   p=x.start(path,fd,uid=OTHER,advance_uid=OTHER)
   try:
    for wire in (x.v.query(0,bytes(32)),x.A[0][2]+bytes(32))*10:reject(path,wire,d,before)
    x.ck(x.children(p)==[],'unknown peer has no surviving worker')
   finally:x.finish(p,sig=signal.SIGINT)
   p=x.start(path,fd,uid=U,advance_uid=U)
   try:
    x.valid(path,0,bytes(32),x.T[1])
    x.transact(path,op='a',ticket=x.A[0][2],record=x.T[2])
    x.valid(path,0,bytes(32),x.T[2])
   finally:x.finish(p)
   for invalid in ('-1','4294967295','4294967296','x','','+1',' 1','1 ','00000000000'):
    for q,a in ((invalid,U),(U,invalid)):
     p=x.start(path,fd,uid=q,advance_uid=a)
     x.ck(p.wait(timeout=7)==1,'invalid role UID')
   # Deployment B role gate and signed response.
   bd,bfd=x.root(t,'authority-b')
   try:
    p=x.start(path,bfd,dep=1,uid=OTHER,advance_uid=U)
    try:
     x.transact(path,1,op='a',ticket=x.A[1][0],record=x.T[0])
     reject(path,x.v.query(1,bytes(32)),bd,{'active.pkg':x.A[1][0]})
    finally:x.finish(p)
    p=x.start(path,bfd,dep=1,uid=U,advance_uid=OTHER)
    try:
     x.valid(path,1,bytes(32),x.T[0])
     reject(path,x.A[1][1]+bytes(32),bd,{'active.pkg':x.A[1][0]})
    finally:x.finish(p)
   finally:os.close(bfd)
  finally:path.close();os.close(fd)
 print('TOTAL',x.checks,'role-policy assertions')
if __name__=='__main__':suite()
