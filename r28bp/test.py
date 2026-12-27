"""External verification. Synthetic PEM bodies are not X.509 certificates."""
import base64,json,pathlib,subprocess,sys,tempfile
import ca_composition as C
import closure
P=pathlib.Path(__file__).resolve().parent
def check(ok):
 if not ok:raise AssertionError('test failed')
def refuse(f):
 try:f()
 except (ValueError,OSError,UnicodeError):return
 raise AssertionError('accepted invalid input')
def pem(b,newline=True):
 return C.CERT_BEGIN+b'\n'+base64.b64encode(b)+b'\n'+C.CERT_END+(b'\n' if newline else b'')
def main():
 logs=[]
 def done(name):logs.append('PASS '+name)
 a,b,c,d=[pem(bytes([i]),i!=2) for i in range(1,5)]
 with tempfile.TemporaryDirectory() as tmp:
  t=pathlib.Path(tmp);root=t/'source';local=t/'local';root.mkdir();local.mkdir()
  conf=t/'config';system=t/'system';conf.write_bytes(b'a.crt\nb.crt\n!d.crt\n');(root/'a.crt').write_bytes(a);(root/'b.crt').write_bytes(b);(root/'d.crt').write_bytes(d);(local/'c.crt').write_bytes(c)
  joined=C.join_certificates([a,b,c]);system.write_bytes(joined)
  def run():return C.composition(conf,root,local,system,a+d)
  r=run();check(r['exact_reconstruction_matches_system'] and r['certificate_multiset_matches_sources'] and r['system_only_certificates']==2 and r['upstream_only_certificates']==1 and r['disabled_config_entries']==1 and r['system_local_overlap']==1)
  done('exact source order, disabled exclusion, newline normalization, aggregate difference')
  system.write_bytes(C.join_certificates([c,b,a]));r=run();check(not r['exact_reconstruction_matches_system'] and r['certificate_multiset_matches_sources'])
  system.write_bytes(joined+a);r=run();check(r['system_extra_vs_sources']==1 and not r['certificate_multiset_matches_sources'])
  system.write_bytes(a+d);r=run();check(r['source_missing_from_system']==2 and r['system_extra_vs_sources']==1)
  system.write_bytes(joined);done('reorder, multiplicity, missing and extra detection')
  for bad in [b'a.crt\na.crt',b'../a.crt',b'/a.crt',b'foo\\a.crt',b'a.crt\n!a.crt',b'a\x00.crt']:refuse(lambda:C.parse_config(bad))
  check(C.parse_config('Főtanúsítvány.crt\n'.encode())[0]==['Főtanúsítvány.crt'])
  done('duplicate, traversal, absolute, control and Unicode path handling')
  (root/'a.crt').unlink();(root/'a.crt').symlink_to(root/'b.crt');refuse(run);(root/'a.crt').unlink();(root/'a.crt').write_bytes(a)
  (local/'escape.crt').symlink_to(root/'a.crt');refuse(run);(local/'escape.crt').unlink()
  (root/'b.crt').unlink();refuse(run);(root/'b.crt').write_bytes(b)
  (root/'link').symlink_to(local,target_is_directory=True);refuse(lambda:C.read_cert(root,'link/c.crt'))
  done('symlink and absent source refusal')
  for bad in [b'',C.CERT_BEGIN+b'\nA===\n'+C.CERT_END,a+C.CERT_BEGIN]:refuse(lambda:C.der_counts(bad))
  (root/'a.crt').write_bytes(a+d);refuse(run);done('malformed PEM and multiple certificates per source refusal')
 obs=json.loads((P/'ca-observation.json').read_text());check(obs['system_certificates']==152 and obs['upstream_certificates']==120 and obs['system_only_certificates']==42 and obs['upstream_only_certificates']==10 and obs['system_local_overlap']==4 and obs['enabled_config_entries']==148 and obs['local_certificate_files']==4 and obs['system_sha256']==obs['reconstructed_sha256']=='b67dce2c84359d6ba0b0ffbb980c819737cb6fc94aa85ead330ae1e957c69e69' and obs['exact_reconstruction_matches_system'] and obs['certificate_multiset_matches_sources'] and not obs['gate_promoted'] and not obs['installation_authorization_verified'] and not obs['certificate_validity_or_trust_policy_verified'])
 done('historical composition evidence and fail-closed gate')
 co=json.loads((P/'closure-observation.json').read_text());check(co['installed_exact_version_matches']==co['inventory_packages']==29 and co['vulnerability_findings'] is None and co['vulnerability_screening']=='NOT_QUERIED_AUTHORIZATION_REQUIRED' and not co['gate_promoted'])
 done('recorded local closure match; no vulnerability claim')
 if len(sys.argv)==3:
  wheel=pathlib.Path(sys.argv[2]);check(C.run(wheel)==obs and closure.observe()==co)
  p=subprocess.run([sys.executable,'-B',str(P/'ca_composition.py'),str(wheel),'--require-external'],capture_output=True);check(p.returncode==3 and json.loads(p.stdout)==obs)
  with tempfile.TemporaryDirectory() as tmp:
   q=pathlib.Path(tmp)/'wheel';q.write_bytes(wheel.read_bytes()+b'x');refuse(lambda:C.run(q))
  done('actual exact wheel, local composition and strict exit 3; changed wheel refused')
 pathlib.Path(sys.argv[1]).write_text('\n'.join(logs)+'\n')
if __name__=='__main__':main()
