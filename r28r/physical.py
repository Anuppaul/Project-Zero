"""Owner-run physical GUI evidence collection; never auto-certifies hardware."""
if not __debug__:raise RuntimeError("Do not run acceptance tools with Python optimization enabled.")
import argparse,json,os,pathlib,platform,re,stat,subprocess as sp,sys
from lab_setup import dirs,exact,ACTIVE
EXPECTED=b'000002,010000,000000\n000000,000000,000000\n'
def os_fields():
 fields={}
 for l in pathlib.Path('/etc/os-release').read_text().splitlines():
  if '=' in l:
   k,v=l.split('=',1)
   if k in ('ID','VERSION_ID'):fields[k]=v.strip('"')
 return fields
def preflight():
 fields=os_fields();display=os.environ.get('DISPLAY','')
 return {'os_id':fields.get('ID'),'os_version':fields.get('VERSION_ID'),'arch':platform.machine(),'page_size':os.sysconf('SC_PAGE_SIZE'),
  'ubuntu_26_04':fields.get('ID')=='ubuntu' and fields.get('VERSION_ID')=='26.04','local_x11_display':bool(re.fullmatch(r':[0-9]{1,3}(?:\.[0-9]+)?',display))}
def run(base,interactive,witness):
 p=preflight();result={'schema':'PZDBES-PHYSICAL-RECEIPT-1','preflight':p,'status':'BLOCKED','physical_witness':False,'gui_output_matches':False,'accessibility':'OPEN: frozen GUI has no keyboard-only navigation/AT-SPI; not certified'}
 if not p['ubuntu_26_04'] or p['arch']!='x86_64' or p['page_size']!=4096:result['reason']='Target Ubuntu 26.04 x86-64 4 KiB unavailable';return result
 if not p['local_x11_display']:result['reason']='Authorized local X11 display unavailable';return result
 if not interactive or not witness:result['reason']='Explicit interactive run and human physical-machine witness required';return result
 # No Xhost policy changes. Read only the already-authorized local display
 # cookie, never pass it on argv or publish it. Require a single unique cookie.
 try:
  display=os.environ['DISPLAY'];number=display[1:].split('.')[0];sock=f'/tmp/.X11-unix/X{number}'
  if not stat.S_ISSOCK(pathlib.Path(sock).stat().st_mode):raise ValueError('not local X socket')
  info=sp.run(['xauth','list',display],capture_output=True,text=True,timeout=10,check=True)
  cookies={line.split()[-1] for line in info.stdout.splitlines() if re.search(r'\sMIT-MAGIC-COOKIE-1\s[0-9a-fA-F]{32}$',line)}
  if len(cookies)!=1:raise ValueError('missing or ambiguous authorized cookie')
  cookie=bytes.fromhex(cookies.pop());del info
 except (OSError,ValueError,sp.SubprocessError):result['reason']='Local authorized X11 cookie/socket inaccessible; no policy bypass';return result
 exact(base);_,managed,_,_=dirs(base);app=managed/ACTIVE/'legacy-rc2/r24d/fixtures/v2.elf'
 print('In the Inventory Tally window: Received + twice; Packed Shift+ once; Rejected + then -; Export CSV; Reset; Export CSV; Close. Complete within 180 seconds.',flush=True)
 try:z=sp.run([app,sock],input=cookie,capture_output=True,timeout=180,env={k:os.environ[k] for k in ('PATH','LANG') if k in os.environ})
 except (OSError,sp.TimeoutExpired):result['reason']='GUI launch/observation timed out or failed';return result
 del cookie
 exact(base)
 result['gui_output_matches']=z.returncode==0 and z.stdout==EXPECTED and not z.stderr
 result['physical_witness']=True # caller assertion, not independently detected
 if result['gui_output_matches']:
  result['status']='SELF_ATTESTED_GUI_PASS';result['reason']='Exact two CSV rows from owner-observed native GUI, not independent hardware or accessibility certification'
 else:result['status']='FAIL';result['reason']='GUI exit or exact CSV sequence differs'
 return result
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--fixture',type=pathlib.Path,required=True);ap.add_argument('--report',type=pathlib.Path,required=True);ap.add_argument('--interactive',action='store_true');ap.add_argument('--witness-physical',action='store_true');a=ap.parse_args()
 r=run(a.fixture,a.interactive,a.witness_physical)
 with a.report.open('x') as f:json.dump(r,f,sort_keys=True,indent=2);f.write('\n')
 print(r['status']);return 0 if r['status']=='SELF_ATTESTED_GUI_PASS' else 3 if r['status']=='BLOCKED' else 1
if __name__=='__main__':sys.exit(main())
