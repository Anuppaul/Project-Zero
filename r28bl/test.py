"""Only lab keys and synthetic private-Xorg candidate assertions."""
if not __debug__:raise RuntimeError('Assertions required')
import contextlib,importlib.util,io,json,os,pathlib,shutil,subprocess as sp,sys,tempfile
import evidence_audit as A
L,B=A.L,A.B
spec=importlib.util.spec_from_file_location('bk_test',A.ROOT/'r28bk/test.py')
BK=importlib.util.module_from_spec(spec);spec.loader.exec_module(BK)
def refused(f):
 try:f()
 except (ValueError,OSError,TypeError,KeyError,sp.SubprocessError):return
 raise AssertionError('unexpected admission')
def main(report):
 rows=[]
 def ok(s):rows.append(s)
 m=A.matrix();assert A.pretty(m)==(A.ROOT/'r28bl/readiness.json').read_bytes()
 old=json.loads((A.ROOT/'r28ab/gate-audit.json').read_bytes())
 assert all({k:r[k] for k in oldrow}==oldrow for r,oldrow in zip(m['gates'],old['gates']))
 assert len(m['gates'])==27 and m['historical_supported_lab_baseline']==2993 and m['new_external_acceptance_passes']==0
 ok('27 historical gate rows and dispositions preserved; 26 evidence files and ten recent pins read and verified')
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp);t.chmod(0o700);root=t/'repo';root.mkdir()
  for p in set(A.PINS)|{e['path'] for e in old['evidence']}:
   dst=root/p;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(A.ROOT/p,dst)
  assert A.matrix(root)==m
  q=root/'r28bk/tests.txt';raw=q.read_bytes();q.write_bytes(raw+b' ');refused(lambda:A.matrix(root));q.write_bytes(raw)
  q=root/'r28aa/summary-report.receipt';raw=q.read_bytes();q.write_bytes(raw[:-1]);refused(lambda:A.matrix(root));q.write_bytes(raw)
  q.unlink();q.symlink_to(A.ROOT/'r28aa/summary-report.receipt');refused(lambda:A.matrix(root));q.unlink();q.write_bytes(raw)
  ok('historical repository mutation, wrong size and symlink substitution rejected')
  real=L.verify;seen=[]
  def capture(ledger,pin,checkpoint):
   v=real(ledger,pin,checkpoint)
   if ledger.name=='ledger' and v['sequence']==0 and 'zero' not in seen:
    seen.append('zero');archive=ledger.parent/'empty-archive';archive.mkdir(mode=0o700)
    result=A.audit(ledger,pin,checkpoint,archive)
    assert result['status']=='EMPTY_ANCHORED_LEDGER' and result['reviewed_candidates']==0 and not result['gate_promoted']
    ok('genesis can be audited only as empty; never a reviewed or accepted candidate')
   if ledger.name=='ledger' and v['sequence']==2 and 'two' not in seen:
    seen.append('two');base=ledger.parent;archive=base/'archive';archive.mkdir(mode=0o700)
    for i,c,p in ((1,'challenge.json','packet'),(2,'challenge2.json','packet2')):
     dst=archive/A.role_name(i);dst.mkdir(mode=0o700)
     shutil.copy2(base/c,dst/'challenge.json');shutil.copytree(base/p,dst/'packet')
    def audit():return A.audit(ledger,pin,checkpoint,archive)
    out=audit()
    assert out['sequence']==2 and out['reviewed_candidates']==out['rejected_candidates']==1
    assert out['recorded_origin_reviews']==1 and out['origin_rechecks_performed']==0
    assert [r['independent_recheck'] for r in out['entries']]==['PORTABLE_CONTENT']*2
    assert not out['gate_promoted'] and not out['authenticated_physical_witness'] and not out['project_complete']
    ok('actual private Xorg lab evidence through complete two-entry archive; rejected decision retained, origin claim not upgraded')
    # Every entry needs one exact challenge and one packet.
    second=archive/A.role_name(2);first=archive/A.role_name(1);hidden=base/'hidden'
    second.rename(hidden);refused(audit);hidden.rename(second)
    junk=archive/'junk';junk.mkdir(mode=0o700);refused(audit);junk.rmdir()
    c=second/'challenge.json';raw=c.read_bytes();c.unlink();refused(audit);L.write_path(c,raw)
    junk=second/'extra';junk.touch(mode=0o600);refused(audit);junk.unlink()
    first.rename(hidden);second.rename(first);hidden.rename(second);refused(audit)
    second.rename(hidden);first.rename(second);hidden.rename(first)
    assert audit()==out
    ok('missing, extra, missing role and swapped archive entries fail closed')
    c=second/'challenge.json';raw=c.read_bytes();c.write_bytes((first/'challenge.json').read_bytes());refused(audit);c.write_bytes(raw)
    q=second/'packet'/'summary.json';raw=q.read_bytes();q.write_bytes(raw+b' ');refused(audit);q.write_bytes(raw)
    c.chmod(0o644);refused(audit);c.chmod(0o600)
    c.rename(hidden);c.symlink_to(hidden);refused(audit);c.unlink();hidden.rename(c)
    second.rename(hidden);second.symlink_to(hidden,target_is_directory=True);refused(audit);second.unlink();hidden.rename(second)
    assert audit()==out
    ok('challenge substitution, corrupted packet, public permissions and symlink evidence refused')
    refused(lambda:A.audit(ledger,'0'*64,checkpoint,archive))
    refused(lambda:A.audit(ledger,pin,base/'anchor1.json',archive))
    refused(lambda:A.audit(ledger,pin,checkpoint,ledger))
    ok('wrong trust pin, stale checkpoint and ledger-as-archive refusal')
    # Valid cryptographic chain with intentionally wrong digest, signed by
    # ephemeral lab reviewer and owner: inventory cannot rely on signatures alone.
    forged=base/'forged';shutil.copytree(ledger,forged)
    ep=forged/L.filename(2);doc=json.loads(ep.read_bytes());doc['payload']['challenge_sha256']='f'*64
    with L.locked(forged) as fd:s=L.scan(fd,pin)
    ep.write_bytes(L.line(L.signed('review',doc['payload'],L.private(base/'reviewer.key'),s['policy']['reviewer_public'])))
    with L.locked(forged) as fd:s=L.scan(fd,pin)
    anch=base/'forged-anchor.json';L.write_path(anch,L.line(L.signed('checkpoint',L.checkpoint_body(s,2),L.private(base/'owner.key'),s['policy']['owner_public'])))
    assert real(forged,pin,anch)['sequence']==2
    refused(lambda:A.audit(forged,pin,anch,archive))
    ok('valid signatures over false evidence binding accepted by chain parser but refused by complete archive audit')
    cmd=[sys.executable,'-B',str(A.ROOT/'r28bl/evidence_audit.py'),'audit',str(ledger),'--owner-pin',pin,'--checkpoint',str(checkpoint),'--archive',str(archive),'--require-production']
    p=sp.run(cmd,capture_output=True,timeout=30);assert p.returncode==3 and not p.stderr and json.loads(p.stdout)==out
    cmd[cmd.index('--owner-pin')+1]='0'*64
    p=sp.run(cmd,capture_output=True,timeout=30);assert p.returncode==1 and not p.stdout
    ok('valid full audit strict exit three; invalid audit exit one with no success output')
   return v
  try:
   L.verify=capture
   with contextlib.redirect_stdout(io.StringIO()):BK.main(t/'prior.txt')
  finally:L.verify=real
  assert seen==['zero','two'] and (t/'prior.txt').read_bytes()==(A.ROOT/'r28bk/tests.txt').read_bytes()
  ok('all nine prior signed-ledger groups and twelve nested BJ groups retain exact transcripts')
  p=sp.run([sys.executable,'-B',str(A.ROOT/'r28bl/evidence_audit.py'),'matrix','--require-production'],capture_output=True,timeout=10)
  assert p.returncode==3 and not p.stderr and p.stdout==A.pretty(m)
  ok('deterministic readiness matrix strict exit three; no external or production acceptance')
 report.write_text('\n'.join(rows)+'\n')
 print('\n'.join(rows),flush=True)
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
