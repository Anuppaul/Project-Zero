"""Parser, real xauth formatting and receipt diagnostics; external tests only."""
import os,pathlib,subprocess as sp,sys,tempfile,io,contextlib,hashlib
import owner_desktop as f
R=f.R;ROOT=f.ROOT
def main(report):
 rows=[]
 def ok(s,c=True):
  assert c,s;rows.append(s);print(s,flush=True)
 def bad(s,x):
  try:f.parse_xauth(x)
  except ValueError:ok(s)
  else:raise AssertionError(s)
 k=bytes(range(16));h=k.hex().encode();r=b'localhost/unix:0  MIT-MAGIC-COOKIE-1  '+h
 ok('owner-reported double whitespace corrected',f.parse_xauth(r+b'\n')==k)
 ok('tabs and CRLF accepted',f.parse_xauth(b'host\tMIT-MAGIC-COOKIE-1\t'+h+b'\r\n')==k)
 ok('case-normalized duplicate records accepted',f.parse_xauth(r+b'\n'+r.upper().replace(b'MIT-MAGIC-COOKIE-1',b'MIT-MAGIC-COOKIE-1')+b'\n')==k)
 ok('unrelated authorization protocol ignored',f.parse_xauth(b'host OTHER 000000\n'+r)==k)
 bad('empty authority denied',b'')
 bad('wrong-length MIT record denied',r[:-1])
 bad('incorrect hex denied',r[:-1]+b'z')
 bad('extra token MIT record denied',r+b' unexpected')
 bad('multiple distinct keys denied',r+b'\n'+r[:-32]+b'ff'*16)
 bad('oversized output denied',b' '*65537)
 with tempfile.TemporaryDirectory(dir=ROOT) as t:
  p=pathlib.Path(t);auth=p/'auth';auth.touch(mode=0o600)
  sp.run(['xauth','-f',str(auth),'add',':197','MIT-MAGIC-COOKIE-1',k.hex()],capture_output=True,check=True,timeout=8)
  real=sp.run(['xauth','-f',str(auth),'list',':197'],capture_output=True,check=True,timeout=8)
  ok('actual xauth executable formatting accepted',f.parse_xauth(real.stdout)==k)
  d=p/'receipts';d.mkdir(mode=0o700);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
  try:
   for m in ('summary','profile'):
    q=d/(m+'.receipt');b=(ROOT/f'r28aa/{m}-report.receipt').read_bytes();q.write_bytes(b)
    o=f.inspect_receipt(fd,m);ok(m+' frozen exact native receipt independently inspected',o['integrity']=='VERIFIED' and o['expected_exact'] and o['actual_report']==o['expected_report'])
    q.write_bytes(b[:-1]+bytes([b[-1]^1]))
    try:f.inspect_receipt(fd,m)
    except ValueError:ok(m+' tampered native receipt refused')
    else:raise AssertionError(m)
   (d/'summary.receipt').write_bytes((ROOT/'r28aa/profile-report.receipt').read_bytes())
   try:f.inspect_receipt(fd,'summary')
   except ValueError:ok('valid wrong-selector receipt refused')
   else:raise AssertionError('selector')
  finally:os.close(fd)
  x=f.collect(p/'preflight',False,False)
  ok('owner collector without explicit witness blocked',x['status']=='BLOCKED' and not x['physical_witness'] and not x['receipts'] and not x['observations'])
  # Synthetic authorized preflight only; no real hardware claim.
  pre=f.od.preflight;authfn=f.local_authority
  try:
   f.od.preflight=lambda:dict(f.od.TARGET)
   f.local_authority=lambda:(_ for _ in ()).throw(ValueError('test no authority'))
   x=f.collect(p/'no-authority',True,True);ok('authorization failure stage identified without witness claim',x['status']=='BLOCKED' and x['stage']=='local-authorization' and not x['physical_witness'])
  finally:f.od.preflight=pre;f.local_authority=authfn
  # Synthetic control-path evidence only: no physical hardware observation.
  sockfn=f.socket.socket;launch=f.od.native_launch
  class FakeSocket:
   def __init__(self,*a):pass
   def __enter__(self):return self
   def __exit__(self,*a):pass
   def settimeout(self,x):pass
   def connect(self,x):pass
  def supply(mode,variant,fd):
   b=(ROOT/f'r28aa/{mode}-report.receipt').read_bytes()
   if variant=='mismatch':
    raw=b'{"rows":3,"first":[0,0,0],"last":[0,5,0],"min":[0,0,0],"max":[0,5,0]}\n'
    b=b[:24]+len(raw).to_bytes(4,'little')+b[28:96]+hashlib.sha256(raw).digest()+raw
   name=mode+'.receipt';q=os.open(name,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600,dir_fd=fd)
   with os.fdopen(q,'wb') as o:o.write(b)
  try:
   f.od.preflight=lambda:dict(f.od.TARGET);f.local_authority=lambda:('/test-only',k);f.socket.socket=FakeSocket
   f.od.native_launch=lambda s,fd,mode,c:supply(mode,'exact',fd)
   with contextlib.redirect_stdout(io.StringIO()):x=f.collect(p/'synthetic-exact',True,True)
   ok('synthetic exact control path remains self-attested with two exact receipts',x['status']=='SELF_ATTESTED_RECEIPTS_PASS' and set(x['receipts'])=={'summary','profile'} and x['stage']=='completed' and x['accessibility']=='NOT_CERTIFIED')
   f.od.native_launch=lambda s,fd,mode,c:supply(mode,'mismatch',fd)
   with contextlib.redirect_stdout(io.StringIO()):x=f.collect(p/'synthetic-mismatch',True,True)
   ok('synthetic mismatch control path retains actual report and FAIL without pass hash',x['status']=='FAIL' and x['stage']=='summary-receipt-validation' and not x['receipts'] and x['observations']['summary']['integrity']=='VERIFIED' and x['observations']['summary']['actual_report']['last']==[0,5,0])
   f.od.native_launch=lambda *a:(_ for _ in ()).throw(ValueError('test failure'))
   with contextlib.redirect_stdout(io.StringIO()):x=f.collect(p/'synthetic-native-fail',True,True)
   ok('synthetic native failure stage identified without report claim',x['status']=='FAIL' and x['stage']=='summary-native-workflow' and not x['observations'])
  finally:f.od.preflight=pre;f.local_authority=authfn;f.socket.socket=sockfn;f.od.native_launch=launch
 (report/'parser-tests.txt').write_text('\n'.join(rows)+'\n');print(len(rows),'parser/diagnostic groups')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]).resolve())
