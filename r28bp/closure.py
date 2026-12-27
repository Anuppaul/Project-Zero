"""Read the frozen optional dependency inventory locally; never query a service."""
import importlib.metadata as md,json,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'r28bm'))
import dependency_review as D
def observe():
 j=json.loads((ROOT/'r28r/dependency-evidence.json').read_text())['optional_mcp']
 packages=j['packages']
 D.require(len(packages)==j['package_count']==29 and len({p['name'] for p in packages})==29,'inventory shape')
 count=sum(md.version(p['name'])==p['version'] for p in packages)
 return dict(schema='PZDBES-LOCAL-CLOSURE-OBSERVATION-1',inventory_packages=29,installed_exact_version_matches=count,all_versions_match=count==29,vulnerability_screening='NOT_QUERIED_AUTHORIZATION_REQUIRED',vulnerability_findings=None,dependency_gate='BLOCKED',gate_promoted=False)
if __name__=='__main__':sys.stdout.buffer.write(D.pretty(observe()))
