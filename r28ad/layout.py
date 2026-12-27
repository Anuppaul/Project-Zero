"""Test-only literal byte inserts; never a production artifact."""
import importlib.util,sys
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen',R.parent/'r28w/layout.py')
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
PINS={
 '418bbf84080000 31f6 41b815000000 4129d0 ba01000000 4531d2 41b902000000':'4183f815 7506 41b807000000',
 '498db41700050000 b815000000 29d0 89c2 bf01000000 41ba40400000 4531c0 4531c9':'83fa15 7505 ba07000000',
}
def build(out):
 original=W.evidence()
 for name,data in original.items():
  assert (R.parent/'r28w/fixtures'/name).read_bytes()==data,name
 base=W.Image
 hits=[]
 class Probe(base):
  def h(self,s):
   super().h(s)
   if s in PINS:
    hits.append(s);super().h(PINS[s])
 W.Image=Probe
 try:code,rs=W.caller()
 finally:W.Image=base
 assert sorted(hits)==sorted(PINS)
 cat,cs,_=W.parse_base()
 cs[0]=(0,0,code,len(code),16,0)
 exe=W.linked(cs,rs)
 out.mkdir(parents=True,exist_ok=True)
 for name,data in {'short-probe.elf':exe,'short-probe.pzs':W.wire(cat,cs,rs),'short-probe.hex':(exe.hex(' ')+'\n').encode()}.items():
  path=out/name;path.write_bytes(data);path.chmod(0o755 if name.endswith('.elf') else 0o644)
  print(name,len(data),W.sha(data))
if __name__=='__main__':build(Path(sys.argv[1]))
