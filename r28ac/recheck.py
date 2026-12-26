"""External current-host triage only; never production or owner attestation."""
import argparse,base64,hashlib,importlib.metadata as md,json,os,pathlib,socket,stat,subprocess as sp,sys
R=pathlib.Path(__file__).resolve().parent
ROOT=R.parent
BASE='60d8aef2925223374a33a0f5fb36cde903adf845'
def require(x,n):
 if not x:raise ValueError(n)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def bounded_file(path,limit=2*1024*1024,allow_symlink=False):
 # Known installed system bundle paths only; intentionally follow the observed
 # managed symlink, never mutate it. No arbitrary certificate contents emitted.
 before=path.stat(follow_symlinks=allow_symlink)
 require(stat.S_ISREG(before.st_mode) and 0<before.st_size<=limit,'unexpected file shape')
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK|(0 if allow_symlink else os.O_NOFOLLOW))
 with os.fdopen(fd,'rb') as f:
  s=os.fstat(f.fileno());require(stat.S_ISREG(s.st_mode) and 0<s.st_size<=limit and (s.st_dev,s.st_ino)==(before.st_dev,before.st_ino),'unexpected file shape')
  b=f.read(limit+1);require(len(b)==s.st_size and len(b)<=limit,'changed/oversized file')
  t=os.fstat(f.fileno());require((s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns),'changed file')
 return b
def certifi_observation():
 d=md.distribution('certifi')
 f=[p for p in d.files or () if str(p)=='certifi/cacert.pem']
 require(len(f)==1 and f[0].hash is not None and f[0].hash.mode=='sha256' and type(f[0].size) is int,'unexpected RECORD')
 item=f[0];p=pathlib.Path(d.locate_file(item));q=pathlib.Path('/etc/ssl/certs/ca-certificates.crt')
 b=bounded_file(p,allow_symlink=True);expected=base64.urlsafe_b64decode(item.hash.value+'='*((-len(item.hash.value))%4)).hex();require(len(expected)==64,'RECORD SHA-256')
 rel=dict(system_bundle_present=q.is_file(),same_resolved_inode=False,same_bytes=False,system_bundle_sha256=None,system_bundle_bytes=None)
 if rel['system_bundle_present']:
  sysb=bounded_file(q,allow_symlink=True);rel.update(same_resolved_inode=os.path.samefile(p,q),same_bytes=b==sysb,system_bundle_sha256=sha(sysb),system_bundle_bytes=len(sysb))
 return dict(package='certifi',version=d.version,member='certifi/cacert.pem',record_sha256=expected,record_bytes=item.size,installed_sha256=sha(b),installed_bytes=len(b),is_symlink=p.is_symlink(),record_matches=(expected==sha(b) and item.size==len(b)),**rel,independent_wheel_verified=False,authorization_verified=False,disposition='OBSERVATION_ONLY')
def unix():
 try:
  with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM):pass
  return dict(status='AVAILABLE_NOT_TESTED',errno=None)
 except OSError as e:return dict(status='BLOCKED',errno=e.errno)
def private_unix():
 # Only request the same private namespace already used by frozen tests.
 # Do not disable isolation or attempt privilege escalation.
 p=sp.run(['unshare','-Urn',sys.executable,'-B',str(R/'recheck.py'),'--private-probe'],capture_output=True,timeout=15)
 if p.returncode!=0:return dict(status='NAMESPACE_UNAVAILABLE',errno=None)
 x=json.loads(p.stdout);require(x['status'] in ('AVAILABLE_NOT_TESTED','BLOCKED'),'unexpected socket result');return x
def build(codex,dependency,physical):
 cb=bounded_file(codex);db=bounded_file(dependency);pb=bounded_file(physical);c=json.loads(cb);d=json.loads(db);p=json.loads(pb)
 require(c['thread_acceptance'] in ('PASS','BLOCKED') and isinstance(c['results'],list) and all(r['status']=='PASS' for r in c['results']),'Codex receipt')
 require(d['schema']=='PZDBES-DEPENDENCY-AUDIT-1','dependency report')
 m=d['optional_mcp'];require(type(m['hashed_record_entries']) is int and type(m['verified_record_entries']) is int and 0<=m['verified_record_entries']<=m['hashed_record_entries'] and isinstance(m['issues'],list),'dependency counts')
 require(p['schema']=='PZDBES-PHYSICAL-RECEIPT-2' and p['status'] in ('BLOCKED','FAIL','SELF_ATTESTED_RECEIPTS_PASS'),'physical receipt')
 cp=certifi_observation();a=unix();b=private_unix()
 return dict(schema='PZDBES-CURRENT-HOST-RECHECK-1',baseline_commit=BASE,scope='CURRENT_LAB_ONLY',actual_external_evidence=False,project_complete=False,dbes_production='NOT_ACCEPTED',gate_promoted=False,
  prior_disposition={'actual-local-display-path':'BLOCKED','codex-thread':'BLOCKED','dependency-record':'BLOCKED','physical-desktop':'BLOCKED'},
  actual_local_display_path={'ordinary_socket':a,'private_namespace_socket':b,'full_external_gate_run':False},
  codex={'thread_acceptance':c['thread_acceptance'],'discovery_groups':len(c['results']),'blocker':c['blocker'],'source_sha256':sha(cb)},
  dependency={'hashed':m['hashed_record_entries'],'verified':m['verified_record_entries'],'issues':m['issues'],'source_sha256':sha(db),'certifi':cp},
  physical={'status':p['status'],'physical_witness':p['physical_witness'],'preflight':p['preflight'],'source_sha256':sha(pb)},
  review_required=True,independent_wheel_verified=False)
def main():
 if sys.argv[1:]==['--private-probe']:print(json.dumps(unix()));return 0
 ap=argparse.ArgumentParser();ap.add_argument('--codex',type=pathlib.Path,required=True);ap.add_argument('--dependency',type=pathlib.Path,required=True);ap.add_argument('--physical',type=pathlib.Path,required=True);ap.add_argument('--out',type=pathlib.Path,required=True);ap.add_argument('--require-external',action='store_true');a=ap.parse_args()
 # Inputs are local reports freshly generated by the explicit documented
 # invocations, not externally submitted owner packets.
 x=build(a.codex,a.dependency,a.physical)
 fd=os.open(a.out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_CLOEXEC,0o600)
 with os.fdopen(fd,'wb') as f:f.write(canonical(x))
 print('Current host observed; no external gate promoted.')
 return 3 if a.require_external else 0
if __name__=='__main__':sys.exit(main())
