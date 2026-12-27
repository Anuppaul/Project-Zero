"""Offline candidate evidence and bounded wheel-admission tests."""
import csv,hashlib,io,json,pathlib,stat,sys,tempfile,zipfile
import materialize as M
P=pathlib.Path(__file__).resolve().parent
def check(x):
 if not x:raise AssertionError('test failed')
def refuse(f):
 try:f()
 except (ValueError,TypeError,OSError,KeyError):return
 raise AssertionError('unsafe admission')
def get(n):return json.loads((P/n).read_text())
def main():
 out=[]
 def done(x):out.append('PASS '+x)
 pub=get('publisher-observation.json');check(len(pub['artifacts'])==2 and all(x['official_cli_exit']==0 for x in pub['artifacts']))
 for x in pub['artifacts']:
  p=M.public_pins(x['name']);check(all(x[k]==v for k,v in p.items()))
 done('recorded public release, exact wheel and official publisher pins')
 material=get('materialized.json');cl=get('closure.json');check(material['package_count']==cl['package_count']==29 and cl['edge_count']==47 and not cl['added_edges'] and not cl['removed_edges'] and cl['all_active_specifiers_satisfied'])
 check({p['name']:p['version'] for p in material['packages']}=={p['name']:p['version'] for p in cl['packages']})
 check({p['name'] for p in material['packages'] if p['source']=='PINNED_PUBLISHED_WHEEL'}=={'mcp','pyjwt','certifi'} and cl['osv_candidate_screen']=='NOT_QUERIED_AUTHORIZATION_REQUIRED')
 done('29 distribution closure, 47 edges, two changed versions, no candidate OSV query')
 b=get('baseline-claims.json');c=get('candidate-claims.json');check(b['jwt_version']=='2.13.0' and c['jwt_version']=='2.15.0' and not b['claim_tests']['caller_options_unchanged_after_unverified_parse'] and c['claim_tests']['caller_options_unchanged_after_unverified_parse'])
 check(all(b['claim_tests']['invalid_cases_refused'].values()) and all(c['claim_tests']['invalid_cases_refused'].values()) and len(c['claim_tests']['invalid_cases_refused'])==7 and c['candidate_imports_from_venv'])
 done('recorded baseline mutation and candidate non-mutation; seven strict claim refusals')
 w=get('wire-observation.json');prior=json.loads((M.ROOT/'r28r/node-evidence.json').read_text());check(w['cases']==prior['results'] and len(w['cases'])==63 and all(x['status']=='PASS' for x in w['cases']) and not w['gate_promoted'])
 done('63 actual isolated stdio cases match frozen wire evidence')
 for s in ('../x','/x','a//b','a/../b','evil.pth','a.pyc','a.data/file','a\\b'):refuse(lambda:M.safe(s))
 done('unsafe path, startup hook and unsupported wheel-data refusal')
 with tempfile.TemporaryDirectory() as t:
  root=pathlib.Path(t);empty=root/'empty';empty.touch();check(M.read_member(empty)==b'');link=root/'link';link.symlink_to(empty);refuse(lambda:M.read_member(link))
  done('stable zero-length member accepted; symlink refused')
  base={'toy/__init__.py':b'', 'toy-1.0.dist-info/METADATA':b'Name: toy\nVersion: 1.0\n','toy-1.0.dist-info/WHEEL':b'Root-Is-Purelib: true\nTag: py3-none-any\n'}
  rn='toy-1.0.dist-info/RECORD'
  def make(mode):
   f=base.copy();s=io.StringIO();w=csv.writer(s,lineterminator='\n')
   for n,b in f.items():w.writerow((n,M.D.record_hash(b),str(len(b))))
   w.writerow((rn,'',''));f[rn]=s.getvalue().encode()
   if mode=='record':f['toy/__init__.py']=b'x'
   if mode=='extra':f['extra.py']=b'x'
   if mode=='traversal':f['../x']=b'x'
   z=root/'toy.whl'
   with zipfile.ZipFile(z,'w') as a:
    for n,b in f.items():
     if mode=='symlink' and n=='toy/__init__.py':
      i=zipfile.ZipInfo(n);i.create_system=3;i.external_attr=(stat.S_IFLNK|0o777)<<16;a.writestr(i,b)
     else:a.writestr(n,b)
   return z,hashlib.sha256(z.read_bytes()).hexdigest()
  p,h=make('valid');check(M.wheel(p,'toy','1.0',h)['toy/__init__.py']==b'')
  refuse(lambda:M.wheel(p,'toy','1.0','0'*64))
  for mode in ('record','extra','traversal','symlink'):
   p,h=make(mode);refuse(lambda:M.wheel(p,'toy','1.0',h))
  done('synthetic wheel exact RECORD, changed hash, extra, traversal and symlink refusal')
 check(material['dependency_gate']==cl['dependency_gate']=='BLOCKED' and not material['gate_promoted'] and material['managed_modified'] is False)
 done('no managed modification and fail-closed dependency gate')
 pathlib.Path(sys.argv[1]).write_text('\n'.join(out)+'\n')
if __name__=='__main__':main()
