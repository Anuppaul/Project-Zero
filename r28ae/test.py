"""Independent v2 receipt and failure propagation oracle."""
if not __debug__:raise RuntimeError("Assertions required")
import ctypes as C,hashlib,os,signal,socket,stat,struct,subprocess as sp,sys,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r28aa'))
import publish_test as P
sys.path.insert(0,str(ROOT/'r28ad'))
# Explicit import avoids test-module name collision when this script is __main__.
import importlib.util
s=importlib.util.spec_from_file_location('ad_test',ROOT/'r28ad/test.py')
AD=importlib.util.module_from_spec(s);s.loader.exec_module(AD)
D,E=P.D,P.E
FAILED=b'Export failed; close and restart.'
IDLE=b'Export writes';OK=b'Exported CSV row.'
def deny(count,n=275,fd_offset=32,length_offset=48):
 rows=[(0x20,0,0,4),(0x15,0,7,0xc000003e),(0x20,0,0,0),(0x15,0,5,n),
       (0x20,0,0,fd_offset),(0x15,0,3,1),(0x20,0,0,length_offset),(0x15,0,1,count),
       (0x06,0,0,0x00050001),(0x06,0,0,0x7fff0000)]
 a=(AD.Filter*len(rows))(*(AD.Filter(*x) for x in rows));p=AD.Prog(len(rows),a);c=C.CDLL(None,use_errno=True)
 def install():
  if c.prctl(38,1,0,0,0) or c.prctl(22,2,C.byref(p),0,0):os._exit(111)
 return install
def sha(b):return hashlib.sha256(b).digest()
def envelope(exes,raw,mode,probe=False):
 return struct.pack('<8s6I',b'PZWRCT02' if probe else b'PZWRCP02',2,int(mode=='profile'),0,0,len(raw),0)+sha((exes/('strict-v8-probe.elf' if probe else 'strict-v8.elf')).read_bytes())+bytes.fromhex({'summary':'7ae6bfe9e7505a8b7139afb02a1b9e27f87aebf896c72f154b271dd4fdfbdb4f','profile':'aeae9a2f6247be282e4dd8500d60c8db5fb1d4b693cc0eb01937be1fa6491caf'}[mode])+sha(raw)+raw
def inspect(exe,b,want=None):
 z=sp.run([str(exe)],input=b,capture_output=True,timeout=5)
 assert (z.returncode,z.stdout,z.stderr)==((1,b'',b'') if want is None else (0,want,b'')),(exe,z.returncode,z.stdout,z.stderr)
def expected(exes,path,mode,rows,probe=False):
 raw=P.jsonline(P.summary(rows) if mode=='summary' else P.profile(rows));want=envelope(exes,raw,mode,probe)
 f=path/'result';assert list(path.iterdir())==[f] and f.read_bytes()==want and stat.S_IMODE(f.stat().st_mode)==0o600 and f.stat().st_nlink==1
 return raw,want
