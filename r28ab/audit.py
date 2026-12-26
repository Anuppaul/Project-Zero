"""External evidence inventory and acceptance audit, never a production runtime."""
import hashlib,json,pathlib,struct,subprocess,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
BASE='8263835d14701b5e2b4f1624e0acd4d24b8d4bb6'
def digest(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def canonical(x):return (json.dumps(x,indent=2,sort_keys=True)+'\n').encode()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def pin_file(rel):
 p=ROOT/rel
 require(p.is_file() and not p.is_symlink(),rel)
 return {'path':rel,'sha256':digest(p.read_bytes()),'bytes':p.stat().st_size}
def checks(folder,files):
 result={}
 for name,count in files.items():
  p=folder/name;lines=p.read_text().splitlines()
  require(len(lines)==count and len(set(lines))==count,str(p))
  result[name]=count
 return result
def audit():
 # All files are additionally pinned by SOURCE-SHA256SUMS.
 old=load(ROOT/'r28x/gate-audit.json');g=old['gates'];by={x['gate']:x for x in g}
 require(old['schema']=='PZDBES-RELEASE-ACCEPTANCE-AUDIT-2' and len(g)==len(by)==23 and not old['project_complete'] and old['dbes_production']=='NOT_ACCEPTED','prior ledger')
 local=load(ROOT/'r28u/local-gate.json')
 require(local['milestone_complete'] is False and all(local[n]['status']=='BLOCKED' and local[n]['passing_groups']==0 for n in ('actual_local_Xorg','filesystem_path_peer')),'frozen local gate')
 counts={}
 for milestone,files in {
  'r28y':{'native.txt':18,'supervisor.txt':26,'fault.txt':23,'xorg.txt':6},
  'r28z':{'native.txt':19,'publication.txt':36,'fault.txt':32,'xorg.txt':6},
  'r28aa':{'native.txt':28,'publication.txt':37,'fault.txt':32,'xorg.txt':6,'inspect.txt':47}
 }.items():
  counts[milestone]=checks(ROOT/milestone,files)
 for mode in ('summary','profile'):
  b=(ROOT/f'r28aa/{mode}-report.receipt').read_bytes()
  raw=(ROOT/f'r28aa/{mode}-report.json').read_bytes()
  require(struct.unpack_from('<8s6I',b)==(b'PZWRCP01',1,int(mode=='profile'),0,0,len(raw),0),'receipt fields')
  require(b[96:128]==hashlib.sha256(raw).digest() and b[128:]==raw,'report hash')
  p=subprocess.run([ROOT/'r28aa/fixtures/receipt-inspect.elf'],input=b,capture_output=True,timeout=5)
  require((p.returncode,p.stdout,p.stderr)==(0,raw,b''),'native receipt extraction')
 # Preserve every inherited gate disposition; clarify bounded gaps, never promote.
 by['native-application-workflow']['evidence']+='; R28-Y sealed supervision, R28-Z atomic report, R28-AA receipt workflow'
 by['native-application-workflow']['remaining']='Physical/authorized external execution and general integration remain open; status zero does not attest every attempted GUI action'
 def add(n,status,e,r):
  g.append(dict(gate=n,phase=5,status=status,evidence=e,remaining=r))
 add('native-sealed-supervision','LAB_VERIFIED','R28-Y 73 groups: pinned children and both raw wait statuses, explicit cancellation/cleanup','No arbitrary launch, hostile same UID or physical certification')
 add('native-report-publication','LAB_VERIFIED','R28-Z 93 groups: atomic owner-only no-replace publication, exact resync, actual process-crash recovery','Physical power-loss, filesystem and kernel behavior on target host')
 add('native-admission-receipt','LAB_VERIFIED','R28-AA 150 groups: one atomic receipt, pinned identities/status, SHA-256 and independent extraction','Unkeyed; no authenticated source or immutable history')
 add('authenticated-evidence-ledger','OPEN','R28-AA feasibility and R28-AB external review protocol only','Owner-approved trust root, independent authenticated provenance and explicit review')
 require(len(g)==27,'gate count')
 status={}
 for x in g:status[x['status']]=status.get(x['status'],0)+1
 # Prior cumulative count already supported, not a fresh sum of overlapping historical tests.
 require(sum(map(sum,(x.values() for x in counts.values())))==316,'recent count')
 paths=['r28x/gate-audit.json','r28r/gate-audit.json','r28r/codex-evidence.json','r28r/physical-preflight.json','r28r/dependency-evidence.json','r28u/local-gate.json']
 for m,files in counts.items():paths.extend(m+'/'+n for n in files)
 paths+=['r28aa/verify.txt','r28aa/fixtures/receipt-publisher.elf','r28aa/fixtures/receipt-inspect.elf','r28aa/summary-report.receipt','r28aa/profile-report.receipt','r28aa/summary-report.json','r28aa/profile-report.json']
 return dict(schema='PZDBES-RELEASE-ACCEPTANCE-AUDIT-3',baseline_commit=BASE,dbes_production='NOT_ACCEPTED',project_complete=False,prior_cumulative_supported=2903,recent_counts=counts,status_counts=status,gates=g,evidence=[pin_file(n) for n in paths],trust='Bounded local inventory only; no external proof or automatic acceptance',next_feasible='Owner-authorized external evidence; do not start OS or production release')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--require-production',action='store_true');a=p.parse_args()
 with a.out.open('xb') as f:f.write(canonical(audit()))
 print('27 gate dispositions; DBES production NOT_ACCEPTED')
 sys.exit(3 if a.require_production else 0)
