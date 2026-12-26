"""External deterministic synthetic oracle checks; NOT hosted model evidence."""
import csv,json,pathlib,sys,tempfile
from challenge import *
from physical import preflight
ROWS=[]
def check(n,v=True):assert v,n;ROWS.append((n,'PASS'))
def refuse(n,fn):
 try:fn()
 except (AssertionError,ValueError,OSError,TypeError,KeyError):check(n)
 else:raise AssertionError(n)
def main(base,output,receipt):
 with tempfile.TemporaryDirectory(dir=base,prefix='receipt-fixture-') as td:
  work=pathlib.Path(td);q=work/'challenge.json';req=work/'model-request.pzs';pat=work/'model-patch.pzp';saved=work/'model-saved.elf'
  obj=challenge('0123456789abcdef','fedcba9876543210');q.write_bytes(dump(obj));check('strict-canonical-challenge',parse(q.read_bytes())==obj)
  for name,raw in [('invalid-token',dump({**obj,'first':'bad'})),('equal-tokens',dump({**obj,'second':obj['first']})),('unknown-field',dump({**obj,'secret':'bad'})),('noncanonical',json.dumps(obj).encode()),('foreign-delivery',dump({**obj,'delivery_manifest_sha256':'0'*64}))]:
   refuse('challenge-refuses-'+name,lambda:parse(raw))
  wire,before,after,patch_=expected(base,obj,work);req.write_bytes(wire);pat.write_bytes(patch_)
  # Create reviewed artifact via authentic local native receiver, not model.
  tmp=work/'initial-reviewed.elf';tmp.write_bytes(after);tmp.chmod(0o600);dest=work/'saved';dest.mkdir(mode=0o700)
  cli(base,'save',tmp,'--sha256',sha(after),'--out',dest)
  (dest/(sha(after)+'.elf')).rename(saved);check('synthetic-reviewed-mode',saved.stat().st_mode&0o777==0o600)
  result=verify_artifact(base,q,req,pat,saved,work);check('synthetic-exact-native-replay',result['exact_native_replay']=='PASS' and result['exclusive_save']=='PASS')
  check('synthetic-known-byte-isolation',result['bounded_isolated_execution']=='PASS')
  check('synthetic-does-not-certify-provider',result['provider_provenance']=='UNVERIFIED' and result['hosted_model_acceptance']=='OPEN')
  for name,f in [('request',req),('patch',pat),('reviewed',saved)]:
   b=f.read_bytes();f.write_bytes(bytes([b[0]^1])+b[1:])
   refuse('altered-'+name,lambda:verify_artifact(base,q,req,pat,saved,work,False));f.write_bytes(b)
  saved.chmod(0o755);refuse('executable-saved-refused',lambda:verify_artifact(base,q,req,pat,saved,work,False));saved.chmod(0o600)
  backup=work/'reviewed-backup';saved.rename(backup);saved.symlink_to(backup);refuse('symlink-saved-refused',lambda:verify_artifact(base,q,req,pat,saved,work,False));saved.unlink();backup.rename(saved)
  q.write_bytes(dump(challenge('1111111111111111','2222222222222222')));refuse('replayed-old-challenge-refused',lambda:verify_artifact(base,q,req,pat,saved,work,False))
  receipt.write_bytes(dump({**result,'evidence_kind':'SYNTHETIC_EXTERNAL_ORACLE_NO_MODEL_REQUEST'}))
 check('physical-preflight-schema',set(preflight())=={'os_id','os_version','arch','page_size','ubuntu_26_04','local_x11_display'})
 with output.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(('case','result'));w.writerows(ROWS)
 print(len(ROWS),'receipt contract groups PASS; no hosted model call')
if __name__=='__main__':main(*map(pathlib.Path,sys.argv[1:]))
