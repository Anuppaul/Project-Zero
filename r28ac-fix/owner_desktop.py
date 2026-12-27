"""Revised external owner collector; frozen R28-AB and native runtime unchanged."""
import argparse,json,os,pathlib,re,socket,stat,subprocess as sp,sys
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r28ab'))
# Load frozen owner module by explicit file, avoiding self import.
import importlib.util
spec=importlib.util.spec_from_file_location('frozen_owner_desktop',ROOT/'r28ab/owner_desktop.py')
od=importlib.util.module_from_spec(spec);spec.loader.exec_module(od)
from audit import canonical,digest,require
from packet import folder,read_entry
def parse_xauth(raw):
 """Accept whitespace-separated xauth output; unique normalized 16-byte key."""
 require(type(raw) is bytes and len(raw)<=65536,'invalid xauth output')
 keys=set()
 for line in raw.splitlines():
  fields=line.split()
  if b'MIT-MAGIC-COOKIE-1' not in fields:continue
  require(len(fields)==3 and fields[1]==b'MIT-MAGIC-COOKIE-1' and re.fullmatch(rb'[0-9a-fA-F]{32}',fields[2]) is not None,'malformed MIT authorization record')
  keys.add(bytes.fromhex(fields[2].decode('ascii')))
 require(len(keys)==1,'no unique authorized cookie')
 return keys.pop()
def local_authority():
 display=os.environ.get('DISPLAY','')
 require(re.fullmatch(r':[0-9]{1,3}(?:\.[0-9]+)?',display) is not None,'not local')
 path='/tmp/.X11-unix/X'+display[1:].split('.')[0]
 require(stat.S_ISSOCK(os.lstat(path).st_mode),'not filesystem socket')
 p=sp.run(['xauth','list',display],capture_output=True,timeout=8,check=True)
 return path,parse_xauth(p.stdout)
def inspect_receipt(fd,mode):
 require(mode in ('summary','profile'),'mode')
 b=read_entry(fd,mode+'.receipt',640)
 p=sp.run([od.INSPECTOR],input=b,capture_output=True,timeout=5,env={})
 require(p.returncode==0 and not p.stderr,'native receipt validation failed')
 require(b[12:16]==int(mode=='profile').to_bytes(4,'little'),'wrong receipt selector')
 expected=(ROOT/f'r28aa/{mode}-report.json').read_bytes()
 # Retain bounded decoded numeric proof even when mismatched; do not certify
 # actual input action sequence or authenticity. No report bytes interpreted as code.
 raw=json.loads(p.stdout)
 want=json.loads(expected)
 require(type(raw) is dict and set(raw)==set(want),'unexpected decoded report schema')
 if mode=='summary':
  require(type(raw['rows']) is int and 0<=raw['rows']<=3120,'invalid row count')
  for k in ('first','last','min','max'):
   v=raw[k]
   require((v is None and raw['rows']==0) or (type(v) is list and raw['rows']>0 and len(v)==3 and all(type(n) is int and 0<=n<=999999 for n in v)),'unexpected summary field')
 else:require(all(type(n) is int and 0<=n<=65536 for n in raw.values()),'unexpected profile field')
 return {'sha256':digest(b),'integrity':'VERIFIED','expected_exact':p.stdout==expected,'actual_report':raw,'expected_report':want}
def collect(path,interactive,witness):
 path.mkdir(mode=0o700);fd=folder(path)
 result=dict(schema='PZDBES-PHYSICAL-RECEIPT-2',collector_revision='R28-AC-FIX-1',status='BLOCKED',preflight=od.preflight(),physical_witness=False,publisher_sha256=od.PUBLISHER_SHA,receipts={},observations={},accessibility='NOT_CERTIFIED',stage='preflight')
 try:
  if result['preflight']!=od.TARGET:result['reason']='Target Ubuntu 26.04 x86-64 4 KiB local display unavailable';return result
  if not interactive or not witness:result['reason']='Explicit interactive authorization and owner hardware witness required';return result
  result['stage']='native-binary-verification'
  try:od.verified()
  except (OSError,ValueError):result['reason']='Reviewed binary identity or execution permission unavailable';return result
  result['stage']='local-authorization'
  try:display,cookie=local_authority()
  except (OSError,ValueError,sp.SubprocessError):result['reason']='Unique already-authorized local X11 cookie/socket unavailable; no policy bypass';return result
  result['physical_witness']=True
  try:
   for mode in ('summary','profile'):
    result['stage']=mode+'-connect'
    print(f'{mode}: Received + once (1,0,0); Export; Packed + once (1,1,0) then Shift+Enter while Packed + focused (1,10001,0); Rejected + once (1,10001,1); Export; Reset (0,0,0); Export; Close. Complete within 180 seconds.',flush=True)
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
     sock.settimeout(5);sock.connect(display);sock.settimeout(None)
     result['stage']=mode+'-native-workflow'
     od.native_launch(sock,fd,mode,cookie)
    result['stage']=mode+'-receipt-validation'
    obs=inspect_receipt(fd,mode);result['observations'][mode]=obs
    if not obs['expected_exact']:
     result['status']='FAIL';result['reason']='Valid native receipt did not match required exact report'
     print(f'{mode}: receipt integrity VERIFIED, report mismatch',flush=True)
     print(canonical({'actual':obs['actual_report'],'expected':obs['expected_report']}).decode(),end='',flush=True)
     return result
    result['receipts'][mode]=obs['sha256']
   result['stage']='post-verification';od.verified()
   result['status']='SELF_ATTESTED_RECEIPTS_PASS';result['stage']='completed';result['reason']='Owner-observed exact native receipts; independent hardware, WM and accessibility review required'
  except (OSError,ValueError,sp.SubprocessError):
   result['status']='FAIL';result['reason']='Authorized owner workflow failed at recorded stage; see receipt files if present'
  return result
 finally:
  try:
   f=os.open('desktop.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC|os.O_NOFOLLOW,0o600,dir_fd=fd)
   with os.fdopen(f,'wb') as out:out.write(canonical(result))
  finally:os.close(fd)
def main():
 p=argparse.ArgumentParser();p.add_argument('--packet',type=pathlib.Path,required=True);p.add_argument('--interactive',action='store_true');p.add_argument('--witness-physical',action='store_true');a=p.parse_args()
 try:r=collect(a.packet,a.interactive,a.witness_physical)
 except (ValueError,OSError):print('Cannot create exclusive private owner evidence directory',file=sys.stderr);return 1
 print(r['status']);return {'BLOCKED':3,'FAIL':1,'SELF_ATTESTED_RECEIPTS_PASS':0}[r['status']]
if __name__=='__main__':sys.exit(main())
