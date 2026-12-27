import copy,importlib.util,json,pathlib,subprocess,sys,tempfile
P=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('candidate_screen',P/'screen.py')
S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)
def check(ok):
 if not ok:raise AssertionError('test failed')
def refuse(f):
 try:f()
 except (ValueError,TypeError,KeyError,OSError):return
 raise AssertionError('unexpected admission')
def main():
 logs=[]
 def done(s):logs.append('PASS '+s)
 q=S.B.decode((P/'request.json').read_bytes());r=S.B.decode((P/'response.json').read_bytes());c=S.B.decode((S.ROOT/'r28br/closure.json').read_bytes());base=S.B.query();exp=S.candidate_query(c,base)
 o=S.run(P);check(o==S.B.decode((P/'observation.json').read_bytes()))
 check(o['candidate_packages']==29 and o['candidate_advisory_reference_count']==0 and o['results_complete'] and o['baseline_advisory_reference_count']==34 and o['baseline_alias_group_count']==20)
 done('actual HTTP capture and all 29 exact candidate results; zero returned references')
 bad=copy.deepcopy(q);bad['queries'][0]['version']='0';refuse(lambda:S.inspect(bad,r,exp))
 bad=copy.deepcopy(q);bad['queries'].reverse();refuse(lambda:S.inspect(bad,r,exp))
 bad=copy.deepcopy(q);bad['queries'][0]['path']='private';refuse(lambda:S.inspect(bad,r,exp))
 badc=copy.deepcopy(c);badc['packages'][0]['version']='0';refuse(lambda:S.candidate_query(badc,base))
 done('wrong version, ordering, extra query data and changed unauthorized inventory refused')
 for bad in ({'results':r['results'][:-1]},{'results':r['results']+[{}]},{'results':r['results'],'extra':1}):refuse(lambda:S.inspect(q,bad,exp))
 done('missing/extra result coverage and unknown response fields refused')
 for invalid in [{'next_page_token':'next'},{'next_page_token':False},{'vulns':None},{'unknown':[]}]:
  bad=copy.deepcopy(r);bad['results'][0]=invalid;refuse(lambda:S.inspect(q,bad,exp))
 done('pagination, malformed token, malformed vulnerability list and unknown result field refused')
 bad=copy.deepcopy(r);bad['results'][0]={'vulns':[{'id':'GHSA-TEST-1','modified':'2026-12-01T00:00:00Z'}]}
 rows=S.inspect(q,bad,exp);check(rows[0]['advisory_references']==['GHSA-TEST-1'])
 dup=copy.deepcopy(bad);dup['results'][0]['vulns']*=2;refuse(lambda:S.inspect(q,dup,exp))
 done('nonempty references retained by parser; duplicate reference refused')
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp)
  for n in ('request.json','response.json','capture.json'):(t/n).write_bytes((P/n).read_bytes())
  (t/'response.json').write_text(json.dumps(bad));refuse(lambda:S.run(t))
  cap=S.B.decode((t/'capture.json').read_bytes());cap['response_sha256']=S.D.digest((t/'response.json').read_bytes());(t/'capture.json').write_text(json.dumps(cap));refuse(lambda:S.run(t))
  (t/'response.json').write_bytes((P/'response.json').read_bytes());cap['response_sha256']=S.D.digest((t/'response.json').read_bytes());cap['http_status']=500;(t/'capture.json').write_text(json.dumps(cap));refuse(lambda:S.run(t))
 done('changed capture hash, rehashed nonempty unreviewed result and unsuccessful HTTP refused')
 refuse(lambda:S.B.decode(b'{"results":[],"results":[]}'))
 check(not o['gate_promoted'] and not o['managed_candidate_deployed'] and not o['comprehensive_security_verified'] and o['dependency_gate']=='BLOCKED' and o['production']=='NOT_ACCEPTED')
 done('duplicate JSON refusal and scoped screen without deployment or production promotion')
 z=subprocess.run([sys.executable,'-B',str(P/'screen.py'),str(P),'--require-external'],capture_output=True)
 check(z.returncode==3 and z.stdout==(P/'observation.json').read_bytes())
 done('strict external gate exit 3 even with completed authorized scan')
 pathlib.Path(sys.argv[1]).write_text('\n'.join(logs)+'\n')
if __name__=='__main__':main()
