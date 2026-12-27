"""Recorded public evidence and adversarial offline input tests."""
import copy,gzip,json,pathlib,subprocess,sys,tempfile
import screen as S
P=pathlib.Path(__file__).resolve().parent
def check(x):
 if not x:raise AssertionError('test failed')
def refuse(f):
 try:f()
 except (ValueError,TypeError,KeyError,OSError):return
 raise AssertionError('malformed evidence accepted')
def test():
 q=S.decode((P/'request.json').read_bytes());r=S.decode((P/'response.json').read_bytes());d=S.archive(P/'advisories.json.gz');e=S.query();log=[]
 def done(x):log.append('PASS '+x)
 def run(q=q,r=r,d=d):return S.analyze(q,r,d,e)
 o=run();check(o==S.decode((P/'observation.json').read_bytes()))
 cap=S.decode((P/'capture.json').read_bytes());check(cap['http_status']==200 and cap['queried_packages']==29 and cap['detail_responses']==len(d) and all(cap[key]==S.D.digest((P/name).read_bytes()) for key,name in [('request_sha256','request.json'),('response_sha256','response.json'),('detail_archive_sha256','advisories.json.gz')]))
 check((o['queried_packages'],o['advisory_reference_count'],o['alias_group_count'],o['packages_with_references'],o['groups_without_complete_fixed_event'])==(29,34,20,2,1))
 hit={x['name']:x for x in o['packages'] if x['reference_count']}
 check((hit['mcp']['version'],hit['mcp']['reference_count'],hit['mcp']['alias_group_count'])==('1.29.0',5,5))
 check((hit['pyjwt']['version'],hit['pyjwt']['reference_count'],hit['pyjwt']['alias_group_count'])==('2.13.0',29,15))
 check(not o['gate_promoted'] and not o['reachability_verified'] and not o['remediation_verified'] and o['dependency_gate']=='BLOCKED')
 done('actual captured 29 results, 34 references, 20 alias groups and fail-closed gate')
 bad=copy.deepcopy(q);bad['queries'][0]['version']='0';refuse(lambda:run(q=bad))
 bad=copy.deepcopy(q);bad['queries'].reverse();refuse(lambda:run(q=bad))
 bad=copy.deepcopy(q);bad['queries'][0]['extra']='x';refuse(lambda:run(q=bad))
 done('exact authorized inventory and ordering enforced')
 i=next(i for i,a in enumerate(r['results']) if a.get('vulns'));v=r['results'][i]['vulns'][0]['id']
 for change in ('missing','extra','pagination','duplicate'):
  b=copy.deepcopy(r)
  if change=='missing':b['results'].pop()
  if change=='extra':b['results'].append({})
  if change=='pagination':b['results'][i]['next_page_token']='more'
  if change=='duplicate':b['results'][i]['vulns'].append(b['results'][i]['vulns'][0])
  refuse(lambda:run(r=b))
 done('missing/extra result, pagination and duplicate reference refusal')
 for change in ('missing','extra','id','modified','withdrawn','version','range','alias'):
  b=d.copy()
  if change=='missing':b.pop(v)
  elif change=='extra':b['EXTRA-1']=b[v]
  else:
   a=S.decode(b[v])
   if change=='id':a['id']='WRONG-1'
   if change=='modified':a['modified']='2020-01-01T00:00:00Z'
   if change=='withdrawn':a['withdrawn']='2026-12-01T00:00:00Z'
   if change=='version':
    for z in a['affected']:z['versions']=[]
   if change=='range':
    for z in a['affected']:
     for rr in z['ranges']:rr['events']=[{'introduced':'0'},{'fixed':'0.1'}]
   if change=='alias':a['aliases']=[v]
   b[v]=json.dumps(a).encode()
  refuse(lambda:run(d=b))
 done('detail coverage, identity, time, withdrawal, affected version, range and alias refusal')
 check(S.stamp('2026-10-01T17:55:53.001409325Z')==S.stamp('2026-10-01T17:55:53.001409Z'))
 for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":Infinity}'):refuse(lambda:S.decode(raw))
 refuse(lambda:S.stamp('2026-02-30T00:00:00Z'))
 done('strict duplicate-key JSON and timestamp precision normalization')
 # Deliberately synthetic three-record alias chain: A--X--B--Y--C
 sq={'queries':[{'package':{'name':'mock','ecosystem':'PyPI'},'version':'1.0'}]}
 t='2026-12-01T00:00:00Z';sr={'results':[{'vulns':[{'id':i,'modified':t} for i in ['A','B','C']]}]}
 sd={}
 for i,aliases,hi in [('A',['X'],{'fixed':'2.0'}),('B',['X','Y'],{'fixed':'2.0'}),('C',['Y'],{'last_affected':'1.0'})]:
  sd[i]=json.dumps({'id':i,'modified':t,'aliases':aliases,'affected':[{'package':sq['queries'][0]['package'],'versions':['1.0'],'ranges':[{'type':'ECOSYSTEM','events':[{'introduced':'0'},hi]}]}]}).encode()
 z=S.analyze(sq,sr,sd,sq);check(z['alias_group_count']==1 and z['groups_without_complete_fixed_event']==1 and z['advisory_reference_count']==3)
 done('transitive alias deduplication and incomplete fixed event preserved')
 with tempfile.TemporaryDirectory() as tmp:
  p=pathlib.Path(tmp)/'bad.gz';p.write_bytes(gzip.compress(b' '* (S.CAP+1)));refuse(lambda:S.archive(p))
  p.write_bytes(gzip.compress(b'{"A":"x","A":"y"}'));refuse(lambda:S.archive(p))
 done('bounded archive and duplicate entry refusal')
 p=subprocess.run([sys.executable,'-B',str(P/'screen.py'),str(P),'--require-external'],capture_output=True)
 check(p.returncode==3 and p.stdout==(P/'observation.json').read_bytes())
 done('strict CLI exits 3 despite successful evidence replay')
 pathlib.Path(sys.argv[1]).write_text('\n'.join(log)+'\n')
if __name__=='__main__':test()
