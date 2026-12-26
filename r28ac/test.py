"""Regression of current-host diagnostic helper, not external acceptance."""
import pathlib,tempfile,os,json,subprocess as sp,sys
from recheck import R,ROOT,bounded_file,canonical
def main():
 with tempfile.TemporaryDirectory(dir=ROOT) as t:
  d=pathlib.Path(t);p=d/'safe';p.write_bytes(b'abc')
  assert bounded_file(p)==b'abc';print('bounded ordinary report exact')
  for name,make in [('fifo',lambda q:os.mkfifo(q)),('symlink',lambda q:q.symlink_to(p)),('oversize',lambda q:q.write_bytes(b'x'*(2*1024*1024+1)))]:
   q=d/name;make(q)
   try:bounded_file(q)
   except ValueError:print(name+' refused before report read')
   else:raise AssertionError(name)
  assert bounded_file(d/'symlink',allow_symlink=True)==b'abc';print('explicit managed symlink observation allowed')
  cmd=[sys.executable,'-B',str(R/'recheck.py'),'--codex',str(ROOT/'r28r/codex-evidence.json'),'--dependency',str(ROOT/'r28r/dependency-evidence.json'),'--physical',str(ROOT/'r28ab/physical-preflight.json'),'--out',str(d/'report'),'--require-external']
  q=sp.run(cmd,capture_output=True,timeout=30);assert q.returncode==3 and not q.stderr
  x=json.loads((d/'report').read_bytes());assert x['gate_promoted'] is False and x['dbes_production']=='NOT_ACCEPTED' and x['actual_external_evidence'] is False
  print('strict diagnostic cannot claim external gate promotion')
  q=sp.run(cmd,capture_output=True,timeout=30);assert q.returncode!=0 and (d/'report').read_bytes()==canonical(x)
  print('existing diagnostic not overwritten')
  expected=(R/'recheck.json').read_bytes()
  if (d/'report').read_bytes()==expected:print('current host diagnostic exact')
  else:print('current host differs; collect fresh diagnostic separately; no promotion')
if __name__=='__main__':main()
