"""Independent native durable bundle publication and inspection oracle."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,tempfile,stat,subprocess as sp,ctypes as C,signal,struct
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
import importlib.util
spec=importlib.util.spec_from_file_location('capture_oracle',ROOT/'r28ah/test.py')
H=importlib.util.module_from_spec(spec);spec.loader.exec_module(H)
P=H.AG.AF.P;D,E=H.D,H.E
def inspect(exe,b,good=True):
 z=sp.run([str(exe)],input=b,capture_output=True,timeout=4)
 assert (z.returncode,z.stdout,z.stderr)==((0,b[-128:],b'') if good else (1,b'',b'')),(z.returncode,z.stdout,z.stderr)
def verify(path,rows,mode,ins):
 b=path.read_bytes();H.verify_bundle(b,rows,mode);inspect(ins,b)
 st=path.stat();assert stat.S_IMODE(st.st_mode)==0o600 and st.st_nlink==1
 return b
def reject(nr,off=None,val=None,trap=False):
 F,G=H.AG.AF.AD.Filter,H.AG.AF.AD.Prog
 act=0x30000 if trap else 0x50001
 rows=[(0x20,0,0,0),(0x15,0,3,nr),(0x20,0,0,off),(0x15,0,1,val),(0x06,0,0,act),(0x06,0,0,0x7fff0000)] if off is not None else [(0x20,0,0,0),(0x15,0,1,nr),(0x06,0,0,act),(0x06,0,0,0x7fff0000)]
 buf=(F*len(rows))(*(F(*x) for x in rows));pr=G(len(rows),buf);c=C.CDLL(None,use_errno=True)
 def setup():
  if c.prctl(38,1,0,0,0) or c.prctl(22,2,C.byref(pr),0,0):os._exit(111)
 return setup
def run(pub,ins,mode,case):
 with tempfile.TemporaryDirectory() as t:
  d=Path(t);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);p=a=None;q=d/'report.json'
  try:
   if case=='group writable':
    d.chmod(0o770);p,a=P.launch(pub,fd,mode);P.finish(p,1);P.nofile(d);return
   if case=='missing authority':
    p,a=P.launch(pub,None,mode);P.finish(p,1);P.nofile(d);return
   if case=='invalid name':
    p,a=P.launch(pub,fd,mode,name='../escape');P.finish(p,1);P.nofile(d);return
   if case.startswith('existing'):
    if case.endswith('symlink'):q.symlink_to('absent')
    else:q.write_bytes(b'keep')
    p,a=P.launch(pub,fd,mode);P.finish(p,7);assert a.recv(1)==b''
    assert q.is_symlink() if case.endswith('symlink') else q.read_bytes()==b'keep';return
   kw={}
   faults={'open denial':(257,32,0x490001,False),'chmod denial':(91,None,None,False),'sync denial':(74,None,None,False),'link denial':(265,None,None,False),'dir sync denial':(74,16,4,False),'link crash':(265,None,None,True),'dir sync crash':(74,16,4,True)}
   if case in faults:kw['preexec']=reject(*faults[case])
   if case=='restrictive umask':kw['preexec']=lambda:os.umask(0o777)
   p,a=P.launch(pub,fd,mode,seconds=80,**kw);D.setup(a);P.nofile(d);rows=[]
   if case in ('max','overflow'):
    seq=11
    def req():
     nonlocal seq
     while True:
      v=E.P.req(a);seq=(seq+1)&65535
      if v[0]!=43:return v
      a.sendall(E.P.reply(seq))
    for i in range(3121 if case=='overflow' else 3120):
     E.click(a)
     try:
      assert req()[0]==61;xs=[req() for _ in range(27)]
      if i<3120:assert b'Exported CSV row.' in xs[-1]
     except (ConnectionError,AssertionError):
      if case!='overflow' or i!=3120:raise
    if case=='overflow':P.finish(p,2);P.nofile(d);return
    rows=[(0,0,0)]*3120
   elif case!='empty':
    E.action(a,435,94,b'Export writes');E.action(a);rows=[(1,0,0)];P.nofile(d)
   if case=='late conflict':q.write_bytes(b'keep')
   if case=='directory rename':
    moved=d.with_name(d.name+'-moved');d.rename(moved);d.mkdir();q=moved/q.name
   if case=='cancel':
    p.send_signal(signal.SIGTERM);P.finish(p,143);P.nofile(d);return
   D.wm(a)
   code={'late conflict':7,'open denial':3,'chmod denial':3,'sync denial':3,'link denial':3,'dir sync denial':8,'link crash':-signal.SIGSYS,'dir sync crash':-signal.SIGSYS}.get(case,0)
   P.finish(p,code)
   if case=='late conflict':assert q.read_bytes()==b'keep'
   elif code==0 or case.startswith('dir sync'):
    verify(q,rows,mode,ins)
   else:P.nofile(d)
   if case=='directory rename':P.nofile(d);q.unlink();q.parent.rmdir()
  finally:P.cleanup(p,a);os.close(fd)
def concurrent(pub,ins):
 with tempfile.TemporaryDirectory() as t:
  d=Path(t);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);p=a=q=b=None
  try:
   p,a=P.launch(pub,fd);D.setup(a);q,b=P.launch(pub,fd);D.setup(b)
   E.action(a);E.action(b,435,94,b'Export writes');E.action(b);P.nofile(d)
   D.wm(a);D.wm(b);codes=[p.wait(timeout=10),q.wait(timeout=10)]
   assert sorted(codes)==[0,7];P.finish(p,codes[0]);P.finish(q,codes[1])
   verify(d/'report.json',[(0,0,0)] if codes[0]==0 else [(1,0,0)],'summary',ins)
   assert len(list(d.iterdir()))==1
  finally:P.cleanup(p,a);P.cleanup(q,b);os.close(fd)
def main(pub,ins,report):
 H.T.B.setup_loopback();out=[]
 def ok(n):out.append(n);print(n,flush=True)
 for mode in ('summary','profile'):
  for case in ('normal','empty','max','overflow'):
   run(pub,ins,mode,case);ok(mode+' '+case+' exact disposition')
 for case in ('group writable','missing authority','invalid name','existing regular','existing symlink','late conflict','restrictive umask','directory rename','cancel','open denial','chmod denial','sync denial','link denial','dir sync denial','link crash','dir sync crash'):
  run(pub,ins,'summary',case);ok(case+' exact disposition')
 concurrent(pub,ins);ok('concurrent publication exactly one winner')
 for mode in ('summary','profile'):
  b=H.expected([(1,0,0),(1,10001,1),(0,0,0)],mode);inspect(ins,b)
  for i in range(len(b)):
   inspect(ins,b[:i],False);inspect(ins,b[:i]+bytes([b[i]^128])+b[i+1:],False)
  inspect(ins,b+b'X',False);ok(mode+' every truncated prefix and one-bit-per-byte mutation rejected')
 report.write_text('\n'.join(out)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
