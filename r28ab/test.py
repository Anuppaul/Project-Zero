"""External acceptance intake regression; synthetic records never promote gates."""
import copy,hashlib,json,os,pathlib,subprocess as sp,sys,tempfile
from audit import audit,canonical,ROOT
from packet import create,manifest,verify,parse,GATES,SCHEMA,LOCAL_ROWS,PATH_ROWS,read_challenge
import owner_desktop as od
R=pathlib.Path(__file__).resolve().parent
def main(out):
 rows=[]
 def ok(name,cond=True):
  assert cond,name;rows.append(name);print(name,flush=True)
 def reject(name,fn):
  try:fn()
  except (ValueError,KeyError,TypeError,OSError,UnicodeError):ok(name)
  else:raise AssertionError(name)
 ledger=audit();ok('27 unique gates, inherited statuses retained',len(ledger['gates'])==27 and all({x['gate']:x['status'] for x in ledger['gates']}[x['gate']]==x['status'] for x in json.loads((ROOT/'r28x/gate-audit.json').read_bytes())['gates']))
 ok('status counts exact',ledger['status_counts']=={'LAB_VERIFIED':12,'LAB_PARTIAL':4,'BLOCKED':4,'OPEN':5,'DEFERRED':1,'NOT_STARTED':1})
 ok('no production or project promotion',ledger['dbes_production']=='NOT_ACCEPTED' and ledger['project_complete'] is False)
 ok('pinned current native evidence independently checked',ledger['prior_cumulative_supported']==2903 and len(ledger['evidence'])==26)
 (out/'gate-audit.json').write_bytes(canonical(ledger))
 with tempfile.TemporaryDirectory(dir=out) as t:
  base=pathlib.Path(t);serial=0
  def packet(gate,files,outcome='PASS_CANDIDATE'):
   nonlocal serial;serial+=1;d=base/str(serial);d.mkdir(mode=0o700)
   c=create(gate)
   for n,b in files.items():(d/n).write_bytes(b)
   manifest(c,d,outcome);return c,d
  def neutral(c,d):
   v=verify(c,d);return v['integrity']=='VERIFIED' and not v['authenticated'] and not v['gate_promoted'] and not v['project_complete'] and v['dbes_production']=='NOT_ACCEPTED'
  for g in GATES:
   for outcome in ('BLOCKED','FAIL'):
    c,d=packet(g,{'reason.txt':b'Owner reported obstacle.\n'},outcome);ok(g+' '+outcome+' no promotion',neutral(c,d))
  # A declared candidate is not authorization. Generic roles are review-only.
  for g in GATES:
   if g in ('actual-local-display-path','physical-desktop','codex-thread','hosted-model','dependency-record'):continue
   files={n:b'{}' if n.endswith('.json') else b'Synthetic review fixture.\n' for n in GATES[g]}
   c,d=packet(g,files);ok(g+' candidate integrity only',neutral(c,d))
  c,d=packet('actual-local-display-path',{'local-gate.json':(ROOT/'r28u/local-gate.json').read_bytes(),'local.txt':(ROOT/'r28u/local.txt').read_bytes(),'path.txt':(ROOT/'r28u/path.txt').read_bytes()});reject('frozen blocked display cannot be submitted as passing',lambda:verify(c,d))
  lg={'actual_local_Xorg':{'status':'PASS','passing_groups':1},'filesystem_path_peer':{'status':'PASS','passing_groups':1},'milestone_complete':True}
  c,d=packet('actual-local-display-path',{'local-gate.json':canonical(lg),'local.txt':b'synthetic Xorg\n','path.txt':b'synthetic path\n'});reject('incomplete local group sequence refused',lambda:verify(c,d))
  lg['actual_local_Xorg']['passing_groups']=len(LOCAL_ROWS);lg['filesystem_path_peer']['passing_groups']=len(PATH_ROWS)
  c,d=packet('actual-local-display-path',{'local-gate.json':canonical(lg),'local.txt':('\n'.join(LOCAL_ROWS)+'\n').encode(),'path.txt':('\n'.join(PATH_ROWS)+'\n').encode()});ok('synthetic exact local claim remains independent review',neutral(c,d))
  cod=json.loads((ROOT/'r28r/codex-evidence.json').read_bytes())
  c,d=packet('codex-thread',{'codex.json':canonical(cod)});reject('frozen blocked Codex cannot be submitted as passing',lambda:verify(c,d))
  cod['thread_acceptance']='PASS';cod['blocker']=None;cod['results'].append({'case':'actual read-only Codex thread created','status':'PASS'})
  c,d=packet('codex-thread',{'codex.json':canonical(cod)});reject('discovery and thread start alone insufficient',lambda:verify(c,d))
  for p in ('pz_author','pz_author_v2'):
   for op in ('contract','build','validate','repair','explicit save','duplicate refusal','no implicit save'):
    cod['results'].append({'case':p+' real Codex '+op,'status':'PASS'})
  c,d=packet('codex-thread',{'codex.json':canonical(cod)});ok('synthetic Codex tool claims do not promote',neutral(c,d))
  h=json.loads((ROOT/'r28r/synthetic-receipt.json').read_bytes())
  c,d=packet('hosted-model',{'hosted.json':canonical(h),'provider-review.txt':b'Synthetic review'});reject('labeled synthetic hosted challenge refused as candidate',lambda:verify(c,d))
  h.pop('evidence_kind')
  c,d=packet('hosted-model',{'hosted.json':canonical(h),'provider-review.txt':b'Synthetic stripped label'});ok('unlabeled forged hosted provenance still not authenticated',neutral(c,d))
  h['bounded_isolated_execution']='BLOCKED'
  c,d=packet('hosted-model',{'hosted.json':canonical(h),'provider-review.txt':b'Blocked'});reject('blocked native replay not passing hosted candidate',lambda:verify(c,d))
  dep=json.loads((ROOT/'r28r/dependency-evidence.json').read_bytes())
  c,d=packet('dependency-record',{'dependency.json':canonical(dep),'wheel-review.txt':b'Unresolved mismatch'});reject('frozen dependency issue cannot pass candidate',lambda:verify(c,d))
  dep['optional_mcp']['verified_record_entries']=dep['optional_mcp']['hashed_record_entries'];dep['optional_mcp']['issues']=[]
  c,d=packet('dependency-record',{'dependency.json':canonical(dep),'wheel-review.txt':b'Synthetic clean RECORD'});ok('clean claimed RECORD does not attest wheel integrity',neutral(c,d))
  rec={m+'.receipt':(ROOT/f'r28aa/{m}-report.receipt').read_bytes() for m in ('summary','profile')}
  desk=dict(schema='PZDBES-PHYSICAL-RECEIPT-2',status='SELF_ATTESTED_RECEIPTS_PASS',physical_witness=True,publisher_sha256=od.PUBLISHER_SHA,preflight=od.TARGET,receipts={m:hashlib.sha256(rec[m+'.receipt']).hexdigest() for m in ('summary','profile')})
  c,d=packet('physical-desktop',dict(rec,**{'desktop.json':canonical(desk)}));ok('lab receipts plus fabricated owner claims cannot authenticate physical hardware',neutral(c,d))
  bad=copy.deepcopy(desk);bad['physical_witness']=False
  c,d=packet('physical-desktop',dict(rec,**{'desktop.json':canonical(bad)}));reject('missing owner witness',lambda:verify(c,d))
  bad=copy.deepcopy(desk);bad['preflight']=dict(od.TARGET,os_id='debian')
  c,d=packet('physical-desktop',dict(rec,**{'desktop.json':canonical(bad)}));reject('wrong physical target',lambda:verify(c,d))
  badrec=dict(rec);badrec['summary.receipt']=rec['profile.receipt'];bad=copy.deepcopy(desk);bad['receipts']['summary']=hashlib.sha256(badrec['summary.receipt']).hexdigest()
  c,d=packet('physical-desktop',dict(badrec,**{'desktop.json':canonical(bad)}));reject('swapped receipts even with matching claimed hash',lambda:verify(c,d))
  def reason():return packet('codex-thread',{'reason.txt':b'blocked'},'BLOCKED')
  c,d=reason();reject('challenge nonce mismatch',lambda:verify(dict(c,nonce='0'*64),d))
  reject('baseline mismatch',lambda:verify(dict(c,baseline_commit='0'*40),d))
  reject('challenge required roles mismatch',lambda:verify(dict(c,required=[]),d))
  reject('unknown challenge gate',lambda:verify(dict(c,gate='other'),d))
  (d/'reason.txt').write_bytes(b'changed');reject('evidence content mutation',lambda:verify(c,d))
  c,d=reason();(d/'extra.txt').write_text('extra');reject('unmanifested extra file',lambda:verify(c,d))
  c,d=reason();(d/'reason.txt').unlink();reject('missing evidence',lambda:verify(c,d))
  c,d=reason();(d/'reason.txt').rename(d/'other');(d/'reason.txt').symlink_to('other');reject('symlink evidence and extra target',lambda:verify(c,d))
  c,d=reason();b=(d/'reason.txt').read_bytes();(d/'reason.txt').unlink();target=base/'target';target.write_bytes(b);(d/'reason.txt').symlink_to(target);reject('symlink only expected name',lambda:verify(c,d))
  c,d=reason();(d/'reason.txt').unlink();os.link(target,d/'reason.txt');reject('hardlink evidence',lambda:verify(c,d))
  c,d=reason();(d/'reason.txt').unlink();os.mkfifo(d/'reason.txt');reject('FIFO evidence without blocking',lambda:verify(c,d))
  c,d=reason();(d/'reason.txt').write_bytes(b'x'*(2*1024*1024+1));reject('oversized evidence',lambda:verify(c,d))
  c,d=reason();d.chmod(0o755);reject('nonprivate packet directory',lambda:verify(c,d));d.chmod(0o700)
  alias=base/'alias';alias.symlink_to(d,target_is_directory=True);reject('symlink packet directory',lambda:verify(c,alias))
  c,d=reason();m=json.loads((d/'manifest.json').read_bytes());m['gate_promoted']=True;(d/'manifest.json').write_bytes(canonical(m));reject('manifest promotion field injection',lambda:verify(c,d))
  c,d=reason();m=json.loads((d/'manifest.json').read_bytes());m['files'][0]['name']='../reason.txt';(d/'manifest.json').write_bytes(canonical(m));reject('manifest traversal role',lambda:verify(c,d))
  reject('duplicate JSON keys',lambda:parse(b'{"a":1,"a":2}'))
  reject('nonfinite JSON',lambda:parse(b'{"a":NaN}'))
  c,d=reason();reject('manifest never replaced',lambda:manifest(c,d,'BLOCKED'))
  ch=base/'challenge.json';ch.write_bytes(canonical(c))
  ok('bounded standalone challenge reader',read_challenge(ch)==c)
  fifo=base/'challenge-fifo';os.mkfifo(fifo);reject('standalone challenge FIFO refusal',lambda:read_challenge(fifo))
  huge=base/'challenge-huge';huge.write_bytes(b'x'*16385);reject('standalone challenge size bound',lambda:read_challenge(huge))
  sym=base/'challenge-alias';sym.symlink_to(ch);reject('standalone challenge symlink refusal',lambda:read_challenge(sym))
  p=sp.run([sys.executable,'-B',str(R/'packet.py'),'verify',str(ch),str(d),'--require-acceptance'],capture_output=True,timeout=10)
  ok('strict external acceptance remains status 3',p.returncode==3 and json.loads(p.stdout)['gate_promoted'] is False and not p.stderr)
  p=sp.run([sys.executable,'-B',str(R/'audit.py'),'--out',str(base/'strict.json'),'--require-production'],capture_output=True,timeout=10)
  ok('strict production remains status 3',p.returncode==3 and (base/'strict.json').read_bytes()==canonical(ledger))
  od.verified();ok('owner collector pins exact native publisher and inspector')
  fresh=base/'physical';r=od.collect(fresh,False,False)
  ok('physical collector requires explicit authority and does not claim observation',r['status']=='BLOCKED' and not r['physical_witness'] and not r['receipts'] and set(x.name for x in fresh.iterdir())=={'desktop.json'})
  reject('physical collector refuses preexisting packet',lambda:od.collect(fresh,False,False))
 (out/'audit-tests.txt').write_text('\n'.join(rows)+'\n')
 print(len(rows),'acceptance audit/intake groups')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]).resolve())
