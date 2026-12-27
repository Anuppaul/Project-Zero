"""Local synthetic regression for caller-owned options preservation."""
import copy,importlib.metadata as md,json,pathlib,sys,time
import jwt
from jwt import InvalidTokenError
def require(x):
 if not x:raise AssertionError('claims matrix invariant')
def rejected(fn):
 try:fn()
 except InvalidTokenError:return True
 return False
def run(mode):
 expected='2.13.0' if mode=='baseline' else '2.15.0'
 require(mode in ('baseline','candidate') and md.version('pyjwt')==expected)
 if mode=='candidate':
  require(sys.prefix!=sys.base_prefix and pathlib.Path(jwt.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve()))
 now=int(time.time());key=b'synthetic-only-regression-key-32-bytes';other=b'synthetic-only-alternate-key-32-bytes'
 valid={'iss':'lab','aud':'lab','sub':'lab','iat':now-5,'nbf':now-5,'exp':now+600}
 invalid={'expired':dict(valid,exp=now-60),'future_nbf':dict(valid,nbf=now+600),'future_iat':dict(valid,iat=now+600),'wrong_issuer':dict(valid,iss='not-lab'),'wrong_audience':dict(valid,aud='not-lab'),'wrong_subject':dict(valid,sub='not-lab')}
 encode=lambda p,k=key:jwt.encode(p,k,algorithm='HS256')
 good=encode(valid);bad={n:encode(p) for n,p in invalid.items()};bad['wrong_signature']=encode(valid,other)
 endpoints=[('module.decode',jwt.decode),('module.decode_complete',jwt.decode_complete),('instance.decode',jwt.PyJWT().decode),('instance.decode_complete',jwt.PyJWT().decode_complete)]
 rows=[]
 for source,parse in endpoints:
  for target,verify in endpoints:
   for name,t in bad.items():
    # Isolated local diagnostic only; production verification must never reuse
    # an unverified options dictionary or rely on default claim requirements.
    opts={'verify_signature':False};before=copy.deepcopy(opts)
    parse(good,options=opts)
    same=opts==before
    opts['verify_signature']=True
    def verify_token(token,options):
     return verify(token,key,algorithms=['HS256'],options=options,audience='lab',issuer='lab',subject='lab')
    strict={'verify_signature':True,'verify_exp':True,'verify_nbf':True,'verify_iat':True,'verify_aud':True,'verify_iss':True,'verify_sub':True,'require':['exp','iss','aud','sub']}
    fresh_refused=rejected(lambda:verify_token(t,copy.deepcopy(strict)))
    reuse_refused=rejected(lambda:verify_token(t,opts))
    require(fresh_refused)
    require(not rejected(lambda:verify_token(good,copy.deepcopy(strict))))
    rows.append(dict(parse=source,verify=target,case=name,unverified_options_unchanged=same,reused_options_refused_invalid=reuse_refused,fresh_strict_options_refused_invalid=fresh_refused))
 return dict(schema='PZDBES-PYJWT-LOCAL-CLAIMS-MATRIX-1',scope='SYNTHETIC_LOCAL_SIGNED_TOKENS_ONLY',version=expected,cases=rows,test_count=len(rows),caller_options_unchanged_count=sum(r['unverified_options_unchanged'] for r in rows),reused_options_refused_count=sum(r['reused_options_refused_invalid'] for r in rows),fresh_strict_refused_count=sum(r['fresh_strict_options_refused_invalid'] for r in rows),production='NOT_ACCEPTED',fresh_osv_query_performed=False,gate_promoted=False)
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
