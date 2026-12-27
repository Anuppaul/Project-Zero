"""Offline verifier for exact authorized candidate OSV capture."""
import argparse,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'r28bq'))
import screen as B
D=B.D
require=B.require
# This file is executed or imported under a distinct module name in tests.
def candidate_query(closure,baseline):
 require(closure['schema']=='PZDBES-CANDIDATE-CLOSURE-1' and closure['package_count']==29 and closure['all_active_specifiers_satisfied'],'candidate scope')
 p=closure['packages'];old={x['package']['name']:x['version'] for x in baseline['queries']};new={x['name']:x['version'] for x in p}
 require(len(old)==len(new)==len(p)==len(baseline['queries'])==29 and old.keys()==new.keys(),'candidate inventory coverage')
 require({n:(old[n],new[n]) for n in old if old[n]!=new[n]}=={'mcp':('1.29.0','1.30.0'),'pyjwt':('2.13.0','2.15.0')},'exact changed versions')
 return {'queries':[{'package':{'ecosystem':'PyPI','name':x['name']},'version':x['version']} for x in p]}
def inspect(request,response,expected):
 require(request==expected and set(request)=={'queries'},'request differs from exact authorized inventory')
 require(type(response) is dict and set(response)=={'results'} and type(response['results']) is list and len(response['results'])==len(expected['queries'])==29,'result coverage')
 out=[]
 for q,r in zip(request['queries'],response['results']):
  require(type(r) is dict and set(r)<= {'vulns','next_page_token'} and r.get('next_page_token','')=='','incomplete or malformed batch')
  vs=r.get('vulns',[]);require(type(vs) is list and len(vs)<=1000,'reference shape')
  seen=set()
  for x in vs:
   require(type(x) is dict and set(x)=={'id','modified'} and B.ident(x['id']) and x['id'] not in seen,'reference shape')
   B.stamp(x['modified']);seen.add(x['id'])
  out.append(dict(name=q['package']['name'],version=q['version'],advisory_references=sorted(seen)))
 return out
def verify_capture(folder,prior,closure,historical):
 reqraw=D.read_regular(folder/'request.json',B.CAP);respraw=D.read_regular(folder/'response.json',B.CAP);cap=B.decode(D.read_regular(folder/'capture.json',B.CAP))
 require(cap['schema']=='PZDBES-CANDIDATE-OSV-HTTP-CAPTURE-1' and cap['http_status']==200 and cap['endpoint']=='https://api.osv.dev/v1/querybatch' and cap['queried_packages']==29 and cap['request_fields']==['package.ecosystem','package.name','version'] and cap['request_sha256']==D.digest(reqraw) and cap['response_sha256']==D.digest(respraw),'capture consistency')
 expected=candidate_query(closure,B.query());rows=inspect(B.decode(reqraw),B.decode(respraw),expected)
 count=sum(len(x['advisory_references']) for x in rows)
 require(prior['queried_packages']==29 and prior['advisory_reference_count']==34 and prior['alias_group_count']==20 and historical['historical_references']==34 and historical['groups_all_references_past_fixed_events']==19 and historical['groups_no_complete_recorded_fixed_event']==1 and not historical['fresh_osv_query_performed'],'historical evidence')
 # Captured clean-result verifier refuses a new nonempty response instead of
 # silently treating advisory details or aliases as independently verified.
 require(count==0,'nonempty candidate result requires advisory detail review')
 return dict(schema='PZDBES-CANDIDATE-OSV-SCREEN-1',scope='CAPTURED_AUTHORIZED_CANDIDATE_PYPI_VERSION_SCREEN',candidate_packages=29,results_complete=True,candidate_advisory_reference_count=0,candidate_packages_with_returned_references=0,baseline_advisory_reference_count=34,baseline_alias_group_count=20,historical_groups_without_complete_fixed_event=1,candidate_screen='NO_ADVISORY_REFERENCES_RETURNED',fresh_osv_query_performed=True,packages=rows,managed_candidate_deployed=False,comprehensive_security_verified=False,installation_authorization_verified=False,dependency_gate='BLOCKED',gate_promoted=False,production='NOT_ACCEPTED',project_complete=False)
def run(folder):
 prior=B.run(ROOT/'r28bq')
 require(prior==B.decode((ROOT/'r28bq/observation.json').read_bytes()),'baseline replay')
 closure=B.decode((ROOT/'r28br/closure.json').read_bytes())
 historical=B.decode((ROOT/'r28bs-a/observation.json').read_bytes())
 return verify_capture(folder,prior,closure,historical)
def main():
 p=argparse.ArgumentParser();p.add_argument('folder',type=pathlib.Path);p.add_argument('--require-external',action='store_true');a=p.parse_args()
 try:sys.stdout.buffer.write(D.pretty(run(a.folder)));return 3 if a.require_external else 0
 except Exception:
  print('Candidate evidence refused: incomplete, inconsistent or nonempty unreviewed results.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
