"""External metadata-only resolution of candidate closure, no dependency fetch."""
import importlib.metadata as md,json,pathlib,sys
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
ROOT=pathlib.Path(__file__).resolve().parent.parent
def require(ok):
 if not ok:raise ValueError('candidate closure mismatch')
def close(site):
 ds={}
 for d in md.distributions(path=[str(site)]):
  n=canonicalize_name(d.metadata['Name']);require(n not in ds);ds[n]=d
 frozen=json.loads((ROOT/'r28r/dependency-evidence.json').read_bytes())['optional_mcp']
 expected={p['name']:p['version'] for p in frozen['packages']};expected.update(mcp='1.30.0',pyjwt='2.15.0')
 require({n:d.version for n,d in ds.items()}==expected)
 wanted={'mcp':set()};done={};edges=set()
 while True:
  pending=next((n for n,e in sorted(wanted.items()) if n not in done or done[n]!=e),None)
  if pending is None:break
  p=pending;require(p in ds);extras=set(wanted[p]);done[p]=extras;d=ds[p]
  require(not d.metadata.get('Requires-Python') or SpecifierSet(d.metadata['Requires-Python']).contains('.'.join(map(str,sys.version_info[:3])),prereleases=True))
  for item in d.requires or []:
   r=Requirement(item)
   if r.marker and not any(r.marker.evaluate({'extra':x}) for x in ['',*sorted(extras)]):continue
   n=canonicalize_name(r.name);require(not r.url and n in ds and r.specifier.contains(ds[n].version,prereleases=True))
   wanted.setdefault(n,set()).update(r.extras);edges.add((p,n,str(r.specifier)))
 require(set(wanted)==set(ds))
 prior={(e['from'],e['to'],e['specifier']) for e in frozen['edges']}
 return dict(schema='PZDBES-CANDIDATE-CLOSURE-1',package_count=len(ds),edge_count=len(edges),packages=[dict(name=n,version=ds[n].version,extras=sorted(wanted[n])) for n in sorted(ds)],added_edges=[list(x) for x in sorted(edges-prior)],removed_edges=[list(x) for x in sorted(prior-edges)],changed_versions=[dict(name=n,old=p['version'],new=ds[n].version) for p in frozen['packages'] for n in [p['name']] if p['version']!=ds[n].version],all_active_specifiers_satisfied=True,osv_candidate_screen='NOT_QUERIED_AUTHORIZATION_REQUIRED',dependency_gate='BLOCKED')
if __name__=='__main__':print(json.dumps(close(pathlib.Path(sys.argv[1])),sort_keys=True,indent=2))
