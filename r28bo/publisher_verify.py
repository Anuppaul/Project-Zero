"""External exact publisher verification; official Sigstore backend only."""
import argparse,base64,hashlib,importlib.metadata as md,json,pathlib,re,sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'r28bm'))
import dependency_review as D
PROVENANCE_SHA='4997ec42b83bd72c5379b4b1aabeb3fa440947e3dbd6a0bd36788bfa836f0ace'
PROVENANCE_SIZE=10005
REPO='https://github.com/certifi/python-certifi'
REF='refs/tags/2026.10.19'
WORKFLOW=REPO+'/.github/workflows/release.yml@'+REF
ISSUER='https://token.actions.githubusercontent.com'
RUN=REPO+'/actions/runs/39357569427/attempts/1'
PREDICATE='https://docs.pypi.org/attestations/publish/v1'
SCHEMA='PZDBES-PYPI-PUBLISHER-VERIFICATION-1'
require=D.require
def exact(d,ks):require(type(d) is dict and set(d)==set(ks),'schema')
def json_unique(raw):
 def pairs(items):
  out={}
  for k,v in items:
   require(k not in out,'duplicate JSON member');out[k]=v
  return out
 return json.loads(raw,object_pairs_hook=pairs)
def b64(value):
 require(type(value) is str,'base64 type')
 b=base64.b64decode(value,validate=True)
 require(base64.b64encode(b).decode('ascii')==value,'base64 canonical')
 return b
def shape(raw):
 require(len(raw)==PROVENANCE_SIZE and D.digest(raw)==PROVENANCE_SHA,'provenance pin mismatch')
 p=json_unique(raw);exact(p,('attestation_bundles','version'))
 require(type(p['version']) is int and p['version']==1 and type(p['attestation_bundles']) is list and len(p['attestation_bundles'])==1,'provenance cardinality')
 bundle=p['attestation_bundles'][0];exact(bundle,('publisher','attestations'))
 require(bundle['publisher']==dict(kind='GitHub',repository='certifi/python-certifi',workflow='release.yml',environment='release'),'publisher metadata')
 require(type(bundle['attestations']) is list and len(bundle['attestations'])==1,'attestation cardinality')
 a=bundle['attestations'][0];exact(a,('envelope','verification_material','version'))
 require(type(a['version']) is int and a['version']==1,'attestation version')
 envelope=a['envelope'];exact(envelope,('signature','statement'))
 statement=json_unique(b64(envelope['statement']))
 require(statement==dict(_type='https://in-toto.io/Statement/v1',subject=[dict(name=D.WHEEL_NAME,digest=dict(sha256=D.WHEEL_SHA))],predicateType=PREDICATE,predicate=None),'exact publish statement')
 require(0<len(b64(envelope['signature']))<=256,'signature shape')
 material=a['verification_material'];exact(material,('certificate','transparency_entries'))
 certificate=b64(material['certificate']);require(0<len(certificate)<=8192,'certificate shape')
 entries=material['transparency_entries'];require(type(entries) is list and len(entries)==1,'transparency cardinality')
 t=entries[0];require(t['logIndex']=='3329688076' and t['integratedTime']=='1792463053' and t['kindVersion']=={'kind':'dsse','version':'0.0.1'} and bool(t['inclusionProof']) and bool(t['inclusionPromise']),'transparency shape')
 return dict(provenance_sha256=D.digest(raw),provenance_bytes=len(raw),publisher_metadata=bundle['publisher'],certificate_sha256=D.digest(certificate),transparency_log_index=t['logIndex'],integrated_time_unix=t['integratedTime'],predicate_type=PREDICATE,artifact_name=D.WHEEL_NAME,artifact_sha256=D.WHEEL_SHA)
def versions():
 inv=json_unique((ROOT/'r28bn/attestation-tool-inventory.json').read_bytes())
 require(len(inv['packages'])==29,'tool inventory cardinality')
 for x in inv['packages']:require(md.version(x['name'])==x['version'],'verification tool version mismatch')
 return dict(pypi_attestations=md.version('pypi-attestations'),sigstore=md.version('sigstore'),cryptography=md.version('cryptography'),recorded_tool_packages=len(inv['packages']))
def policy(commit=D.UPSTREAM,ref=REF):
 from sigstore.verify import policy as P
 # All fixed expectations are local, not derived from untrusted provenance.
 return P.AllOf([
  P.Identity(identity=WORKFLOW,issuer=ISSUER),P.OIDCIssuerV2(ISSUER),
  P.OIDCSourceRepositoryURI(REPO),P.OIDCSourceRepositoryRef(ref),P.OIDCSourceRepositoryDigest(commit),
  P.OIDCBuildSignerURI(WORKFLOW),P.OIDCBuildSignerDigest(D.UPSTREAM),
  P.OIDCBuildConfigURI(WORKFLOW),P.OIDCBuildConfigDigest(D.UPSTREAM),
  P.OIDCRunnerEnvironment('github-hosted'),P.OIDCBuildTrigger('push'),
  P.OIDCRunInvocationURI(RUN),P.OIDCSourceRepositoryVisibility('public')])
def load_real(raw):
 from pypi_attestations import Provenance
 a=Provenance.model_validate_json(raw)
 require(len(a.attestation_bundles)==1 and len(a.attestation_bundles[0].attestations)==1,'parsed bundle')
 return a.attestation_bundles[0].attestations[0]
def distribution(wheel_raw):
 from pypi_attestations import Distribution
 D.wheel_members(wheel_raw,D.WHEEL_SHA,D.SOURCE_SHA,D.SOURCE_SIZE)
 return Distribution(name=D.WHEEL_NAME,digest=D.digest(wheel_raw))
def verify(wheel_path,provenance_path):
 require(wheel_path.name==D.WHEEL_NAME,'wheel filename')
 wheel=D.read_regular(wheel_path,D.CAP);raw=D.read_regular(provenance_path,262144)
 fields=shape(raw);tool=versions();dist=distribution(wheel);a=load_real(raw)
 # Production Sigstore trust and online TUF mode, no offline/staging flag.
 predicate,payload=a.verify(policy(),dist,staging=False,offline=False)
 require(predicate==PREDICATE and payload is None,'verified publish predicate')
 return dict(schema=SCHEMA,scope='EXACT_PUBLISHED_WHEEL_ATTESTATION',status='PUBLISHER_ATTESTATION_VERIFIED',
  **fields,tool_versions=tool,certificate_identity=WORKFLOW,oidc_issuer=ISSUER,repository=REPO,source_commit=D.UPSTREAM,source_ref=REF,run_invocation=RUN,
  trust_mode='PRODUCTION_ONLINE_REQUESTED',publisher_attestation_independently_verified=True,independent_wheel_verified=True,
  installation_authorization_verified=False,dependency_gate='BLOCKED',gate_promoted=False,production='NOT_ACCEPTED',project_complete=False)
def main():
 p=argparse.ArgumentParser();p.add_argument('wheel',type=pathlib.Path);p.add_argument('--provenance',type=pathlib.Path,default=ROOT/'r28bo/provenance.json');p.add_argument('--require-external',action='store_true');a=p.parse_args()
 try:
  o=verify(a.wheel,a.provenance);sys.stdout.buffer.write(D.pretty(o));return 3 if a.require_external else 0
 except Exception: # external dependency, network, policy or input failure: never emit success
  print('Publisher verification refused: check exact inputs, pinned verifier environment and production trust connectivity.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
