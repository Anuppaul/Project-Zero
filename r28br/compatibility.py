"""Offline candidate tests: synthetic credentials only; no HTTP or remote service."""
import importlib.metadata as md,json,pathlib,sys,time
import jwt
from jwt import InvalidTokenError
ROOT=pathlib.Path(__file__).resolve().parent.parent
def check(ok,msg):
 if not ok:raise AssertionError(msg)
def refuses(fn):
 try:fn()
 except InvalidTokenError:return True
 return False
def tokens():
 key=b'local-synthetic-test-key-not-a-production-secret-32'
 now=int(time.time())
 valid={'iss':'lab-issuer','aud':'lab-audience','sub':'lab-subject','iat':now-30,'nbf':now-30,'exp':now+360}
 def sign(p,key=key):return jwt.encode(p,key,algorithm='HS256')
 def verify(t):
  # Never reuse a mutable options object; no unverified decode in this path.
  return jwt.decode(t,key,algorithms=['HS256'],issuer='lab-issuer',audience='lab-audience',subject='lab-subject',
                    options={'verify_signature':True,'verify_exp':True,'verify_nbf':True,'verify_iat':True,'verify_aud':True,'verify_iss':True,'verify_sub':True,'require':['exp','iss','aud','sub']})
 check(verify(sign(valid))==valid,'valid signed claims')
 cases={
  'expired':sign(dict(valid,exp=now-60)),
  'not_yet_valid':sign(dict(valid,nbf=now+600)),
  'wrong_audience':sign(dict(valid,aud='other')),
  'wrong_issuer':sign(dict(valid,iss='other')),
  'wrong_subject':sign(dict(valid,sub='other')),
  'missing_expiry':sign({k:v for k,v in valid.items() if k!='exp'}),
  'wrong_signing_key':sign(valid,b'other-local-synthetic-signing-key-32-bytes')}
 result={k:refuses(lambda:verify(t)) for k,t in cases.items()}
 check(all(result.values()),'explicit signed claim verification')
 # Diagnostic only, not a runtime or mitigation wrapper: check whether a
 # caller-owned options dict is changed by an intentionally unverified parse.
 opts={'verify_signature':False};before=opts.copy()
 jwt.decode(sign(valid),options=opts)
 return dict(valid_claims_accepted=True,invalid_cases_refused=result,caller_options_unchanged_after_unverified_parse=opts==before,mitigation_scope='fresh strict options; no unverified parse in verification path')
def main():
 mode=sys.argv[1];result={'schema':'PZDBES-CANDIDATE-CLAIM-TEST-1','jwt_version':md.version('pyjwt'),'claim_tests':tokens()}
 if mode=='candidate':
  import mcp,certifi
  check(sys.prefix!=sys.base_prefix,'not venv')
  site=pathlib.Path(sys.prefix).resolve()
  ds={d.metadata['Name'].lower().replace('_','-'):d.version for d in md.distributions()}
  check(len(ds)==29 and ds['mcp']=='1.30.0' and ds['pyjwt']=='2.15.0','candidate closure')
  for module in (mcp,jwt,certifi):check(pathlib.Path(module.__file__).resolve().is_relative_to(site),'managed import')
  check(pathlib.Path(certifi.where()).resolve().is_relative_to(site),'not isolated bundle')
  result.update(mcp_version=ds['mcp'],isolated_distribution_count=len(ds),candidate_imports_from_venv=True)
 elif mode!='baseline':raise ValueError('mode')
 print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
