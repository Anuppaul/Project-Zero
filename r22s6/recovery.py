"""Disposable native checkpoint fixtures; real broker death/restart, exact signed oracle."""
import csv,hashlib,os,pathlib,signal,socket,tempfile,time
import importlib.util
import test as x
from broker_lifetime import Relay,exact
from lifecycle import stopped
R=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('s6_layout',R/'layout.py')
layout=importlib.util.module_from_spec(spec);spec.loader.exec_module(layout)
CHECKPOINTS=('stage-open','stage-written','pre-rename-check','post-check-pre-rename','post-rename','post-dir-sync','post-sign','post-write')
PRE=set(CHECKPOINTS[:4])
rows=[]
def launch(relay,fd,dep,binary=None):
 p=x.start(relay,fd,dep=dep,broker=(relay.pid,os.geteuid(),os.getegid()),binary=binary)
 relay.s.close()
 return p
def stop_service(p):
 os.kill(p.pid,signal.SIGSTOP);stopped(p.pid)
def cleanup(p,relay):
 if p is not None and p.poll() is None:
  os.kill(p.pid,signal.SIGCONT);x.finish(p)
 relay.close()
def before_state(dep,initial):
 return {} if initial else {'active.pkg':x.A[dep][0]}
def seed(fd,dep,initial):
 if initial:return
 relay=Relay();p=None
 try:
  p=launch(relay,fd,dep);x.transact(relay,dep,op='a',ticket=x.A[dep][0],record=x.T[0]);x.finish(p)
 finally:cleanup(p,relay)
def adjudicate(d,fd,dep,initial,committed):
 i=0 if initial else 1
 old=before_state(dep,initial)
 relay=Relay();p=None
 try:
  p=launch(relay,fd,dep)
  snap=exact(d)
  # Fresh query is read-only and never promotes stale stage.
  if committed:x.valid(relay,dep,bytes([7])*32,x.T[i])
  elif initial:x.valid(relay,dep,bytes([7])*32,bytes(x.v.REC),2)
  else:x.valid(relay,dep,bytes([7])*32,x.T[0])
  x.ck(exact(d)==snap,'fresh authenticated query non-mutating')
  if committed:
   x.transact(relay,dep,op='a',ticket=x.A[dep][i],code=3,record=x.T[i])
   x.ck(exact(d)=={'active.pkg':x.A[dep][i]},'replay conflicts without rollback')
  else:
   x.transact(relay,dep,op='a',ticket=x.A[dep][i],record=x.T[i])
   x.ck(exact(d)=={'active.pkg':x.A[dep][i]},'retry commits and clears stale stage')
  x.valid(relay,dep,bytes([8])*32,x.T[i])
  # After adjudication the exact next transfer also remains legal.
  x.transact(relay,dep,op='a',ticket=x.A[dep][i+1],record=x.T[i+1])
  x.ck(exact(d)=={'active.pkg':x.A[dep][i+1]},'subsequent sequence accepted')
  x.finish(p)
 finally:cleanup(p,relay)
def trial(t,fixture,point,dep,initial,worker_only=False):
 d,fd=x.root(t,f'{point}-{dep}-{int(initial)}-{int(worker_only)}')
 seed(fd,dep,initial);old=before_state(dep,initial);i=0 if initial else 1
 relay=Relay();p=None
 try:
  p=launch(relay,fd,dep,fixture)
  with relay.connect() as sock:
   sock.sendall(x.A[dep][i]+bytes(32));sock.shutdown(socket.SHUT_WR)
   k=x.wait_child(p);stopped(k)
   committed=point not in PRE
   expected={'active.pkg':x.A[dep][i]} if committed else dict(old)
   if not committed:expected['stage.pkg']=b'' if point=='stage-open' else x.A[dep][i]
   x.ck(exact(d)==expected,'exact active/stage at native checkpoint')
   if worker_only:
    stop_service(p);relay.kill();start=time.monotonic();os.kill(k,signal.SIGCONT)
    reply=x.recv(sock);elapsed=time.monotonic()-start
    x.ck(elapsed<2,'worker independently closed revoked request')
    x.ck(reply==b'','worker refused response on observed revocation')
    if point=='pre-rename-check':expected=dict(old);committed=False
    elif point=='post-check-pre-rename':expected={'active.pkg':x.A[dep][i]};committed=True
    x.ck(exact(d)==expected,'worker-only outcome precise')
    os.kill(p.pid,signal.SIGCONT)
   else:
    relay.kill();start=time.monotonic()
    p.wait(timeout=2);reply=x.recv(sock);elapsed=time.monotonic()-start
    wanted=x.v.response(dep,bytes(32),0,x.T[i]) if point=='post-write' else b''
    x.ck(reply==wanted,'exact ACK or no ACK at death boundary')
    x.ck(exact(d)==expected,'parent revocation retained precise state')
   x.ck((p.wait(timeout=2),p.stdout.read(),p.stderr.read())==(0,b'',b''),'supervisor clean revocation')
   x.ck(not pathlib.Path(f'/proc/{k}').exists(),'worker reaped')
   rows.append((point,'worker-only' if worker_only else 'parent-revocation',dep,'empty' if initial else 'existing',int(committed),len(reply),elapsed))
  adjudicate(d,fd,dep,initial,committed)
 finally:
  cleanup(p,relay);os.close(fd)
def suite():
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp);fixtures={}
  canonical=layout.service(True);x.ck(canonical==(R/'authority-handoff').read_bytes(),'canonical reproducible')
  for point in CHECKPOINTS:
   data=layout.service(True,point);x.ck(data==layout.service(True,point) and data!=canonical,'fixture deterministic and distinct from canonical')
   p=t/('fixture-'+point);p.write_bytes(data);p.chmod(0o700);fixtures[point]=p
  x.ck(len({hashlib.sha256(p.read_bytes()).digest() for p in fixtures.values()})==len(CHECKPOINTS),'all checkpoint fixture identities distinct')
  with (R/'run/fixture-sha256.txt').open('w') as f:
   for point,p in fixtures.items():f.write(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  fixture-{point}\n')
  for point in CHECKPOINTS:
   for dep in (0,1):
    for initial in (True,False):trial(t,fixtures[point],point,dep,initial)
  for point in ('pre-rename-check','post-check-pre-rename','post-dir-sync','post-sign'):
   for dep in (0,1):trial(t,fixtures[point],point,dep,False,True)
 with (R/'run/recovery.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['checkpoint','scenario','deployment','prior_state','committed','reply_bytes','elapsed_s']);w.writerows(rows)
 print('TOTAL',x.checks,'recovery assertions;',len(rows),'checkpoint trials')
if __name__=='__main__':suite()
