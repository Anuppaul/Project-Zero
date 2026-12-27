"""Independent same-session bundle oracle, native replay and kernel fault tests."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,struct,signal,select,subprocess as sp,time,tempfile,importlib.util,ctypes as C,socket,fcntl
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
s=importlib.util.spec_from_file_location('replay_test',ROOT/'r28ag/test.py')
AG=importlib.util.module_from_spec(s);s.loader.exec_module(AG)
sys.path.insert(0,str(ROOT/'r28y'))
import supervisor_test as T
D,E=T.D,T.E
def expected(rows,mode):
 rec=AG.receipt(rows,mode);data=AG.csv(rows);proof=AG.proof(rec,data)
 return struct.pack('<8s6I',b'PZWSES01',1,int(mode=='profile'),len(rec),len(data),len(proof),0)+rec+data+proof
def verify_bundle(raw,rows,mode):
 assert raw==expected(rows,mode),(len(raw),len(expected(rows,mode)))
 _,_,_,r,c,p,_=struct.unpack_from('<8s6I',raw)
 rec=raw[32:32+r];data=raw[32+r:32+r+c]
 z=AG.check(ROOT/'r28ag/fixtures/receipt-replay.elf',rec,data,isolated=True)
 assert z==raw[-p:];AG.AF.AE.inspect(ROOT/'r28af/fixtures/inspect-v3.elf',rec,rec[128:])
def normal(exe,mode,empty=False):
 p,a=T.launch(exe,mode)
 try:
  D.setup(a);T.no_report(p);rows=[]
  if not empty:
   E.action(a,435,94,b'Export writes');E.action(a);rows.append((1,0,0));T.no_report(p)
   E.action(a,435,154,b'Export writes');E.action(a);rows.append((1,1,0));T.no_report(p)
   E.action(a,80,302,b'Export writes');E.action(a);rows.append((0,0,0));T.no_report(p)
  D.wm(a);raw=T.finish(p,0,expected(rows,mode));verify_bundle(raw,rows,mode)
 finally:T.cleanup(p,a)
def limit(exe,mode,overflow=False,cancel=False):
 p,a=T.launch(exe,mode,timeout=80)
 try:
  if cancel:assert fcntl.fcntl(p.stdout,fcntl.F_SETPIPE_SZ,4096)==4096
  D.setup(a);seq=11
  def req():
   nonlocal seq
   while True:
    q=E.P.req(a);seq=(seq+1)&65535
    if q[0]!=43:return q
    a.sendall(E.P.reply(seq))
  n=3121 if overflow else 3120
  for i in range(n):
   E.click(a)
   try:
    assert req()[0]==61;xs=[req() for _ in range(27)]
    if i<3120:assert b'Exported CSV row.' in xs[-1],(i,xs[-1])
   except (ConnectionError,AssertionError):
    if not overflow or i!=3120:raise
  if overflow:T.finish(p,2,limit=10)
  else:
   D.wm(a);rows=[(0,0,0)]*3120;want=expected(rows,mode)
   if cancel:
    assert select.select([p.stdout],[],[],5)[0];prefix=os.read(p.stdout.fileno(),4096);assert prefix and want.startswith(prefix)
    p.send_signal(signal.SIGTERM);tail,err=p.communicate(timeout=5);assert p.returncode==143 and not err and 0<len(prefix+tail)<len(want) and want.startswith(prefix+tail)
   else:
    raw=T.finish(p,0,want,limit=15);verify_bundle(raw,rows,mode)
 finally:T.cleanup(p,a)
def fault(exe,case):
 p=a=None;rd=wr=None
 try:
  if case in ('source rewind denial','capture read denial','consumer failure','producer export denial'):
   # Restrict selected real syscalls only. Producer denied splice length=21
   # marks v8 failed. Source lseek denied before consumer clone. Consumer
   # read of exactly 65536 bytes denied (profile input service).
   if case=='producer export denial':restriction=AG.AF.AE.deny(21)
   else:
    # Filter can match one argument; syscall 8 restricted by offset zero
    # only, which occurs when rewinding captured memfd before consumer.
    Filter=AG.AF.AD.Filter;Prog=AG.AF.AD.Prog
    nr,off,val={'source rewind denial':(8,24,0),'capture read denial':(0,32,65521),'consumer failure':(0,32,65536)}[case]
    rows=[(0x20,0,0,0),(0x15,0,3,nr),(0x20,0,0,off),(0x15,0,1,val),(0x06,0,0,0x00050001),(0x06,0,0,0x7fff0000)]
    buf=(Filter*len(rows))(*(Filter(*x) for x in rows));pr=Prog(len(rows),buf);c=C.CDLL(None,use_errno=True)
    def restriction():
     if c.prctl(38,1,0,0,0) or c.prctl(22,2,C.byref(pr),0,0):os._exit(111)
   p,a=T.launch(exe,'profile',preexec=restriction)
   if case=='capture read denial':T.finish(p,3);return
   D.setup(a);E.action(a,status=AG.AF.AE.FAILED if case=='producer export denial' else b'Exported CSV row.');T.no_report(p);D.wm(a)
   T.finish(p,5 if case=='producer export denial' else 6 if case=='consumer failure' else 3);return
  if case in ('full output deadline','full output cancel','full output drain','broken output'):
   rd,wr=os.pipe();before=E.flags(wr)
   if case=='broken output':os.close(rd);rd=None
   else:count=E.fill(wr)
   p,a=T.launch(exe,timeout=2 if case=='full output deadline' else 15,stdout=wr);D.setup(a);E.action(a);D.wm(a)
   if case=='broken output':T.finish(p,3);return
   if case=='full output deadline':T.finish(p,4,limit=5)
   elif case=='full output cancel':time.sleep(.25);p.send_signal(signal.SIGTERM);T.finish(p,143,limit=3)
   else:
    time.sleep(.25);assert p.poll() is None;assert E.exact(rd,count)==b'z'*count
    T.finish(p,0);want=expected([(0,0,0)],'summary');verify_bundle(E.exact(rd,len(want)),[(0,0,0)],'summary');assert not E.ready(rd) and E.flags(wr)==before;return
   assert E.exact(rd,count)==b'z'*count and not E.ready(rd) and E.flags(wr)==before;return
  if case=='named FIFO':
   with tempfile.TemporaryDirectory() as tmp:
    q=Path(tmp)/'out';os.mkfifo(q,0o600);rd=os.open(q,os.O_RDONLY|os.O_NONBLOCK);wr=os.open(q,os.O_WRONLY)
    before=E.flags(wr);p,a=T.launch(exe,stdout=wr);D.setup(a);E.action(a);D.wm(a);T.finish(p,0)
    want=expected([(0,0,0)],'summary');verify_bundle(E.exact(rd,len(want)),[(0,0,0)],'summary');assert not E.ready(rd) and E.flags(wr)==before;return
  if case=='regular stdout':
   with tempfile.TemporaryFile() as f:
    f.write(b'sentinel');f.flush();p,a=T.launch(exe,stdout=f);T.finish(p,1);assert a.recv(1)==b''
    f.seek(0);assert f.read()==b'sentinel';return
  if case=='bad cookie':p,a=T.launch(exe,cookie=b'x');T.finish(p,5);return
  if case=='cookie deadline':p,a=T.launch(exe,timeout=1,cookie=None);T.finish(p,4,limit=4);return
  p,a=T.launch(exe);D.setup(a);E.action(a);T.no_report(p)
  if case=='disconnect':a.shutdown(socket.SHUT_RDWR);T.finish(p,5)
  elif case=='cancel':p.send_signal(signal.SIGTERM);T.finish(p,143)
  else:raise AssertionError(case)
 finally:
  T.cleanup(p,a)
  if rd is not None:os.close(rd)
  if wr is not None:os.close(wr)
def main(exe,out):
 T.B.setup_loopback();rows=[]
 def ok(n):rows.append(n);print(n,flush=True)
 for mode in ('summary','profile'):
  for empty in (False,True):normal(exe,mode,empty);ok(mode+(' empty' if empty else ' mixed')+' same-session capture exact bundle and native replay')
  for overflow in (False,True):limit(exe,mode,overflow);ok(mode+(' 3121 rows rejected without output' if overflow else ' 3120 rows captured and fully transferred'))
 limit(exe,'summary',cancel=True);ok('large bundle actual partial output then cancellation; incomplete prefix must be discarded')
 for case in ('producer export denial','source rewind denial','capture read denial','consumer failure','full output deadline','full output cancel','full output drain','broken output','named FIFO','regular stdout','bad cookie','cookie deadline','disconnect','cancel'):
  fault(exe,case);ok(case+' exact bundle disposition')
 out.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
