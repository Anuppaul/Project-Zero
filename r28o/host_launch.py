"""Trusted optional Python host launcher for the native admitted source snapshot.

Only the pinned host adapter source is loaded from immutable bytes. This is
not a native application compiler, candidate executor, or interpreter sandbox.
"""
import argparse,contextlib,fcntl,hashlib,json,os,pathlib,stat,struct,subprocess,sys,types
from types import MappingProxyType
R=pathlib.Path(__file__).absolute().parent
GATE=R/'dbes-host-overlay-admit'
GATE_PIN='26d457e7ef26b4c8ba85a803f69f1e8e2eeefac4928f72b3870346d91c84cc78'
GATE_SIZE=10216
DEST='project-zero-dbes-host-overlay-1.1.0-lab.1-linux-x86_64'
MANIFEST='f0633deea210e89ee6f69d08960d51371a060c7a9a4fc642f35729f4e5c41c6d'
DISPATCHER='972c55ad6dbcd9984b7f82af5c33958b9e195c247fbe387b8655aa6027b1d749'
PINS=(
 ('transport',1574,'ab966d635e388827c82770cdedca10022a5192ab0d9f6a114ca2f5d71b3780c9'),
 ('host_gate',6036,'da80eac0d9c7807fabe30df16ad62bbb29f0e30d1eeca5d341cffa98356a5b78'),
 ('author',19111,'5ca599cb57f7e282467d14aae956355b2a8f8f7f229ada6914e176a4c3cf15df'),
 ('server',3183,'46356a668719abd9f65572c1fe88ee8271685afe1c6674c3916a515ea08be1ad'),
)
HEADER=struct.pack('<8sII32s32s',b'PZHOSR01',len(PINS),sum(x[1] for x in PINS),bytes.fromhex(MANIFEST),bytes.fromhex(DISPATCHER))+b''.join(struct.pack('<II32s',i+1,n,bytes.fromhex(pin)) for i,(_,n,pin) in enumerate(PINS))
SNAPSHOT_SIZE=len(HEADER)+sum(x[1] for x in PINS)
FLAGS=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
HELPER="""import os,sys
parent,gate=map(int,sys.argv[1:])
os.dup2(parent,3,inheritable=True)
os.execve(gate,['dbes-host-overlay-admit','snapshot'],{})
"""
class Refusal(ValueError):pass
def sha(data):return hashlib.sha256(data).hexdigest()
def need(v,msg):
 if not v:raise Refusal(msg)
def identity(fd):
 s=os.fstat(fd);return s.st_dev,s.st_ino
def meta(s):return s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns
def directory(path,dir_fd=None,private=True):
 fd=os.open('.',FLAGS,dir_fd=path) if type(path) is int else os.open(path,FLAGS,dir_fd=dir_fd)
 try:
  s=os.fstat(fd)
  need(stat.S_ISDIR(s.st_mode) and (not private or (stat.S_IMODE(s.st_mode)==0o700 and s.st_uid==os.geteuid())),'private owned directory required')
  return fd
 except BaseException:os.close(fd);raise
def bound(parent,root):
 fd=directory(DEST,dir_fd=parent)
 try:need(identity(fd)==identity(root),'overlay root rebound')
 finally:os.close(fd)
def ancestor(start,wanted):
 fd=directory(start,private=False)
 try:
  for _ in range(256):
   here=identity(fd)
   if here==wanted:return True
   nxt=directory('..',dir_fd=fd,private=False)
   if identity(nxt)==here:os.close(nxt);return False
   os.close(fd);fd=nxt
  raise Refusal('authority ancestry bound')
 finally:os.close(fd)
def disjoint(a,b):
 need(not ancestor(a,identity(b)) and not ancestor(b,identity(a)),'host authority overlaps installed overlay')
def seal_gate(path):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_size==GATE_SIZE,'admitter metadata mismatch')
  b=os.pread(fd,GATE_SIZE+1,0);need(meta(os.fstat(fd))==meta(st) and len(b)==GATE_SIZE and sha(b)==GATE_PIN,'admitter identity mismatch')
 finally:os.close(fd)
 fd=os.memfd_create('pz-host-overlay-admitter',0x13)
 try:
  view=memoryview(b)
  while view:
   n=os.write(fd,view);need(n>0,'admitter write failure');view=view[n:]
  os.fchmod(fd,0o500);fcntl.fcntl(fd,1033,63);need(fcntl.fcntl(fd,1034)==63,'admitter seal failure')
  return fd
 except BaseException:os.close(fd);raise
def snapshot(parent,gate):
 hi=[]
 try:
  for fd in (parent,gate):hi.append(fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,10))
  r=subprocess.run([sys.executable,'-I','-S','-B','-c',HELPER,*map(str,hi)],pass_fds=tuple(hi),stdin=subprocess.DEVNULL,capture_output=True,timeout=30,env={})
  need(r.returncode==0 and not r.stderr,'native overlay source admission refused')
  return r.stdout
 finally:
  for fd in reversed(hi):os.close(fd)
def parse_snapshot(raw):
 need(type(raw) is bytes and len(raw)==SNAPSHOT_SIZE and raw[:len(HEADER)]==HEADER,'snapshot framing or identity')
 result={};offset=len(HEADER)
 for name,n,pin in PINS:
  data=raw[offset:offset+n];need(sha(data)==pin,'snapshot source identity');result[name]=data;offset+=n
 need(offset==len(raw),'snapshot trailing bytes')
 return MappingProxyType(result)
