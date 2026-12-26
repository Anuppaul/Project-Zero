"""Adversarial checks against falsely elevating evidence statuses."""
import csv,json,pathlib,shutil,sys,tempfile
from audit import audit,R
rows=[]
def check(n,v=True):assert v,n;rows.append((n,'PASS'))
def main(out):
 with tempfile.TemporaryDirectory(dir=R.parent,prefix='.r28r-audit-') as td:
  p=pathlib.Path(td)
  names=['node-evidence.json','codex-evidence.json','dependency-evidence.json','physical-preflight.json','synthetic-receipt.json','receipt-cases.csv']
  for n in names:shutil.copyfile(R/n,p/n)
  orig=audit(p);check('master-gate-universe',len(orig['gates'])==20 and not orig['project_complete'] and orig['dbes_production']=='NOT_ACCEPTED')
  check('no-false-current-provider-claim',next(g for g in orig['gates'] if g['gate']=='hosted-model')['status']=='OPEN')
  check('native-dependency-inconsistency-retained',next(g for g in orig['gates'] if g['gate']=='dependency-record')['status']=='BLOCKED')
  check('physical-blocker-retained',next(g for g in orig['gates'] if g['gate']=='physical-desktop')['status']=='BLOCKED')
  for name,file,mutator in [
   ('missing-node-case','node-evidence.json',lambda x:x['results'].pop()),
   ('counterfeit-codex-thread','codex-evidence.json',lambda x:x.update(thread_acceptance='PASS',blocker=None)),
   ('hidden-record-mismatch','dependency-evidence.json',lambda x:x['optional_mcp'].update(issues=[])),
   ('counterfeit-physical','physical-preflight.json',lambda x:x.update(status='SELF_ATTESTED_GUI_PASS',physical_witness=True,gui_output_matches=True)),
   ('counterfeit-hosted','synthetic-receipt.json',lambda x:x.update(provider_provenance='VERIFIED',hosted_model_acceptance='PASS')),
   ('counterfeit-ELF-count','dependency-evidence.json',lambda x:x['native_ELFs'].update(elf_path_count=0))]:
   q=p/file;b=q.read_bytes();v=json.loads(b);mutator(v);q.write_text(json.dumps(v))
   try:audit(p)
   except (AssertionError,KeyError,ValueError):check(name)
   else:raise AssertionError(name)
   q.write_bytes(b)
  check('restored-ledger-exact',audit(p)==orig)
 with out.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(('case','result'));w.writerows(rows)
 print(len(rows),'gate ledger groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
