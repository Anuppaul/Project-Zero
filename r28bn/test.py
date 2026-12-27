"""External comparison tests; optional actual published wheel replay."""
if not __debug__:raise RuntimeError('Assertions required')
import csv,io,json,os,pathlib,subprocess as sp,sys,tempfile,zipfile
import installed_compare as C
D=C.D
def refused(f):
 try:f()
 except (ValueError,OSError,zipfile.BadZipFile):return
 raise AssertionError('unexpected admission')
def record(files,extra=()):
 out=io.StringIO(newline='');w=csv.writer(out)
 for n,b in sorted(files.items()):
  if n!=C.R:w.writerow((n,D.record_hash(b),len(b)))
 for row in extra:w.writerow(row)
 w.writerow((C.R,'',''));return out.getvalue().encode()
def fixture(root):
 files={D.CERT:b'lab only CA bytes','certifi/__init__.py':b'','certifi/core.py':b'lab code bytes',D.DIST+'METADATA':b'Name: certifi\nVersion: 2026.10.19\n',D.DIST+'WHEEL':b'Root-Is-Purelib: true\nTag: py3-none-any\n'}
 files[C.R]=record(files)
 z=io.BytesIO()
 with zipfile.ZipFile(z,'w') as w:
  for n,b in files.items():
   w.writestr(n,b);p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 return z.getvalue(),files
def main(report,wheel=None):
 rows=[]
 def ok(s):rows.append(s);print(s,flush=True)
 with tempfile.TemporaryDirectory() as tmp:
  root=pathlib.Path(tmp);raw,files=fixture(root)
  # Internal comparison helper exercised with lab-only bytes; actual
  # public entrypoint refuses every non-pinned wheel.
  refused(lambda:C.compare(raw,root))
  out=C.compare_verified(raw,root)
  assert out['matching_hashed_members']==out['upstream_hashed_members']==5 and not out['independent_wheel_verified'] and not out['gate_promoted']
  ok('synthetic comparison fixture matches internally but public pinned-wheel admission refuses it')
  p=root/D.CERT;p.write_bytes(b'changed CA bytes')
  out=C.compare_verified(raw,root);assert out['mismatched_hashed_members']==[D.CERT] and out['installed_record_expected_values_match']==5
  d=next(x for x in out['members'] if x['path']==D.CERT);assert not d['installed_record_matches_content']
  modified=dict(files);modified[D.CERT]=p.read_bytes();(root/C.R).write_bytes(record(modified))
  out=C.compare_verified(raw,root);assert out['mismatched_hashed_members']==[D.CERT] and out['installed_record_expected_values_match']==4
  d=next(x for x in out['members'] if x['path']==D.CERT);assert d['installed_record_matches_content'] and not d['installed_record_matches_wheel']
  p.write_bytes(files[D.CERT]);(root/C.R).write_bytes(files[C.R])
  ok('changed CA and locally rehashed RECORD still detected against frozen upstream bytes')
  p=root/'certifi/core.py';p.unlink();refused(lambda:C.compare_verified(raw,root));p.write_bytes(files['certifi/core.py'])
  p=root/'certifi/extra';p.write_bytes(b'x');refused(lambda:C.compare_verified(raw,root));p.unlink()
  rp=root/C.R;rp.write_bytes(files[C.R]+b'../outside,sha256=bad,1\r\n');refused(lambda:C.compare_verified(raw,root));rp.write_bytes(files[C.R])
  ok('missing member, unrecorded file and traversal RECORD refused')
  p=root/'certifi/core.py';p.unlink();p.symlink_to(root/D.CERT);refused(lambda:C.compare_verified(raw,root));p.unlink();p.write_bytes(files['certifi/core.py'])
  p=root/D.CERT;p.unlink();p.symlink_to(root/'certifi/core.py');refused(lambda:C.compare_verified(raw,root));p.unlink();p.write_bytes(files[D.CERT])
  p=root/'certifi/link';p.symlink_to(root/'certifi',target_is_directory=True);refused(lambda:C.compare_verified(raw,root));p.unlink()
  ok('arbitrary CA link, regular member link and directory link refused')
  p=root/D.DIST/'INSTALLER';p.write_bytes(b'pip\n');q=root/'certifi/extra.pyc';q.write_bytes(b'lab')
  extra=[(p.relative_to(root).as_posix(),D.record_hash(p.read_bytes()),len(p.read_bytes())),(q.relative_to(root).as_posix(),'','')]
  (root/C.R).write_bytes(record(files,extra));out=C.compare_verified(raw,root)
  assert len(out['extra_installed_members'])==2 and [x['record_matches_content'] for x in out['extra_installed_members']]==[True,None]
  p.write_bytes(b'x');out=C.compare_verified(raw,root);assert out['extra_installed_members'][0]['record_matches_content'] is False
  ok('installer-generated hashed extras and unhashed bytecode distinguished; modified extra reported')
  p=root/'synthetic.whl';p.write_bytes(raw)
  z=sp.run([sys.executable,'-B',str(C.ROOT/'r28bn/installed_compare.py'),str(p),'--require-external'],capture_output=True,timeout=8)
  assert z.returncode==1 and not z.stdout and z.stderr
  ok('CLI rejects non-published wheel without success output')
 w=json.loads((C.ROOT/'r28bn/wheel-observation.json').read_bytes());c=json.loads((C.ROOT/'r28bn/installed-comparison.json').read_bytes());a=json.loads((C.ROOT/'r28bn/attestation-observation.json').read_bytes());i=json.loads((C.ROOT/'r28bn/attestation-tool-inventory.json').read_bytes())
 assert w['wheel_sha256']==c['wheel_sha256']==D.WHEEL_SHA and w['verified_members']==c['upstream_hashed_members']==11 and w['independent_wheel_verified']
 assert c['matching_hashed_members']==10 and c['mismatched_hashed_members']==[D.CERT] and c['installed_record_expected_values_match']==11 and c['installed_record_rows']==19 and c['unrecorded_members']==0
 assert a['process_exit']==1 and a['status']=='BLOCKED' and not a['publisher_attestation_independently_verified'] and len(i['packages'])==a['isolated_tool_packages']==29
 assert all(not x['gate_promoted'] and not x['installation_authorization_verified'] and not x['project_complete'] for x in (w,c,a))
 ok('recorded published-wheel and installed comparison evidence consistent; attestation attempt remains blocked')
 if wheel is not None:
  assert D.wheel(wheel)==w and C.run(wheel)==c
  p=sp.run([sys.executable,'-B',str(C.ROOT/'r28bn/installed_compare.py'),str(wheel),'--require-external'],capture_output=True,timeout=8)
  assert p.returncode==3 and not p.stderr and json.loads(p.stdout)==c
  raw=D.read_regular(wheel,D.CAP);refused(lambda:C.compare(raw[:-1]+bytes([raw[-1]^1]),pathlib.Path('/nonexistent')))
  ok('actual published wheel hash and all eleven RECORD members replay; current 10/11 match; strict exit three')
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]) if len(sys.argv)==3 else None)
