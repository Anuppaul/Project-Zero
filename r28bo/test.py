"""Offline recorded-evidence tests and optional real online Sigstore negatives."""
if not __debug__:raise RuntimeError('Assertions required')
import base64,json,pathlib,subprocess as sp,sys,tempfile
import publisher_verify as P
D=P.D
def refused(f):
 try:f()
 except (ValueError,OSError,TypeError,KeyError):return
 raise AssertionError('unexpected admission')
def main(report,wheel=None):
 rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 root=P.ROOT/'r28bo';raw=(root/'provenance.json').read_bytes();fields=P.shape(raw);record=P.json_unique((root/'publisher-observation.json').read_bytes())
 assert all(record[k]==v for k,v in fields.items()) and record['publisher_attestation_independently_verified'] and record['independent_wheel_verified']
 assert not record['installation_authorization_verified'] and not record['gate_promoted'] and not record['project_complete']
 ok('exact captured public provenance pin, subject, publisher and recorded verified result agree; no gate promotion')
 for b in (raw+b' ',raw[:-1],bytes([raw[0]^1])+raw[1:]):
  refused(lambda:P.shape(b))
 refused(lambda:P.json_unique(b'{"x":1,"x":2}'))
 refused(lambda:P.b64('YQ'))
 ok('provenance mutation, truncation, duplicate JSON and ambiguous base64 refused')
 tag=P.json_unique((root/'tag-observation.json').read_bytes());cli=P.json_unique((root/'official-cli-observation.json').read_bytes())
 assert tag['commit']==record['source_commit']==D.UPSTREAM and tag['ref']==P.REF and tag['github_tag_signature_verified'] is False and tag['github_tag_signature_reason']=='bad_cert'
 assert cli['process_exit']==0 and cli['artifact_sha256']==D.WHEEL_SHA and cli['provenance_sha256']==P.PROVENANCE_SHA and cli['offline'] is False and cli['staging'] is False and cli['repository']==P.REPO
 ok('official CLI success and matching upstream tag target recorded separately from unverified Git tag signature')
 with tempfile.TemporaryDirectory() as tmp:
  path=pathlib.Path(tmp)/D.WHEEL_NAME;path.write_bytes(b'not a wheel')
  p=sp.run([sys.executable,'-B',str(root/'publisher_verify.py'),str(path),'--require-external'],capture_output=True,timeout=10)
  assert p.returncode==1 and p.stderr and not p.stdout
 ok('non-published artifact CLI refuses without success output')
 if wheel is not None:
  from pypi_attestations import Distribution,VerificationError,ConversionError
  from sigstore.errors import VerificationError as SigError
  assert P.verify(wheel,root/'provenance.json')==record
  ok('actual published wheel and exact source-commit/ref/workflow publisher policy verified online')
  a=P.load_real(raw);d=P.distribution(D.read_regular(wheel,D.CAP))
  def crypto_refused(fn,label):
   try:fn()
   except (VerificationError,ConversionError,SigError) as e:
    # Connectivity error is not a cryptographic negative result.
    msg=str(e).lower()
    assert not any(x in msg for x in ('dns','name resolution','connection refused','timed out','timeout','network'))
    assert any(x in msg for x in label),str(e)
    return
   raise AssertionError('unexpected crypto admission')
  crypto_refused(lambda:a.verify(P.policy(commit='0'*40),d,staging=False,offline=False),('oidcsourcerepositorydigest does not match',))
  crypto_refused(lambda:a.verify(P.policy(ref='refs/tags/wrong'),d,staging=False,offline=False),('oidcsourcerepositoryref does not match',))
  ok('actual signed certificate rejected under wrong expected source commit and tag')
  wrong=Distribution(name=D.WHEEL_NAME,digest='0'*64)
  crypto_refused(lambda:a.verify(P.policy(),wrong,staging=False,offline=False),('subject does not match distribution digest',))
  changed=P.json_unique(raw);e=changed['attestation_bundles'][0]['attestations'][0]['envelope'];s=base64.b64decode(e['signature']);e['signature']=base64.b64encode(bytes([s[0]^1])+s[1:]).decode('ascii')
  bad=P.load_real(D.pretty(changed))
  crypto_refused(lambda:bad.verify(P.policy(),d,staging=False,offline=False),('signature','entry','bundle','verification','inclusion'))
  ok('actual signed attestation rejected with wrong artifact subject and corrupted signature')
  p=sp.run([sys.executable,'-B',str(root/'publisher_verify.py'),str(wheel),'--require-external'],capture_output=True,timeout=90)
  assert p.returncode==3 and not p.stderr and json.loads(p.stdout)==record
  ok('valid strict publisher verification exits three; installation authorization and production still pending')
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]) if len(sys.argv)==3 else None)
