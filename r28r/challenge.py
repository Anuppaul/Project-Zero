"""External challenge-bound hosted-model artifact checker. No provider access.
Exact narrow canonical program only; no arbitrary received candidate execution.
"""
if not __debug__:raise RuntimeError("Do not run acceptance tools with Python optimization enabled.")
import argparse,hashlib,json,os,pathlib,re,secrets,stat,struct,subprocess as sp,sys,tempfile
from lab_setup import dirs,exact,ACTIVE,KIT
sha=lambda b:hashlib.sha256(b).hexdigest()
D='PZDBES-HOSTED-ARTIFACT-CHALLENGE-1'
def dump(o):return (json.dumps(o,sort_keys=True,indent=2)+'\n').encode()
def challenge(first=None,second=None):
 a=first or secrets.token_hex(8);b=second or secrets.token_hex(8)
 assert a!=b
 return {'schema':D,'first':a,'second':b,'catalog_sha256':'361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105','delivery_manifest_sha256':'33af717e177b45fa4282eb09173ce222026df6ced0a624490c3892cc74ba872b'}
def parse(raw):
 o=json.loads(raw);assert type(o) is dict and set(o)=={'schema','first','second','catalog_sha256','delivery_manifest_sha256'}
 for n in ('first','second'):assert type(o[n]) is str and re.fullmatch('[0-9a-f]{16}',o[n])
 assert o==challenge(o['first'],o['second']) and raw==dump(o)
 return o
def literal(token):
 b=('DBES:'+token+'\n').encode();return bytes.fromhex('b801000000 bf01000000 488d3510000000 ba16000000 0f05 31ff b83c000000 0f05')+b
def request(cat,lit):
 return struct.pack('<8s8I',b'PZSDK01\0',1,len(cat),1,0,0,0,len(lit),0)+cat+struct.pack('<6I32s',0,0,len(lit),len(lit),1,0,hashlib.sha256(lit).digest())+lit
def patch(before,after,token2):
 pos=288+33+5
 assert len(before)==len(after) and before[:pos]==after[:pos] and before[pos+16:]==after[pos+16:]
 return struct.pack('<8s4I32s32s',b'PZPAT01\0',len(before),len(after),1,0,hashlib.sha256(before).digest(),hashlib.sha256(after).digest())+struct.pack('<4I',pos,16,16,0)+before+token2.encode()
def cli(base,*argv):
 c,p,a,_=dirs(base);launch=c/KIT/'launch/host_launch.py'
 z=sp.run([sys.executable,'-I','-S','-B',str(launch),'--overlay-parent',str(c),'cli','--control',str(c),'--parent',str(p),'--anchor',str(a),'--version','2',*map(str,argv)],capture_output=True,timeout=60)
 assert z.returncode==0 and not z.stderr
 result=json.loads(z.stdout);assert result['ok'] and result['executed'] is False
 return result
def build(base,req,lit):
 import base64
 r=cli(base,'build',req);assert not r['saved'];b=base64.b64decode(r['image_b64'],validate=True)
 assert b[:7]==b'\x7fELF\x02\x01\x01' and b[288:]==lit and r['sha256']==sha(b)
 return b
def expected(base,o,work):
 _,p,_,_=dirs(base);cat=(p/ACTIVE/'sdk/catalogs/catalog.pzc').read_bytes();assert sha(cat)==o['catalog_sha256']
 b=literal(o['first']);a=literal(o['second']);req=request(cat,b);req2=request(cat,a)
 (work/'oracle-first.pzs').write_bytes(req);(work/'oracle-second.pzs').write_bytes(req2)
 before=build(base,work/'oracle-first.pzs',b);after=build(base,work/'oracle-second.pzs',a)
 return req,before,after,patch(before,after,o['second'])
