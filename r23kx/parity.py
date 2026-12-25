"""Matched guarded install, recovery compatibility, sealed children and real chroot."""
from test import *
from authority import install
import sys
LEGACY=ROOT/'r23kj/install-native'
EMPTY=b'{"current":null,"generation":0,"previous":null}\n'
def call(p,exe,op=('install','0'),data=PACK,**kw):return invoke(p,op,data,exe,**kw)
def statebytes(p):r=sp.run([KD,p,'status'],capture_output=True,timeout=12);assert r.returncode==0 and not r.stderr;return r.stdout
def recovery(p,exe,prefix,**kw):
 r=call(p,exe,('recover',),b'',**kw);assert (r.returncode,r.stdout,r.stderr)==(0,prefix+statebytes(p),b''),(r.returncode,r.stdout,r.stderr);assert not (p/J).exists();return r
def main(out,base):
 rows=[];heads={'KJ':LEGACY,'KX':N,'C-O0':base/'install-c-O0','C-O3':base/'install-c-O3'}
 def ok(label,k):rows.append((label,k,'pass'))
 with tempfile.TemporaryDirectory() as td:
  t=pathlib.Path(td);i=0
  def parent():
   nonlocal i;i+=1;p=t/str(i);p.mkdir(mode=0o700);(p/'sentinel').write_bytes(b'keep');return p
  for k,e in heads.items():
   p=parent();a=check_reply(p,call(p,e),1);b=check_reply(p,call(p,e,('install','1')),2,a);ok('first and replacement exact install',k)
   before=K.tree(p)
   for g in ('0','1','3','02','+2','9223372036854775807'):
    refused(call(p,e,('install',g)));assert K.tree(p)==before;ok('generation refusal '+g,k)
   assert call(p,e,('recover',),b'').stdout==b'CLEAN\n';assert K.tree(p)==before;ok('clean recovery',k)
   for idx in (0,192,256,len(PACK)-1):
    q=parent();bad=PACK[:idx]+bytes([PACK[idx]^1])+PACK[idx+1:];refused(call(q,e,data=bad));marker(q)
    assert not (q/J/S).exists();recovery(q,e,b'RECOVERED UNIDENTIFIED ');assert statebytes(q)==EMPTY;ok('bad signed record '+str(idx),k)
   # Every producer/consumer gets an actual retained journal from another variant.
   for other,consumer in heads.items():
    q=parent();refused(call(q,e,data=b''));(q/J/'unknown').write_bytes(b'preserve');m=marker(q)
    recovery(q,consumer,b'RECOVERED UNIDENTIFIED ');assert (q/('.pz-kj-recovered-'+m[40:56].hex())/'unknown').read_bytes()==b'preserve';assert statebytes(q)==EMPTY;ok('cross-version recovery '+other,k)
   q=parent()
   with open('/dev/full','wb') as f:refused(call(q,e,stdout=f))
   assert (q/J/S).is_file() and statebytes(q)==EMPTY;recovery(q,e,b'RECOVERED NOT_CURRENT ');ok('failed STAGED ack never activates',k)
   # Real unsafe journal mode + collision.
   q=parent();refused(call(q,e,data=b''));m=marker(q);(q/J).chmod(0o755);before=K.tree(q);refused(call(q,e,('recover',),b''));assert K.tree(q)==before;(q/J).chmod(0o700)
   (q/('.pz-kj-recovered-'+m[40:56].hex())).mkdir();before=K.tree(q);refused(call(q,e,('recover',),b''));assert (q/J).exists() and (q/('.pz-kj-recovered-'+m[40:56].hex())).exists();ok('unsafe journal and no-replace collision',k)
  # Actual sealed KV/KW image inspected before child launch with real stopped probes.
  for phase,path in [('kw-sealed',ROOT/'r23kw/lifecycle-native'),('kv-sealed',ROOT/'r23kv/sync-stage-native')]:
   e=t/phase;e.write_bytes(layout(phase));e.chmod(0o755);p=parent();c,f=stopped(p,e)
   try:
    matches=[]
    for fd in pathlib.Path(f'/proc/{c.pid}/fd').iterdir():
     if 'memfd:pz-kx-native' in os.readlink(fd):
      with fd.open('rb') as h:assert fcntl.fcntl(h,1034)==63 and h.read()==path.read_bytes()
      matches.append(fd)
    assert len(matches)==1;rc,ack=finish(c,f,False);check_reply(p,sp.CompletedProcess([],rc,ack,b''),1);ok('sealed '+phase,'KX probe')
   finally:
    if c.poll() is None:c.kill();c.communicate()
  # fchdir is deliberately retained to invoke KW pathname "." relative to held FD.
  for n in (81,319,322,437,436):
   p=parent();before=K.tree(p);refused(call(p,N,pre=lambda:install((n,))));assert K.tree(p)==before;ok('early denial syscall '+str(n),'KX')
  p=parent();refused(call(p,N,pre=lambda:install((74,))));assert (p/J/M).is_file() and statebytes(p)==EMPTY;recovery(p,N,b'RECOVERED UNIDENTIFIED ');ok('fsync refusal preserves journal','KX')
  p=parent();r=call(p,N,pre=lambda:install((316,)));refused(r);assert statebytes(p)==EMPTY and (p/J).exists();recovery(p,N,b'RECOVERED UNIDENTIFIED ');ok('renameat2 refusal no active publish','KX')
  # True no-procfs chroot. Provision inherited signature dependencies only.
  jail=t/'jail';jail.mkdir(mode=0o700);jp=jail/'parent';jp.mkdir(mode=0o700)
  for k,e in heads.items():shutil.copy2(e,jail/k)
  shutil.copy2(KD,jail/'kw')
  def runj(k,op=('install','0'),data=PACK):return call(jp,'/'+k,op,data,root=jail)
  def reset():
   for child in jp.iterdir():
    if child.is_dir():shutil.rmtree(child)
    else:child.unlink()
  refused(runj('KX'));marker(jp);recovery(jp,'/KX',b'RECOVERED UNIDENTIFIED ',root=jail);assert statebytes(jp)==EMPTY;ok('no signature libraries refusal and recover','KX');reset()
  for source in ('/lib64/ld-linux-x86-64.so.2','/lib/x86_64-linux-gnu/libc.so.6','/lib/x86_64-linux-gnu/libsodium.so.23'):
   q=jail/source.lstrip('/');q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,q)
  refused(runj('KJ'));marker(jp);assert statebytes(jp)==EMPTY;recovery(jp,'/KJ',b'RECOVERED UNIDENTIFIED ',root=jail);ok('legacy signed install no-procfs refusal','KJ');reset()
  for k in ('KX','C-O0','C-O3'):
   a=check_reply(jp,runj(k),1);b=check_reply(jp,runj(k,('install','1')),2,a);ok('no-procfs first and replacement',k)
   # Actual active-state checks inside chroot independently of host inspection.
   r=sp.run(['/usr/bin/unshare','-Ur','/usr/sbin/chroot',str(jail),'/kw','/parent','status'],capture_output=True,timeout=15);assert (r.returncode,r.stdout,r.stderr)==(0,statebytes(jp),b'')
   refused(runj(k,('install','2'),b''));recovery(jp,'/'+k,b'RECOVERED UNIDENTIFIED ',root=jail);assert status(jp)['current']==b;ok('no-procfs invalid signed replacement recovery',k)
   assert runj(k,('recover',),b'').stdout==b'CLEAN\n';ok('no-procfs clean recovery',k);reset()
  assert not (jail/'proc').exists();ok('no procfs directory','fixture')
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'four-way/authority/chroot groups passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
