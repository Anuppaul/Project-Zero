"""External snapshot/loader fault and post-admission source-mutation tests."""
import csv,fcntl,os,pathlib,shutil,stat,subprocess as sp,sys,tempfile,types
from types import MappingProxyType
from unittest.mock import patch
import host_launch as L
import test_host as T
ROWS=[]
def check(n,v):assert v,n;ROWS.append((n,'PASS'))
def refusal(fn):
 try:fn()
 except (L.Refusal,OSError):return True
 return False
def main(output):
 with tempfile.TemporaryDirectory(prefix='.r28o-loader-',dir=T.ROOT) as td:
  base=pathlib.Path(td);c,p,a,out,overlay,k,an,s=T.setup(base);j=p/T.H.C.DEST;b=(j/'apps/csv-profile').read_bytes();req=(j/'authoring/csv-profile-v2.pzs').read_bytes()
  fd=L.directory(c);gate=L.seal_gate(L.GATE)
  try:
   raw=L.snapshot(fd,gate)
   check('gate-sealed-exact-mode-cloexec',os.pread(gate,L.GATE_SIZE+1,0)==L.GATE.read_bytes() and fcntl.fcntl(gate,1034)==63 and not os.get_inheritable(gate) and stat.S_IMODE(os.fstat(gate).st_mode)==0o500)
   check('gate-sealed-write-refusal',refusal(lambda:os.pwrite(gate,b'x',0)))
  finally:os.close(gate);os.close(fd)
  source=L.parse_snapshot(raw)
  check('snapshot-independent-hash',len(raw)==30144 and L.sha(raw)=='a79a8ea368f335d164db21fbca48408173c102978e9b1650776000021afaa23e')
  check('snapshot-exact-source-bytes',all(source[n]==(overlay/'host'/f'{n}.py').read_bytes() for n,_,_ in L.PINS))
  try:source['author']=b'x'
  except TypeError:check('snapshot-mapping-immutable',True)
  else:raise AssertionError('mutable sources')
  for i in range(len(L.HEADER)):
   altered=raw[:i]+bytes([raw[i]^1])+raw[i+1:]
   assert refusal(lambda:L.parse_snapshot(altered)),i
  check('all-240-header-byte-mutations-refused',len(L.HEADER)==240)
  offset=len(L.HEADER)
  for n,size,_ in L.PINS:
   for i in (offset,offset+size-1):
    altered=raw[:i]+bytes([raw[i]^1])+raw[i+1:]
    check('body-boundary-mutation-'+n+'-'+str(i-offset),refusal(lambda:L.parse_snapshot(altered)))
   offset+=size
  for name,v in [('short',raw[:-1]),('trailing',raw+b'x'),('wrong-type',bytearray(raw)),('empty',b'')]:
   check('snapshot-'+name,refusal(lambda:L.parse_snapshot(v)))
  # Exact source handoff: after admission but before any Python module is
  # loaded, replace every source with hostile-to-integrity marker text.
  marker=out/'must-not-execute';saved={}
  with L.admitted(c) as admission:
   check('admission-frozen-source-hash',admission[4]==L.sha(raw))
   T.boot(c,T.ROOT/'r28n/dbes-host-overlay-deploy','inspect',code=1,want=b'');check('loader-lifetime-lock',True)
   for name,_,_ in L.PINS:
    q=overlay/'host'/f'{name}.py';saved[q]=q.read_bytes()
    q.write_text('from pathlib import Path\nPath('+repr(str(marker))+').write_text("unexpected")\n')
   try:
    check('fresh-admission-corrupt-source-refused',refusal(lambda:next_admission(c)))
    with L.loaded(admission,'cli') as modules:
     check('CLI-only-three-modules','server' not in modules and 'server' not in sys.modules)
     author=modules['author'];author.configure(p,a,c)
     x=author.build(T.b64(req),2);check('post-admission-source-replacement-exact-build',x['ok'] and x['image_b64']==T.b64(b) and not marker.exists())
     check('post-admission-source-replacement-exact-contract',len(author.contract(2)['catalog_entries'])==20)
    check('loader-modules-cleaned',all(n not in sys.modules for n,_,_ in L.PINS))
   finally:
    for q,v in saved.items():q.write_bytes(v)
   # Refuse forged in-memory source passed to the internal loader as well.
   forged=dict(admission[3]);forged['author']=b'x'
   bad=(*admission[:3],MappingProxyType(forged),admission[4])
   check('forged-source-map-refused',refusal(lambda:next_loaded(bad)))
   # Rebound directory identity refuses before loading even exact bytes.
   hidden=base/'old-overlay';overlay.rename(hidden);shutil.copytree(hidden,overlay)
   try:check('root-rebound-before-module-execution',refusal(lambda:next_loaded(admission)))
   finally:shutil.rmtree(overlay);hidden.rename(overlay)
   sys.modules['author']=types.ModuleType('author')
   try:check('preoccupied-module-refused',refusal(lambda:next_loaded(admission)))
   finally:del sys.modules['author']
  T.boot(c,T.ROOT/'r28n/dbes-host-overlay-deploy','inspect',want=('OBSERVED_PUBLISHED '+T.O.DEST+'\n').encode());check('loader-lock-released',True)
  # Trusted detached gate pin; no direct script fallback.
  copy=base/'gate';shutil.copyfile(L.GATE,copy)
  fd=L.directory(c);gate=L.seal_gate(copy)
  try:
   v=copy.read_bytes();copy.write_bytes(bytes([v[0]^1])+v[1:])
   check('sealed-admitter-survives-disk-substitution',L.snapshot(fd,gate)==raw)
   check('next-admitter-pin-recheck-refuses',refusal(lambda:L.seal_gate(copy)))
  finally:os.close(gate);os.close(fd)
  copy.unlink();copy.symlink_to(L.GATE);check('admitter-symlink-refused',refusal(lambda:L.seal_gate(copy)));copy.unlink()
  os.mkfifo(copy,0o600);check('admitter-fifo-refused',refusal(lambda:L.seal_gate(copy)));copy.unlink()
  check('admitter-missing-refused',refusal(lambda:L.seal_gate(copy)))
  z=sp.run([sys.executable,'-B',str(L.R/'host_launch.py'),'--overlay-parent',str(c),'verify'],capture_output=True,timeout=30)
  check('launcher-requires-isolation',z.returncode==2 and not z.stdout)
  # Admitter substitution at public launcher boundary, no trusted-source fallback.
  copy.write_bytes(b'x')
  z=sp.run([sys.executable,'-I','-B',str(L.R/'host_launch.py'),'--overlay-parent',str(c),'--admitter',str(copy),'verify'],capture_output=True,timeout=30)
  check('public-launcher-invalid-gate-refused',z.returncode==2 and not z.stdout)
  check('no-unintended-output',not list(out.iterdir()))
  T.H.check_tree(p,1);T.H.check_tree(p,2);check('payloads-unchanged',True)
 with output.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'host loader fault groups PASS')
def next_admission(c):
 with L.admitted(c):pass
def next_loaded(a):
 with L.loaded(a):pass
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
