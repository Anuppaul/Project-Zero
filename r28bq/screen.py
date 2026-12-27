"""Offline audit of a captured, explicitly authorized OSV query. No network."""
import argparse, datetime as dt,gzip,hashlib,io,json,pathlib,re,sys
from packaging.version import Version
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'r28bm'))
import dependency_review as D
require=D.require
CAP=4*1024*1024
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9-]{0,79}')
STAMP=re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?Z')
def pairs(xs):
 d={}
 for k,v in xs:
  require(k not in d,'duplicate JSON field');d[k]=v
 return d
def bad_const(s):raise ValueError('non-finite JSON')
def decode(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad_const)
def ident(s):return type(s) is str and bool(ID.fullmatch(s))
def stamp(s):
 m=STAMP.fullmatch(s);require(m is not None,'timestamp shape')
 dt.datetime.strptime(m[1],'%Y-%m-%dT%H:%M:%S')
 return m[1]+'.'+(m[2] or '').ljust(6,'0')[:6]+'Z'
def query():
 j=decode(D.read_regular(ROOT/'r28r/dependency-evidence.json',CAP))['optional_mcp'];p=j['packages']
 require(len(p)==j['package_count']==29 and len({x['name'] for x in p})==29,'inventory')
 return {'queries':[{'package':{'name':x['name'],'ecosystem':'PyPI'},'version':x['version']} for x in p]}
def archive(path):
 raw=D.read_regular(path,CAP)
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z:data=z.read(CAP+1)
 require(len(data)<=CAP,'archive expanded bound')
 d=decode(data);require(type(d) is dict and len(d)<=1000,'archive shape')
 require(all(ident(k) and type(v) is str for k,v in d.items()),'archive entries')
 return {k:v.encode('utf-8') for k,v in d.items()}
def analyze(request,response,details,expected):
 require(request==expected and set(request)=={'queries'},'request differs from frozen exact inventory')
 qs=request['queries'];require(set(response)=={'results'} and type(response['results']) is list and len(response['results'])==len(qs),'result coverage')
 reports=[];used=set();total=0
 for q,r in zip(qs,response['results']):
  require(type(r) is dict and set(r)<= {'vulns','next_page_token'} and r.get('next_page_token','')=='','incomplete or malformed batch')
  vs=r.get('vulns',[]);require(type(vs) is list and len(vs)<=1000,'reference shape')
  records={};p=q['package']['name'];v=q['version'];vv=Version(v)
  for x in vs:
   require(type(x) is dict and set(x)=={'id','modified'} and ident(x['id']) and x['id'] not in records,'duplicate or invalid reference')
   i=x['id'];require(i in details,'missing advisory');used.add(i)
   raw=details[i];a=decode(raw)
   require(a['id']==i and stamp(a['modified'])==stamp(x['modified']) and not a.get('withdrawn'),'advisory ID, timestamp or withdrawal')
   als=a.get('aliases',[]);require(type(als) is list and len(als)<=100 and len(set(als))==len(als) and all(ident(y) and y!=i for y in als),'alias shape')
   matches=[]
   for row in a['affected']:
    ap=row['package']
    if ap['ecosystem']!='PyPI' or ap['name'].lower()!=p.lower() or v not in row.get('versions',[]):continue
    for rng in row['ranges']:
     require(rng['type']=='ECOSYSTEM','unsupported matching range')
     ev=rng['events'];require(len(ev)==2 and set(ev[0])=={'introduced'} and len(ev[1])==1,'unsupported matching events')
     lo=ev[0]['introduced'];kind,hi=next(iter(ev[1].items()))
     require(kind in ('fixed','last_affected') and (lo=='0' or Version(lo)<=vv) and (vv<Version(hi) if kind=='fixed' else vv<=Version(hi)),'affected range conflict')
     matches.append({'introduced':lo,kind:hi})
   require(len(matches)==1,'no unique exact affected version and range')
   records[i]={'id':i,'aliases':sorted(als),'modified_batch':x['modified'],'modified_detail':a['modified'],'detail_sha256':hashlib.sha256(raw).hexdigest(),'matching_range':matches[0]}
  # Connected components using shared IDs/aliases only, not related links.
  remaining=set(records);groups=[]
  while remaining:
   component={min(remaining)};tokens=set(component)
   while True:
    tokens.update(y for i in component for y in records[i]['aliases'])
    new={i for i in remaining if {i,*records[i]['aliases']}&tokens}
    if new<=component:break
    component.update(new)
   remaining-=component
   rows=[records[i] for i in sorted(component)]
   fixed=sorted({r['matching_range']['fixed'] for r in rows if 'fixed' in r['matching_range']},key=Version)
   complete=all('fixed' in r['matching_range'] for r in rows)
   groups.append({'references':sorted(component),'identifiers':sorted(tokens),'reported_fixed_versions':fixed,'all_references_report_fixed_event':complete})
  total+=len(records)
  reports.append({'name':p,'version':v,'reference_count':len(records),'alias_group_count':len(groups),'groups':groups,'details':[records[i] for i in sorted(records)]})
 require(used==set(details),'unexpected advisory detail')
 hit=[p for p in reports if p['reference_count']]
 return dict(schema='PZDBES-OSV-SCREEN-1',scope='CAPTURED_AUTHORIZED_OSV_PYPI_VERSION_SCREEN',queried_packages=len(qs),results_complete=True,packages_with_references=len(hit),packages_without_returned_references=len(qs)-len(hit),advisory_reference_count=total,alias_group_count=sum(p['alias_group_count'] for p in hit),groups_without_complete_fixed_event=sum(not g['all_references_report_fixed_event'] for p in hit for g in p['groups']),packages=reports,reachability_verified=False,remediation_verified=False,installation_authorization_verified=False,dependency_gate='BLOCKED',gate_promoted=False,production='NOT_ACCEPTED',project_complete=False)
def run(folder):
 q=decode(D.read_regular(folder/'request.json',CAP));r=decode(D.read_regular(folder/'response.json',CAP))
 return analyze(q,r,archive(folder/'advisories.json.gz'),query())
def main():
 p=argparse.ArgumentParser();p.add_argument('folder',type=pathlib.Path);p.add_argument('--require-external',action='store_true');args=p.parse_args()
 try:sys.stdout.buffer.write(D.pretty(run(args.folder)));return 3 if args.require_external else 0
 except Exception:
  print('OSV evidence refused: incomplete or inconsistent captured inputs.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