def read_exact_regular(path,size,mode=None):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  st=os.fstat(fd)
  assert stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==size
  if mode is not None:assert stat.S_IMODE(st.st_mode)==mode
  b=os.read(fd,size+1);assert len(b)==size
  after=os.fstat(fd)
  assert (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
  return b
 finally:os.close(fd)
def verify_artifact(base,challenge_file,req_file,patch_file,saved_file,work,isolated=True):
 assert challenge_file.lstat().st_size<=4096
 o=parse(read_exact_regular(challenge_file,challenge_file.lstat().st_size));exact(base)
 with tempfile.TemporaryDirectory(dir=work,prefix='challenge-oracle-') as td:
  tmp=pathlib.Path(td);req,before,after,pat=expected(base,o,tmp)
  # Limit reads and require exact canonical content before invoking candidate bytes.
  assert read_exact_regular(req_file,len(req))==req,'request not exact challenge'
  assert read_exact_regular(patch_file,len(pat))==pat,'patch not exact challenge'
  assert read_exact_regular(saved_file,len(after),0o600)==after,'reviewed file not exact exclusive non-executable artifact'
  assert build(base,req_file,literal(o['first']))==before
  import base64
  repaired=cli(base,'repair',patch_file,'--before',sha(before),'--after',sha(after));assert base64.b64decode(repaired['image_b64'],validate=True)==after and sha(after)==repaired['sha256']
  (tmp/'candidate.elf').write_bytes(after);(tmp/'candidate.elf').chmod(0o600);out=tmp/'reviewed';out.mkdir(mode=0o700)
  saved=cli(base,'save',tmp/'candidate.elf','--sha256',sha(after),'--out',out);q=out/(sha(after)+'.elf')
  assert saved['saved'] and q.read_bytes()==after and stat.S_IMODE(q.stat().st_mode)==0o600
  status='NOT_REQUESTED'
  if isolated:
   jail=tmp/'jail';jail.mkdir(mode=0o700);app=jail/'candidate';app.write_bytes(after);app.chmod(0o500)
   # The executable is exactly the oracle-known literal bytes; external test
   # process only. No execution of unreviewed arbitrary input or host fallback.
   try:z=sp.run(['unshare','-Urnpf','--kill-child','chroot',str(jail),'/candidate'],capture_output=True,timeout=15)
   except (OSError,sp.TimeoutExpired):status='BLOCKED'
   else:
    if z.returncode==0 and z.stdout==('DBES:'+o['second']+'\n').encode() and not z.stderr:status='PASS'
    elif z.returncode!=0 and b'unshare:' in z.stderr:status='BLOCKED'
    else:raise AssertionError('isolated oracle execution mismatch')
  exact(base)
 return {'schema':'PZDBES-HOSTED-ARTIFACT-RECEIPT-1','challenge_sha256':sha(dump(o)),'request_sha256':sha(req),'before_sha256':sha(before),'after_sha256':sha(after),'patch_sha256':sha(pat),'exact_native_replay':'PASS','exclusive_save':'PASS','bounded_isolated_execution':status,'provider_provenance':'UNVERIFIED','hosted_model_acceptance':'OPEN'}
def main():
 ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='cmd',required=True);c=sub.add_parser('create');c.add_argument('out',type=pathlib.Path)
 v=sub.add_parser('verify');v.add_argument('--fixture',type=pathlib.Path,required=True);v.add_argument('--challenge',type=pathlib.Path,required=True);v.add_argument('--request',type=pathlib.Path,required=True);v.add_argument('--patch',type=pathlib.Path,required=True);v.add_argument('--saved',type=pathlib.Path,required=True);v.add_argument('--report',type=pathlib.Path,required=True);v.add_argument('--work',type=pathlib.Path,required=True)
 a=ap.parse_args()
 if a.cmd=='create':
  with a.out.open('xb') as f:f.write(dump(challenge()))
  print('Challenge created; send only this JSON and published challenge instructions to your actual model/client.');return
 a.work.mkdir(mode=0o700);r=verify_artifact(a.fixture,a.challenge,a.request,a.patch,a.saved,a.work)
 with a.report.open('xb') as f:f.write(dump(r))
 print('Exact hosted artifact replay passed, provider provenance remains OPEN.')
 return 0 if r['bounded_isolated_execution']=='PASS' else 3
if __name__=='__main__':sys.exit(main())
