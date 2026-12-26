"""External owner-run physical GUI acceptance; not a DBES runtime component."""
import argparse,fcntl,json,os,pathlib,platform,re,socket,stat,subprocess as sp,sys
from audit import ROOT,canonical,digest,require
from packet import folder,read_entry
PUBLISHER=ROOT/'r28aa/fixtures/receipt-publisher.elf'
INSPECTOR=ROOT/'r28aa/fixtures/receipt-inspect.elf'
PUBLISHER_SHA='c9cb027e5490b180c0bf789b2af6a5422baa4b2e96acc41c1d1d371a7ec4a065'
INSPECTOR_SHA='33f4ac9030fbbaf730d53cdb9b6b8ed73125c0e9250236a1ec3db2461c8d7145'
TARGET={'arch':'x86_64','os_id':'ubuntu','os_version':'26.04','page_size':4096,'local_x11_display':True}
def preflight():
 osr={}
 for l in pathlib.Path('/etc/os-release').read_text().splitlines():
  if '=' in l:
   k,v=l.split('=',1)
   if k in ('ID','VERSION_ID'):osr[k]=v.strip('"')
 return dict(arch=platform.machine(),os_id=osr.get('ID'),os_version=osr.get('VERSION_ID'),page_size=os.sysconf('SC_PAGE_SIZE'),local_x11_display=bool(re.fullmatch(r':[0-9]{1,3}(?:\.[0-9]+)?',os.environ.get('DISPLAY',''))))
def verified():
 for path,pin in ((PUBLISHER,PUBLISHER_SHA),(INSPECTOR,INSPECTOR_SHA)):
  require(path.is_file() and not path.is_symlink() and digest(path.read_bytes())==pin and os.access(path,os.X_OK),'reviewed executable mismatch')
def local_authority():
 display=os.environ.get('DISPLAY','')
 require(re.fullmatch(r':[0-9]{1,3}(?:\.[0-9]+)?',display) is not None,'not local')
 path='/tmp/.X11-unix/X'+display[1:].split('.')[0]
 require(stat.S_ISSOCK(os.lstat(path).st_mode),'not filesystem socket')
 p=sp.run(['xauth','list',display],capture_output=True,timeout=8,check=True)
 cookies={line.split()[-1] for line in p.stdout.splitlines() if re.search(rb'\sMIT-MAGIC-COOKIE-1\s[0-9a-fA-F]{32}$',line)}
 require(len(cookies)==1,'no unique authorized cookie')
 return path,bytes.fromhex(cookies.pop().decode('ascii'))
def native_launch(sock,dirfd,mode,cookie):
 # Parent standalone collector only; temporarily map explicit grants to fd3/4.
 sources=[fcntl.fcntl(x,fcntl.F_DUPFD_CLOEXEC,20) for x in (sock.fileno(),dirfd)]
 backups={}
 try:
  for d in (3,4):
   try:backups[d]=(fcntl.fcntl(d,fcntl.F_DUPFD_CLOEXEC,20),os.get_inheritable(d))
   except OSError as e:
    if e.errno!=9:raise
    backups[d]=None
  for d,s in zip((3,4),sources):os.dup2(s,d)
  p=sp.Popen([PUBLISHER,mode,'180',mode+'.receipt'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(3,4),env={})
 finally:
  for d,b in backups.items():
   if b is None:
    try:os.close(d)
    except OSError:pass
   else:os.dup2(b[0],d,inheritable=b[1]);os.close(b[0])
  for s in sources:os.close(s)
 try:out,err=p.communicate(cookie,timeout=190)
 except BaseException:
  p.terminate()
  try:p.communicate(timeout=5)
  except sp.TimeoutExpired:p.kill();p.communicate()
  raise
 require(p.returncode==0 and not out and not err,'publisher did not commit successfully')
def collect(path,interactive,witness):
 path.mkdir(mode=0o700);fd=folder(path)
 result=dict(schema='PZDBES-PHYSICAL-RECEIPT-2',status='BLOCKED',preflight=preflight(),physical_witness=False,publisher_sha256=PUBLISHER_SHA,receipts={},accessibility='NOT_CERTIFIED')
 try:
  if result['preflight']!=TARGET:result['reason']='Target Ubuntu 26.04 x86-64 4 KiB local display unavailable';return result
  if not interactive or not witness:result['reason']='Explicit interactive authorization and owner hardware witness required';return result
  try:
   verified();display,cookie=local_authority()
  except (OSError,ValueError,sp.SubprocessError):
   result['reason']='Reviewed executable or authorized local display/cookie unavailable; no policy bypass';return result
  result['physical_witness']=True
  try:
   for mode in ('summary','profile'):
    print(f'{mode}: Received + once; Export; Packed + once then Shift+Enter while Packed + focused; Rejected + once; Export; Reset; Export; Close. Complete within 180 seconds.',flush=True)
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
     sock.settimeout(5);sock.connect(display);sock.settimeout(None)
     native_launch(sock,fd,mode,cookie)
    b=read_entry(fd,mode+'.receipt',640)
    p=sp.run([INSPECTOR],input=b,capture_output=True,timeout=5,env={})
    require(p.returncode==0 and not p.stderr and p.stdout==(ROOT/f'r28aa/{mode}-report.json').read_bytes(),'receipt report not exact')
    result['receipts'][mode]=digest(b)
   verified()
   result['status']='SELF_ATTESTED_RECEIPTS_PASS';result['reason']='Owner-observed exact native receipts; independent hardware, WM and accessibility review required'
  except (OSError,ValueError,sp.SubprocessError):
   result['status']='FAIL';result['reason']='Authorized owner workflow failed or did not yield exact expected report'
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