def workflow(exes,mode,case):
 with tempfile.TemporaryDirectory() as tmp:
  d=Path(tmp);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);p=a=None
  try:
   if case=='old failure':exe=ROOT/'r28aa/fixtures/receipt-publisher.elf';restriction=deny(21)
   elif case in ('probe failure','probe success'):exe=exes/'receipt-v2-probe.elf';restriction=deny(14) if case=='probe failure' else None
   else:exe=exes/'receipt-v2.elf';restriction=deny(21) if case=='zero failure' else None
   p,a=P.launch(exe,fd,mode,name='result',preexec=restriction)
   D.setup(a);P.nofile(d)
   if case!='empty':
    E.action(a,435,94,IDLE)
    E.action(a,status=b'Export failed.' if case=='old failure' else FAILED if 'failure' in case else OK)
    P.nofile(d)
   if case in ('zero failure','probe failure'):
    E.action(a,435,154,FAILED);E.action(a,80,302,FAILED)
    D.configure(a);assert FAILED in E.P.draw(a)[-1]
    E.action(a,355,382,FAILED)
    D.wm(a)
    # Either child can be first to report failure; neither permits publication.
    code=p.wait(timeout=8);assert code in ((5,6) if case=='probe failure' else (5,)),code
    P.finish(p,code);P.nofile(d);return
   if case=='normal':
    E.action(a,435,154,IDLE);E.action(a);P.nofile(d)
   D.wm(a);P.finish(p,0)
   if case=='old failure':
    old=P.expect(d,[],mode,'result');inspect(exes/'inspect-v2.elf',old);return
   rows=[] if case=='empty' else [(1,0,0),(1,1,0)] if case=='normal' else [(1,0,0)]
   raw,want=expected(exes,d,mode,rows,case=='probe success')
   if case=='probe success':inspect(exes/'inspect-v2.elf',want);return
   inspect(exes/'inspect-v2.elf',want,raw)
   inspect(ROOT/'r28aa/fixtures/receipt-inspect.elf',want)
   P.resync(exes/'receipt-v2.elf',fd,'result',want.hex())
   P.resync(ROOT/'r28aa/fixtures/receipt-publisher.elf',fd,'result',want.hex(),9)
   P.resync(exes/'receipt-v2.elf',fd,'result',P.envelope(raw,mode).hex(),9)
   assert (d/'result').read_bytes()==want
  finally:P.cleanup(p,a);os.close(fd)
def standalone(exes,kind,partial):
 # Borrowed real sink. First success followed by actual full buffer timeout
 # or test-only partial-prefix denial. Close must fail despite reset/redraw.
 with AD.sink(kind) as (rd,wr):
  exe=exes/('strict-v8-probe.elf' if partial else 'strict-v8.elf')
  p=a=None
  if partial:
   # launch standalone using publisher harness fd3 setup, but stdout sink:
   # AD.child normally expects exit 0; use the same descriptor launch directly.
   n,fo,lo=(275,32,48) if kind in ('pipe','FIFO') else (44,16,32)
   a,b=socket.socketpair();a.settimeout(10)
   try:keep=os.dup(3)
   except OSError:keep=None
   os.dup2(b.fileno(),3)
   try:p=sp.Popen(['chroot',str(exe.parent),'/'+exe.name,'fd'],stdin=sp.PIPE,stdout=wr,stderr=sp.PIPE,pass_fds=(3,),preexec_fn=deny(14,n,fo,lo))
   finally:
    if keep is not None:os.dup2(keep,3);os.close(keep)
    else:os.close(3)
    b.close()
   p.stdin.close();p.stdin=None
  else:p,a=D.launch(exe,stdout=wr)
  try:
   D.setup(a);E.action(a,435,94,IDLE)
   if not partial:
    E.action(a);assert E.exact(rd,21)==E.ROW
    count=AD.fill_stable(wr);E.action(a,status=FAILED)
    assert E.exact(rd,count)==b'z'*count
   else:
    E.action(a,status=FAILED);assert E.exact(rd,7)==E.ROW[:7]
   E.action(a,80,302,FAILED);E.action(a,status=FAILED);assert not E.ready(rd)
   D.wm(a)
   D.finish(p,6);assert not E.ready(rd)
  finally:P.cleanup(p,a)
def main(exes,report):
 AD.B.setup_loopback();rows=[]
 def ok(n):rows.append(n);print(n,flush=True)
 for mode in ('summary','profile'):
  for case in ('old failure','empty','normal','zero failure','probe success','probe failure'):
   workflow(exes,mode,case);ok(mode+' '+case+' exact receipt disposition')
 for kind in ('pipe','FIFO','UNIX','IPv4','IPv6'):
  standalone(exes,kind,True);ok(kind+' strict probe real prefix then permanent failure exit 6')
 for kind in ('pipe','IPv4'):
  standalone(exes,kind,False);ok(kind+' strict exact row then saturation failure exit 6')
 for mode in ('summary','profile'):
  b=envelope(exes,b'example\n',mode)
  for i in range(len(b)):
   v=bytearray(b);v[i]^=128;inspect(exes/'inspect-v2.elf',bytes(v))
  ok(mode+' all representative receipt byte high-bit mutations refused')
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
