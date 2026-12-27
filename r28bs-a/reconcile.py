"""Compare the exact isolated candidate with previously captured OSV data only."""
import argparse, pathlib,sys
from packaging.version import Version
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'r28bq'))
import screen as S
D=S.D
require=S.require
def get(path):return S.decode(D.read_regular(path,S.CAP))
def branches(advisory,name):
 out=[]
 for a in advisory['affected']:
  p=a['package']
  if p['ecosystem']!='PyPI' or p['name'].lower()!=name.lower():continue
  listed=a.get('versions',[])
  require(type(listed) is list and len(listed)<=10000,'version list')
  ls={Version(v) for v in listed}
  ranges=a.get('ranges',[])
  require(type(ranges) is list and 1<=len(ranges)<=100,'missing or unsupported ranges')
  for r in ranges:
   require(r['type']=='ECOSYSTEM','unsupported range type')
   e=r['events'];require(len(e)==2 and set(e[0])=={'introduced'} and len(e[1])==1,'unsupported range events')
   lo=e[0]['introduced'];kind,hi=next(iter(e[1].items()));require(kind in ('fixed','last_affected'),'unknown range endpoint')
   low=None if lo=='0' else Version(lo);high=Version(hi)
   require(low is None or (low<high if kind=='fixed' else low<=high),'inverted affected range')
   out.append((low,kind,high,ls))
 require(out,'no exact PyPI package')
 return out
def inside(v,branch):
 lo,kind,hi,ls=branch
 return (lo is None or lo<=v) and (v<hi if kind=='fixed' else v<=hi)
def compare(advisory,name,old,new):
 old,new=Version(old),Version(new)
 require(new>=old,'downgrade outside contract')
 bs=branches(advisory,name)
 historically=[b for b in bs if inside(old,b) and old in b[3]]
 require(len(historically)==1,'historical match not unique')
 selected=historically[0]
 # Explicit affected version membership OR an affected range is enough to block.
 # Never assume that crossing a fix on one branch avoids a different branch.
 affected=any(inside(new,b) or new in b[3] for b in bs)
 if affected:status='WITHIN_CAPTURED_AFFECTED_RANGE_OR_LIST'
 elif selected[1]=='fixed' and new>=selected[2]:status='PAST_RECORDED_FIXED_EVENT'
 elif selected[1]=='last_affected' and new>selected[2]:status='PAST_LAST_AFFECTED_NO_FIXED_EVENT'
 else:status='OUTSIDE_CAPTURED_RANGE_WITHOUT_FIX_EVIDENCE'
 return dict(status=status,matching_historical_endpoint=selected[1],historical_endpoint_version=str(selected[2]),all_package_ranges_checked=len(bs),candidate_explicitly_listed=any(new in b[3] for b in bs))
def evaluate(prior,closure,details):
 require(prior['schema']=='PZDBES-OSV-SCREEN-1' and prior['advisory_reference_count']==34 and prior['alias_group_count']==20,'prior schema')
 require(closure['schema']=='PZDBES-CANDIDATE-CLOSURE-1' and closure['package_count']==29 and closure['all_active_specifiers_satisfied'] and closure['osv_candidate_screen']=='NOT_QUERIED_AUTHORIZATION_REQUIRED','candidate scope')
 old={p['name']:p['version'] for p in prior['packages']};new={p['name']:p['version'] for p in closure['packages']}
 require(len(old)==len(new)==len(prior['packages'])==len(closure['packages'])==29 and old.keys()==new.keys(),'inventory coverage')
 require({n:(old[n],new[n]) for n in old if old[n]!=new[n]}=={'mcp':('1.29.0','1.30.0'),'pyjwt':('2.13.0','2.15.0')},'unexpected candidate version')
 rows=[];used=set();groups=[]
 for p in prior['packages']:
  n=p['name'];records={}
  for r in p['details']:
   i=r['id'];require(i in details and i not in used and D.digest(details[i])==r['detail_sha256'],'detail coverage')
   used.add(i);a=S.decode(details[i]);require(a['id']==i and not a.get('withdrawn'),'advisory identity')
   rec=dict(id=i,package=n,baseline=old[n],candidate=new[n],**compare(a,n,old[n],new[n]))
   rows.append(rec);records[i]=rec
  seen=set()
  for g in p['groups']:
   ids=g['references'];require(ids and not seen.intersection(ids) and set(ids)<=records.keys(),'group coverage');seen.update(ids)
   statuses={records[i]['status'] for i in ids}
   if 'WITHIN_CAPTURED_AFFECTED_RANGE_OR_LIST' in statuses:status='HISTORICAL_AFFECTED'
   elif statuses=={'PAST_RECORDED_FIXED_EVENT'}:status='ALL_REFERENCES_PAST_FIXED_EVENTS'
   else:status='NO_COMPLETE_RECORDED_FIXED_EVENT'
   groups.append(dict(package=n,references=ids,status=status))
  require(seen==records.keys(),'incomplete alias groups')
 require(used==details.keys() and len(rows)==34 and len(groups)==20,'advisory coverage')
 return dict(schema='PZDBES-HISTORICAL-CANDIDATE-RECONCILIATION-1',scope='OFFLINE_PREVIOUS_CAPTURE_ONLY',candidate_packages=29,historical_references=34,historical_alias_groups=20,reference_fixed_event_passed=sum(r['status']=='PAST_RECORDED_FIXED_EVENT' for r in rows),reference_past_last_affected_no_fixed=sum(r['status']=='PAST_LAST_AFFECTED_NO_FIXED_EVENT' for r in rows),reference_still_within_captured_range=sum(r['status']=='WITHIN_CAPTURED_AFFECTED_RANGE_OR_LIST' for r in rows),groups_all_references_past_fixed_events=sum(g['status']=='ALL_REFERENCES_PAST_FIXED_EVENTS' for g in groups),groups_no_complete_recorded_fixed_event=sum(g['status']=='NO_COMPLETE_RECORDED_FIXED_EVENT' for g in groups),groups_historical_affected=sum(g['status']=='HISTORICAL_AFFECTED' for g in groups),references=rows,groups=groups,fresh_osv_query_performed=False,new_candidate_advisory_count=None,remediation_verified=False,dependency_gate='BLOCKED',gate_promoted=False,production='NOT_ACCEPTED',project_complete=False)
def run():
 p=ROOT/'r28bq';prior=S.run(p);require(prior==get(p/'observation.json'),'prior replay')
 return evaluate(prior,get(ROOT/'r28br/closure.json'),S.archive(p/'advisories.json.gz'))
def main():
 p=argparse.ArgumentParser();p.add_argument('--require-external',action='store_true');a=p.parse_args()
 try:sys.stdout.buffer.write(D.pretty(run()));return 3 if a.require_external else 0
 except Exception:
  print('Historical reconciliation refused: unsupported or inconsistent evidence.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
