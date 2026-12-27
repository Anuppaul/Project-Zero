"""Validate recorded matrix structure and exact case coverage."""
import itertools,json,pathlib,sys
P=pathlib.Path(__file__).resolve().parent
ENDPOINTS=['module.decode','module.decode_complete','instance.decode','instance.decode_complete']
CASES=['expired','future_nbf','future_iat','wrong_issuer','wrong_audience','wrong_subject','wrong_signature']
def check(ok):
 if not ok:raise AssertionError('recorded matrix mismatch')
def main():
 b,c=[json.loads((P/(n+'.json')).read_text()) for n in ('baseline','candidate')]
 want=set(itertools.product(ENDPOINTS,ENDPOINTS,CASES));lines=[]
 for r,version in [(b,'2.13.0'),(c,'2.15.0')]:
  check(r['version']==version and r['test_count']==len(r['cases'])==112 and {(x['parse'],x['verify'],x['case']) for x in r['cases']}==want)
  for key,field in [('caller_options_unchanged_count','unverified_options_unchanged'),('reused_options_refused_count','reused_options_refused_invalid'),('fresh_strict_refused_count','fresh_strict_options_refused_invalid')]:
   check(all(type(row[field]) is bool for row in r['cases']) and r[key]==sum(row[field] for row in r['cases']))
  check(not r['fresh_osv_query_performed'] and not r['gate_promoted'] and r['production']=='NOT_ACCEPTED')
 lines.append('PASS exact cross-product case coverage and recorded counts')
 check(b['caller_options_unchanged_count']==0 and c['caller_options_unchanged_count']==112)
 lines.append('PASS baseline caller-options mutation; candidate preservation on all paths')
 check(all(x['reused_options_refused_invalid']==(x['case']=='wrong_signature') for x in b['cases']) and c['reused_options_refused_count']==112)
 lines.append('PASS baseline signature refusal and claim regressions; candidate all invalid cases refused')
 check(b['fresh_strict_refused_count']==c['fresh_strict_refused_count']==112)
 lines.append('PASS fresh strict options defensive baseline and candidate positive/negative controls')
 pathlib.Path(sys.argv[1]).write_text('\n'.join(lines)+'\n')
if __name__=='__main__':main()