@contextlib.contextmanager
def admitted(parent,admitter=GATE):
 fds=[]
 try:
  p=directory(parent);fds.append(p);root=directory(DEST,dir_fd=p);fds.append(root)
  for fd in (p,root):fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
  gate=seal_gate(admitter);fds.append(gate)
  raw=snapshot(p,gate);source=parse_snapshot(raw);bound(p,root)
  # Actual root is held throughout subsequent host CLI or MCP session.
  # /proc/self/fd resolves to the held descriptor, not a new arbitrary root.
  anchored=pathlib.Path('/proc/self/fd')/str(root)
  fd=directory(anchored/'host')
  try:
   fd2=os.open('host',FLAGS,dir_fd=root)
   try:need(identity(fd)==identity(fd2),'procfd host identity mismatch')
   finally:os.close(fd2)
  finally:os.close(fd)
  yield p,root,anchored,source,sha(raw)
 finally:
  for fd in reversed(fds):os.close(fd)
@contextlib.contextmanager
def loaded(admission,mode='cli'):
 p,root,anchored,source,_=admission
 bound(p,root)
 need(mode in ('cli','mcp'),'invalid host mode')
 all_names=tuple(n for n,_,_ in PINS)
 need(set(source)==set(all_names) and all(type(source[n]) is bytes and len(source[n])==sz and sha(source[n])==pin for n,sz,pin in PINS),'source admission identity')
 names=all_names if mode=='mcp' else all_names[:-1]
 need(all(n not in sys.modules for n in all_names),'host module name already occupied')
 modules={}
 # Compile/execute only the four pinned *optional Python adapter* modules
 # from immutable received bytes. Native candidate code is never executed.
 try:
  for name in names:
   bound(p,root)
   need(name not in sys.modules,'host module import collision')
   module=types.ModuleType(name);module.__file__=str(anchored/'host'/(name+'.py'));module.__package__=''
   sys.modules[name]=module;modules[name]=module
   exec(compile(source[name],module.__file__,'exec',dont_inherit=True),module.__dict__)
  bound(p,root)
  host=modules['host_gate']
  host.DEFAULT_GATE=anchored/'r28l/dbes-control-run';host.GATE=host.DEFAULT_GATE
  old=host.run
  # Extra overlay-domain guard at actual native subcall descriptor boundary.
  # R28-M pinned native checks still run; same control parent allowed when
  # the actual final control and overlay roots are distinct.
  def guarded_run(parent,anchor,cmd,data=b'',out=None,timeout=30):
   fd=None
   try:
    bound(p,root)
    tx=host.current()
    for authority in (tx[1],parent,anchor):disjoint(root,authority)
    if out is not None:fd=host.directory(out);disjoint(root,fd)
    return old(parent,anchor,cmd,data,fd,timeout)
   except Refusal as e:raise host.GateError(str(e)) from None
   finally:
    if fd is not None:os.close(fd)
  host.run=guarded_run
  yield modules
 finally:
  for name,m in reversed(tuple(modules.items())):
   if sys.modules.get(name) is m:del sys.modules[name]
def main(argv=None):
 p=argparse.ArgumentParser(description='Verified detached optional host source launcher',allow_abbrev=False)
 p.add_argument('--overlay-parent',required=True,type=pathlib.Path);p.add_argument('--admitter',type=pathlib.Path,default=GATE)
 p.add_argument('mode',choices=('verify','cli','mcp'));p.add_argument('host_args',nargs=argparse.REMAINDER)
 a=p.parse_args(argv)
 try:
  need(sys.flags.isolated and sys.dont_write_bytecode,'run launcher with python3 -I -B')
  if a.mode=='verify':need(not a.host_args,'verify takes no host arguments')
  with admitted(a.overlay_parent,a.admitter) as admission:
   if a.mode=='verify':
    print(json.dumps(dict(ok=True,overlay_manifest_sha256=MANIFEST,admitter_sha256=GATE_PIN,source_snapshot_sha256=admission[4]),sort_keys=True));return 0
   with loaded(admission,a.mode) as modules:
    oldargv=sys.argv
    try:
     if a.mode=='cli':
      sys.argv=['author.py',*a.host_args];return modules['author'].main()
     # Exact server entrypoint argument schema, without re-reading scripts.
     sp=argparse.ArgumentParser();sp.add_argument('--control',required=True,type=pathlib.Path);sp.add_argument('--dispatcher',type=pathlib.Path);sp.add_argument('--parent',required=True,type=pathlib.Path);sp.add_argument('--anchor',required=True,type=pathlib.Path);sp.add_argument('--out',required=True,type=pathlib.Path)
     sa=sp.parse_args(a.host_args)
     try:server=modules['server'].server(sa.parent,sa.anchor,sa.out,sa.control,sa.dispatcher)
     except (modules['host_gate'].GateError,modules['author'].Refusal) as e:raise Refusal('MCP host authority unavailable') from e
     server.run(transport='stdio')
     return 0
    finally:sys.argv=oldargv
 except (Refusal,OSError,subprocess.TimeoutExpired) as e:
  print('host overlay admission refused: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
