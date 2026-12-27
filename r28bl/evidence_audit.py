"""External read-only evidence inventory; never a native runtime or gate promoter."""
import argparse,collections,hashlib,json,os,pathlib,stat,struct,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'r28bk'))
import review_ledger as L
B=L.B
req=L.req
BASE='4d82ac1b72f62b37b5acb4a0e66df8c0e7e86d82'
SCHEMA='PZDBES-INDEPENDENT-EVIDENCE-AUDIT-1'
PINS={
 'r28ab/gate-audit.json':'47b29b23f76ca4d00eaec6442bf0b89d404f375341db33907694ea3a35d8a111',
 'r28ab/verify.txt':'8357a22343b631dd43e7d1d87a8750b0e05d84ada5f2c4dc016a16db74e9a430',
 'r28ac/recheck.json':'9a64e5aee3ca2023b1d573a0fc43c034d2ee5213c572ced320dfccb3d43f7b0a',
 'r28bi/verify.txt':'6f79c0759faa28e94b497b7fdea22d3609753dc8ab80df2a7ea497f710e2024c',
 'r28bj/verify.txt':'466610b2f2a2f24c01448a8cc21bb08380926928734edc8335d3f6c6256790b1',
 'r28bj/tests.txt':'9c81eca655e21ae12dacb0790c8586fd80204b45e0e55ae0259f2246c61cdd1d',
 'r28bk/verify.txt':'43db632860cd26656b224ea5c53d78ee6bc54ab35dfba7f0a5d6ceb7bf25dfda',
 'r28bk/tests.txt':'6ed7d210ed7b8d72bc2ad237e9b95b3d3fc6b18fcd0e91dfb5bef0e22fd08428',
 'r28bk/CONTRACT.md':'dcab7840723411187f979dfadeb220035cc360f3ae6a4e0544a3ac23248f6390',
 'r28bk/SHA256SUMS':'feeec94b831279ff36a1446b6e6106521996e1a2d78536608cb08eb7f1c02f81'
}
STATUS={'BLOCKED':4,'DEFERRED':1,'LAB_PARTIAL':4,'LAB_VERIFIED':12,'NOT_STARTED':1,'OPEN':5}
NOTES={
 'native-application-workflow':('LAB_QUALIFIED','R28-BI/BJ exact native session; actual target execution still required'),
 'physical-desktop':('COLLECTOR_LAB_QUALIFIED','R28-BJ owner-local collector; actual physical owner and independent witness review required'),
 'actual-local-display-path':('COLLECTOR_LAB_QUALIFIED','R28-BJ uses only explicit authorized local display; actual target AF_UNIX/XWayland run required'),
 'authenticated-evidence-ledger':('REVIEW_TOOL_LAB_QUALIFIED','R28-BK owner pin, distinct reviewer, latest external checkpoint; real authority and witness provenance required'),
 'accessibility':('LAB_PARTIAL','Independent desktop/compositor and assistive-technology evaluation required'),
 'physical-durability':('EXTERNAL_ONLY','Independent actual power-loss evidence on disposable target required'),
 'hosted-model':('EXTERNAL_ONLY','Actual provider-generated artifact and authenticated telemetry required'),
 'codex-thread':('EXTERNAL_ONLY','Actual supported read-only client thread; no sandbox bypass'),
 'dependency-record':('EXTERNAL_ONLY','Independent wheel verification and authorized discrepancy resolution required'),
 'production-signing':('EXTERNAL_ONLY','Production root/key custody, revocation and monotonic freshness required'),
 'legal-vulnerability':('EXTERNAL_ONLY','Independent license and vulnerability review required'),
 'original-os':('NOT_STARTED','DBES production remains unaccepted; OS not started')
}
def digest(raw):return hashlib.sha256(raw).hexdigest()
def pretty(obj):return (json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()
def repo_read(root,rel,expected,size=None):
 # Descriptor-rooted traversal; never follow a repository member symlink.
 parts=rel.split('/');req(len(parts)>1 and all(p and p not in ('.','..') for p in parts),'invalid repository path')
 fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  for component in parts[:-1]:
   nxt=os.open(component,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd);os.close(fd);fd=nxt
  raw,_=B.read(fd,parts[-1],1048576,False)
 finally:os.close(fd)
 req(digest(raw)==expected and (size is None or len(raw)==size),'repository evidence hash mismatch')
 return raw
def matrix(root=ROOT):
 pinned={p:repo_read(root,p,h) for p,h in PINS.items()}
 old=json.loads(pinned['r28ab/gate-audit.json'])
 req(old['schema']=='PZDBES-RELEASE-ACCEPTANCE-AUDIT-3' and old['dbes_production']=='NOT_ACCEPTED' and old['project_complete'] is False and old['prior_cumulative_supported']==2903,'historic ledger')
 req(pinned['r28ab/verify.txt'].splitlines()[-1]==b'R28-AB 90 new audit/intake/bridge groups reproduced; DBES production NOT_ACCEPTED; external owner evidence required.','historical AB transcript')
 baseline_count=old['prior_cumulative_supported']+90
 rows=old['gates'];req(len(rows)==27 and len({r['gate'] for r in rows})==27,'gate inventory')
 req(dict(collections.Counter(r['status'] for r in rows))==STATUS==old['status_counts'],'historic dispositions')
 evidence=old['evidence'];req(len(evidence)==26 and len({e['path'] for e in evidence})==26,'historic evidence inventory')
 for e in evidence:repo_read(root,e['path'],e['sha256'],e['bytes'])
 ac=json.loads(pinned['r28ac/recheck.json'])
 req(ac['actual_external_evidence'] is False and ac['gate_promoted'] is False and ac['project_complete'] is False and ac['dbes_production']=='NOT_ACCEPTED','historic external gate')
 req(ac['prior_disposition']=={r['gate']:r['status'] for r in rows if r['status']=='BLOCKED'},'blocked disposition mismatch')
 req(len(pinned['r28bj/tests.txt'].splitlines())==12 and len(pinned['r28bk/tests.txt'].splitlines())==9,'new bounded coverage')
 return dict(schema=SCHEMA,baseline_commit=BASE,scope='HISTORICAL_EVIDENCE_INVENTORY',dbes_production='NOT_ACCEPTED',project_complete=False,gate_promoted=False,
   historical_supported_lab_baseline=baseline_count,baseline_kind='HISTORICAL_COUNT_NOT_NEW_EXTERNAL_PASSES',new_external_acceptance_passes=0,
   historical_status_counts=STATUS,historical_evidence_items=len(evidence),pinned_recent_items=len(PINS),
   gates=[dict(r,technical_readiness=NOTES.get(r['gate'],('HISTORICAL_DISPOSITION','No new external evidence'))[0],
    current_obligation=NOTES.get(r['gate'],('HISTORICAL_DISPOSITION',r['remaining']))[1]) for r in rows],
   recent_evidence=[dict(path=p,sha256=PINS[p],bytes=len(pinned[p])) for p in sorted(PINS)],
   next_action='OWNER_AUTHORIZED_EXTERNAL_EVIDENCE_REQUIRED')
def role_name(seq):return f'review-{seq:06d}'
def archive_shape(fd,expected):
 req(set(os.listdir(fd))==expected,'archive inventory mismatch')
def snapshot_path(path,identity):
 q=B.privdir(path)
 try:req(B.meta(os.fstat(q))==identity,'archive directory changed')
 finally:os.close(q)
def observation(root,seq,e):
 name=role_name(seq);fd=B.privdir(name,root)
 try:
  identity=B.meta(os.fstat(fd));archive_shape(fd,{'challenge.json','packet'})
  # Path anchored in held archive; packet_binding performs the actual BJ
  # portable re-verification using exact native bundle inspector.
  p=pathlib.Path(f'/proc/self/fd/{root}')/name
  ch,nonce,manifest,mode=L.packet_binding(p/'challenge.json',p/'packet',True)
  req(mode=='PORTABLE_CONTENT' and (ch,nonce,manifest)==(e['challenge_sha256'],e['challenge_nonce'],e['packet_manifest_sha256']),'signed review/evidence mismatch')
  archive_shape(fd,{'challenge.json','packet'});snapshot_path(p,identity)
  return identity
 finally:os.close(fd)
def audit(ledger,pin,checkpoint,archive):
 L.separate(checkpoint,ledger);L.separate(checkpoint,archive)
 with L.locked(ledger) as lfd:
  state=L.scan(lfd,pin);anchor=L.anchor_read(checkpoint);L.anchor_ok(state,anchor)
  afd=B.privdir(archive)
  try:
   ident=B.meta(os.fstat(afd));req(B.ident(os.fstat(afd))!=B.ident(os.fstat(lfd)),'archive must be separate')
   entries=state['entries'];expected={role_name(i) for i in range(1,len(entries)+1)}
   archive_shape(afd,expected)
   identities=[observation(afd,i,e) for i,e in enumerate(entries,1)]
   # Repeat complete content check, not just names or existence.
   req(identities==[observation(afd,i,e) for i,e in enumerate(entries,1)],'archive changed')
   archive_shape(afd,expected);snapshot_path(archive,ident)
   final=L.scan(lfd,pin);req(final['heads']==state['heads'] and final['policy_hash']==state['policy_hash'],'ledger changed')
   req(L.anchor_read(checkpoint)==anchor,'checkpoint changed');L.anchor_ok(final,anchor)
   rows=[dict(sequence=e['sequence'],decision=e['decision'],recorded_verification=e['verification'],independent_recheck='PORTABLE_CONTENT',challenge_sha256=e['challenge_sha256'],packet_manifest_sha256=e['packet_manifest_sha256']) for e in entries]
   return dict(schema=SCHEMA,baseline_commit=BASE,scope='SUPPLIED_ARCHIVE_ONLY',status='ARCHIVE_CONTENT_RECHECKED' if rows else 'EMPTY_ANCHORED_LEDGER',sequence=len(rows),
     head_sha256=state['heads'][-1],reviewed_candidates=sum(e['decision']=='REVIEWED_CANDIDATE' for e in entries),rejected_candidates=sum(e['decision']=='REJECTED_CANDIDATE' for e in entries),
     recorded_origin_reviews=sum(e['verification']=='ORIGIN_NATIVE_RECHECK' for e in entries),origin_rechecks_performed=0,entries=rows,
     independent_human_review_authenticated=False,authenticated_physical_witness=False,gate_promoted=False,dbes_production='NOT_ACCEPTED',project_complete=False)
  finally:os.close(afd)
def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
 m=sub.add_parser('matrix');m.add_argument('--require-production',action='store_true')
 a=sub.add_parser('audit');a.add_argument('ledger',type=pathlib.Path);a.add_argument('--owner-pin',required=True);a.add_argument('--checkpoint',required=True,type=pathlib.Path);a.add_argument('--archive',required=True,type=pathlib.Path);a.add_argument('--require-production',action='store_true')
 a=p.parse_args()
 try:
  result=matrix() if a.cmd=='matrix' else audit(a.ledger,a.owner_pin,a.checkpoint,a.archive)
  sys.stdout.buffer.write(pretty(result));return 3 if a.require_production else 0
 except (OSError,ValueError,KeyError,TypeError,AttributeError,RecursionError,struct.error,subprocess.SubprocessError):
  print('Evidence audit refused; verify pinned sources, trusted owner pin, current checkpoint and complete private archive.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
