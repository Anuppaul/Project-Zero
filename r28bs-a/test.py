import copy,json,pathlib,subprocess,sys
import reconcile as R
P=pathlib.Path(__file__).resolve().parent
def check(x):
 if not x:raise AssertionError('test failed')
def refuse(f):
 try:f()
 except (ValueError,TypeError,KeyError):return
 raise AssertionError('unexpected admission')
def main():
 lines=[]
 def done(x):lines.append('PASS '+x)
 o=R.run();check(o==R.get(P/'observation.json'))
 check((o['reference_fixed_event_passed'],o['reference_past_last_affected_no_fixed'],o['groups_all_references_past_fixed_events'],o['groups_no_complete_recorded_fixed_event'])==(32,2,19,1))
 check(o['reference_still_within_captured_range']==0 and o['new_candidate_advisory_count'] is None and not o['fresh_osv_query_performed'] and not o['gate_promoted'])
 done('34 actual historical references, 20 groups, 19 past fixed events and one without fixed event')
 def row(lo,kind,hi,versions):
  return dict(package=dict(ecosystem='PyPI',name='toy'),versions=versions,ranges=[dict(type='ECOSYSTEM',events=[dict(introduced=lo),{kind:hi}])])
 def run(rows,new='2.0',old='1.0'):
  return R.compare({'affected':rows},'toy',old,new)['status']
 a=row('0','fixed','2.0',['1.0'])
 check(run([a])=='PAST_RECORDED_FIXED_EVENT' and run([a],'1.9')=='WITHIN_CAPTURED_AFFECTED_RANGE_OR_LIST')
 done('fixed event exclusive endpoint and old-version positive control')
 b=row('0','last_affected','2.0',['1.0','2.0'])
 check(run([b],'2.0')=='WITHIN_CAPTURED_AFFECTED_RANGE_OR_LIST' and run([b],'2.1')=='PAST_LAST_AFFECTED_NO_FIXED_EVENT')
 done('last affected inclusive endpoint is not a fixed event')
 c=row('2.0','fixed','3.0',['2.0'])
 check(run([a,c])=='WITHIN_CAPTURED_AFFECTED_RANGE_OR_LIST' and run([a,c],'3.0')=='PAST_RECORDED_FIXED_EVENT')
 done('all matching package branches evaluated; second affected interval blocks')
 conflict=row('0','fixed','2.0',['1.0','2.0'])
 check(run([conflict])=='WITHIN_CAPTURED_AFFECTED_RANGE_OR_LIST')
 done('explicit affected version wins despite contradictory range')
 for bad in (dict(a,ranges=[]),dict(a,ranges=[{'type':'GIT','events':[]}]),row('2.0','fixed','1.0',['1.0']),row('0','limit','2.0',['1.0'])):refuse(lambda:run([bad]))
 refuse(lambda:run([a,a]));refuse(lambda:run([a],old='1.0',new='0.9'))
 done('unsupported, inverted, ambiguous and downgrade inputs refused')
 prior=R.S.run(R.ROOT/'r28bq');cl=R.get(R.ROOT/'r28br/closure.json');d=R.S.archive(R.ROOT/'r28bq/advisories.json.gz')
 bad=copy.deepcopy(cl);bad['packages'][0]['version']='0.0';refuse(lambda:R.evaluate(prior,bad,d))
 bad=d.copy();bad.pop(next(iter(bad)));refuse(lambda:R.evaluate(prior,cl,bad))
 bad=d.copy();k=next(iter(bad));bad[k]+=b' ';refuse(lambda:R.evaluate(prior,cl,bad))
 done('exact candidate version and historical detail hash coverage enforced')
 z=subprocess.run([sys.executable,'-B',str(P/'reconcile.py'),'--require-external'],capture_output=True)
 check(z.returncode==3 and z.stdout==(P/'observation.json').read_bytes())
 done('strict exit 3, no fresh scan or external acceptance')
 pathlib.Path(sys.argv[1]).write_text('\n'.join(lines)+'\n')
if __name__=='__main__':main()
