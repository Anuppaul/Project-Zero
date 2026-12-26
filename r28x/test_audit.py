"""Negative evidence/admission tests for the local gate ledger."""
import copy,json,pathlib,shutil,subprocess as sp,sys,tempfile
from audit import audit,BASE,ROOT
R=pathlib.Path(__file__).resolve().parent
def main(report):
 report=pathlib.Path(report);rows=[];o=audit(report)
 def ok(n,b=True):assert b,n;rows.append(n);print(n,flush=True)
 g={x['gate']:x for x in o['gates']};old={x['gate']:x for x in json.loads(BASE.read_bytes())['gates']}
 ok('23 unique gate dispositions no production certification',len(g)==23 and o['dbes_production']=='NOT_ACCEPTED' and o['project_complete'] is False)
 ok('all unadvanced prior dispositions preserved exactly',all(g[n]==x for n,x in old.items() if n not in ('independent-apps','native-authoring','accessibility')))
 ok('accessibility only partial, actual local path still blocked',g['accessibility']['status']=='LAB_PARTIAL' and g['actual-local-display-path']['status']=='BLOCKED')
 ok('actual TCP/FIFO evidence does not certify kernel partial transfer',g['native-export-sinks']['status']=='LAB_PARTIAL')
 ok('direct native composition independently verified',g['native-application-workflow']['status']=='LAB_VERIFIED')
 def rejects(n,fn):
  try:fn()
  except (AssertionError,FileNotFoundError,KeyError,ValueError):ok(n)
  else:raise AssertionError(n)
 with tempfile.TemporaryDirectory() as t:
  t=pathlib.Path(t);dst=t/'reports';shutil.copytree(report,dst)
  mutations=[('native.txt',lambda b:b.replace(b'v7.elf exact native build',b'v7.elf incorrect build',1)),('workflow.txt',lambda b:b.replace(b'producer=143',b'producer=0',1)),('sinks.txt',lambda b:b.replace(b'IPv6 blocking',b'IPv4 blocking',1)),('inventory-summary.elf.json',lambda b:b.replace(b'"rows":5',b'"rows":6',1)),('csv-profile.elf.json',lambda b:b.replace(b'"bytes":105',b'"bytes":106',1)),('expected-snapshots.csv',lambda b:b.replace(b'010001',b'010002',1))]
  for n,mut in mutations:
   p=dst/n;original=p.read_bytes();p.write_bytes(mut(original));assert p.read_bytes()!=original
   rejects('altered '+n+' rejected',lambda:audit(dst));p.write_bytes(original)
  p=dst/'workflow.txt';p.unlink();rejects('missing workflow transcript rejected',lambda:audit(dst));shutil.copyfile(report/'workflow.txt',p)
  oldpath=t/'base.json';wrong=json.loads(BASE.read_bytes());wrong['dbes_production']='ACCEPTED';oldpath.write_text(json.dumps(wrong));rejects('prior false production acceptance rejected',lambda:audit(dst,base=oldpath))
  wrong=json.loads(BASE.read_bytes());next(x for x in wrong['gates'] if x['gate']=='hosted-model')['status']='LAB_VERIFIED';oldpath.write_text(json.dumps(wrong));rejects('artificial hosted gate promotion rejected',lambda:audit(dst,base=oldpath))
  local=t/'local.json';wrong=json.loads((ROOT/'r28w/local-gate.json').read_bytes());wrong['filesystem_gate_complete']=True;local.write_text(json.dumps(wrong));rejects('artificial external filesystem PASS rejected',lambda:audit(dst,local=local))
  target=t/'strict.json';z=sp.run([sys.executable,'-B',str(R/'audit.py'),'--report',str(report),'--out',str(target),'--require-production'],capture_output=True,timeout=5)
  ok('strict production gate exits 3 with unchanged NOT_ACCEPTED ledger',z.returncode==3 and json.loads(target.read_bytes())==o)
 (report/'audit.txt').write_text('\n'.join(rows)+'\n')
 (report/'gate-audit.json').write_text(json.dumps(o,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main(sys.argv[1])
