"""Owner-side external evidence collection, never a delivered DBES runtime."""
import argparse,contextlib,fcntl,hashlib,json,os,pathlib,platform,re,secrets,select,socket,stat,struct,subprocess as sp,sys,time
ROOT=pathlib.Path(__file__).resolve().parent.parent
BASE='416979ead401e777557c67838422b24d6fa770b6'
SCHEMA='PZDBES-OWNER-SESSION-1'
TARGET=dict(arch='x86_64',os_id='ubuntu',os_version='26.04',page_size=4096,local_x11_display=True)
PINS={
 'session':('r28bi/fixtures/desktop-session.elf',34757,'45481a2a3206f6f478eb5761c792a0a19f9d32dbafc207ec3978aaf4b253cd85'),
 'bf':('r28bf/fixtures/workflow-coordinator.elf',46205,'a989e9bed5997da03e635eb668d6a2d50fd1e32c1055d0f920124af3be0d6a32'),
 'bg':('r28bg/fixtures/recovery-workflow.elf',37381,'80f6a1a30845622b0952f37aa8fc2ef33de2ce1102f6d047149e889f7e2e2727'),
 'bh':('r28bh/fixtures/intent-dispatch.elf',26181,'61e4015ee377354e3f6de60729dec578284d1230c49824b314450e43106cf27b'),
 'bundle':('r28ai/fixtures/bundle-inspect.elf',5317,'822efb907942ae90b2279bb7e5923f68bbb398f0f56650f7028d47fbde630b3f'),
 'plan':('r28ao/fixtures/recovery-plan.elf',18693,'a1cc5f869e389951f202ab446f8d42f84242cf517d6c9e338a92a085c50d3cdf'),
 'first':('r28av/fixtures/envelope-inspect.elf',5829,'f17fbd7e24b3f3c31fd94810f9d288f39bd7317e5cb14a3c057d0861bd45b70d'),
 'second':('r28bc/fixtures/stored-supervised-resync-inspect.elf',7365,'e1aa0dc33cfae2366f24e3d0f2dc73b6ab187c73ee6838ea56003b7f1af39742'),
}
FIRST_PINS=bytes.fromhex('131a0966ea6b2c630a12376034b775350c05efe17222d627355e09004f1f2709323f3be7cf2fa52d0e21051e71b90cacc1f053270105319c0f932af94a4fa544')
SECOND_PINS=bytes.fromhex('c11372951a442b0839cf4ba99774b2e0e64c6a3d43a2cdf5eefca2fea5481c7c90fa174fedd09056b097d2b5a4dc62747a472818b7faa977b351ae0b4be2a703')
DIRS=('bundles','authority','events','published');MODES=('summary','profile')
CSV=b'000001,000000,000000\n000001,010001,000001\n000000,000000,000000\n'
REPORTS={'summary':b'{"rows":3,"first":[1,0,0],"last":[0,0,0],"min":[0,0,0],"max":[1,10001,1]}\n',
 'profile':b'{"bytes":63,"rows":3,"fields":9,"empty_fields":0,"quoted_fields":0,"min_columns":3,"max_columns":3,"ragged_rows":0}\n'}
ROLE_LIMITS={'desktop.json':8192,**{f'{m}.json':2100 for m in MODES},
 **{f'{d}/{m}':limit for d,limit in zip(DIRS,(66320,232,848,1488)) for m in MODES}}
def req(ok,msg='evidence refused'):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).digest()
def digest(b):return sha(b).hex()
def line(obj):return (json.dumps(obj,separators=(',',':'),ensure_ascii=True)+'\n').encode()
def unique(pairs):
 d={}
 for k,v in pairs:req(k not in d,'duplicate JSON');d[k]=v
 return d
def parse(b):
 return json.loads(b.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def exact(d,keys):req(type(d) is dict and set(d)==set(keys),'schema')
def canonical(b):x=parse(b);req(line(x)==b,'noncanonical JSON');return x
def hex64(x):return type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None
def ident(s):return (s.st_dev,s.st_ino)
def meta(s):return (*ident(s),s.st_uid,s.st_gid,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def privdir(path,dirfd=None):
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=dirfd)
 try:
  s=os.fstat(fd);req(s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)==0o700,'private directory')
  return fd
 except BaseException:os.close(fd);raise
def read(fd,name,cap,private=True):
 req(re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9.-]{0,63}',name) is not None,'filename')
 before=os.stat(name,dir_fd=fd,follow_symlinks=False)
 def shape(s):return stat.S_ISREG(s.st_mode) and 0<s.st_size<=cap and (not private or s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)==0o600 and s.st_nlink==1)
 req(shape(before),'file shape')
 f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC|(os.O_NOATIME if private else 0),dir_fd=fd)
 try:
  s=os.fstat(f);req(shape(s) and meta(s)==meta(before),'changed file')
  data=bytearray()
  while len(data)<=cap:
   b=os.read(f,min(65536,cap+1-len(data)))
   if not b:break
   data.extend(b)
  req(len(data)==s.st_size and meta(s)==meta(os.fstat(f))==meta(os.stat(name,dir_fd=fd,follow_symlinks=False)),'changed file')
  return bytes(data),s
 finally:os.close(f)
def put(fd,name,b):
 f=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC|os.O_NOFOLLOW,0o600,dir_fd=fd)
 with os.fdopen(f,'wb') as out:out.write(b);out.flush();os.fsync(out.fileno())
def challenge():
 return dict(schema=SCHEMA,baseline=BASE,gate='physical-native-session',nonce=secrets.token_hex(32))
def challenge_ok(c):
 exact(c,('schema','baseline','gate','nonce'))
 req(c['schema']==SCHEMA and c['baseline']==BASE and c['gate']=='physical-native-session' and hex64(c['nonce']),'challenge mismatch')
def challenge_read(path):
 fd=privdir(path.parent)
 try:c=canonical(read(fd,path.name,4096)[0]);challenge_ok(c);return c
 finally:os.close(fd)
def display_number(display):
 m=re.fullmatch(r':(0|[1-9][0-9]{0,2})(?:\.[0-9]+)?',display)
 req(m is not None,'not a local display');return m.group(1)
def cookie_from_output(raw,number):
 req(len(raw)<=65536,'authorization output bound')
 cookies=set()
 for row in raw.splitlines():
  if not row.strip():continue
  parts=row.split()
  req(len(parts)==3,'invalid authorization record')
  name,protocol,cookie=parts
  if protocol!=b'MIT-MAGIC-COOKIE-1':continue
  req(re.fullmatch(rb'[^\x00-\x20]+:'+number.encode()+rb'(?:\.[0-9]+)?',name) is not None,'wrong display record')
  req(re.fullmatch(rb'[0-9a-fA-F]{32}',cookie) is not None,'invalid authorization record')
  cookies.add(bytes.fromhex(cookie.decode('ascii')))
 req(len(cookies)==1,'missing or ambiguous authorized cookie')
 return cookies.pop()
def xauth_output(display):
 # Only the owner's existing xauth selection, no credential sourcing fallback.
 # Never inherit stderr, print stdout, or put a cookie into argv or env.
 env={k:os.environ[k] for k in ('HOME','XAUTHORITY','XAUTHLOCALHOSTNAME') if k in os.environ};env['LC_ALL']='C'
 p=sp.Popen(['/usr/bin/xauth','list',display],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.DEVNULL,env=env)
 try:
  out=bytearray();deadline=time.monotonic()+8
  while True:
   left=deadline-time.monotonic()
   req(left>0 and select.select([p.stdout],[],[],left)[0],'authorization query timed out')
   b=os.read(p.stdout.fileno(),min(65536,65537-len(out)))
   if not b:break
   out.extend(b);req(len(out)<=65536,'authorization output bound')
  req(p.wait(timeout=max(.01,deadline-time.monotonic()))==0,'authorization query failed')
  return bytes(out)
 finally:
  if p.poll() is None:p.kill();p.wait()
  p.stdout.close()
def local_authority():
 display=os.environ.get('DISPLAY','');number=display_number(display)
 path='/tmp/.X11-unix/X'+number
 req(stat.S_ISSOCK(os.lstat(path).st_mode),'no local filesystem display socket')
 return path,cookie_from_output(xauth_output(display),number)
def preflight():
 osr={}
 for text in pathlib.Path('/etc/os-release').read_text().splitlines():
  if '=' in text:
   k,v=text.split('=',1)
   if k in ('ID','VERSION_ID'):osr[k]=v.strip('"')
 try:display_number(os.environ.get('DISPLAY',''));local=True
 except ValueError:local=False
 return dict(arch=platform.machine(),os_id=osr.get('ID'),os_version=osr.get('VERSION_ID'),page_size=os.sysconf('SC_PAGE_SIZE'),local_x11_display=local)
def sealed(key):
 rel,size,pin=PINS[key];path=ROOT/rel;parent=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:data,_=read(parent,path.name,size,False)
 finally:os.close(parent)
 req(len(data)==size and digest(data)==pin,'reviewed image mismatch')
 fd=os.memfd_create('pz-owner-reviewed',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
 try:
  p=0
  while p<len(data):
   n=os.write(fd,data[p:]);req(n>0,'image write');p+=n
  fcntl.fcntl(fd,1033,15);req(fcntl.fcntl(fd,1034)==15,'seal failure')
  req(os.pread(fd,size+1,0)==data,'sealed bytes mismatch')
  ro=os.open(f'/proc/self/fd/{fd}',os.O_RDONLY|os.O_CLOEXEC)
  try:
   req(ident(os.fstat(ro))==ident(os.fstat(fd)) and fcntl.fcntl(ro,1034)==15,'sealed reopen mismatch');return ro
  except BaseException:os.close(ro);raise
 finally:os.close(fd)
@contextlib.contextmanager
def pinned(keys):
 fds={}
 try:
  for k in keys:fds[k]=sealed(k)
  yield fds
 finally:
  for f in fds.values():os.close(f)
@contextlib.contextmanager
def grants(targets):
 copies={};backups={}
 try:
  for k,v in targets.items():copies[k]=fcntl.fcntl(v,fcntl.F_DUPFD_CLOEXEC,40)
  for k in targets:
   try:backups[k]=(fcntl.fcntl(k,fcntl.F_DUPFD_CLOEXEC,40),os.get_inheritable(k))
   except OSError as e:
    if e.errno!=9:raise
    backups[k]=None
  for k,v in copies.items():os.dup2(v,k)
  yield tuple(targets)
 finally:
  for k,b in backups.items():
   if b is None:
    try:os.close(k)
    except OSError:pass
   else:os.dup2(b[0],k,inheritable=b[1]);os.close(b[0])
  for v in copies.values():os.close(v)
def native(image,args,targets,input=b'',timeout=10,spawned=None):
 # Single-threaded owner process, exact sealed execution via held descriptor.
 e=fcntl.fcntl(image,fcntl.F_DUPFD_CLOEXEC,40)
 try:
  with grants(targets) as fds:
   p=sp.Popen([f'/proc/self/fd/{e}',*args],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(*fds,e),env={})
 finally:os.close(e)
 try:
  if spawned is not None:spawned()
  out,err=p.communicate(input,timeout=timeout)
 except BaseException:
  p.terminate()
  try:p.communicate(timeout=5)
  except sp.TimeoutExpired:p.kill();p.communicate()
  raise
 req(not err and len(out)<=65536,'native report refused')
 return p.returncode,out
def run_session(images,fds,sock,mode,cookie,seconds=180):
 targets=dict(zip(range(3,11),(sock.fileno(),*fds,images['bf'],images['bg'],images['bh'])))
 return native(images['session'],[mode,mode,mode,mode,str(seconds)],targets,cookie,seconds+10,spawned=sock.close)
def envelope(magic,pins,raw,line_bytes):
 b=struct.pack('<8s6I',magic,1,96,0,0,len(raw),len(line_bytes))+pins+raw+line_bytes
 return b+sha(b)
def verify_content(images,mode,raw,journal,first,second,report):
 # Strict portable success grammar from frozen ABIs. No host identity inferred.
 req(len(raw)>=289 and len(journal)==232 and 337<=len(first)<=848 and 465<=len(second)<=1488,'artifact bounds')
 magic,v,selector,r,c,p,res=struct.unpack_from('<8s6I',raw)
 req((magic,v,selector,c,p,res)==(b'PZWSES01',1,int(mode=='profile'),len(CSV),128,0) and 129<=r<=640 and len(raw)==32+r+c+p,'bundle framing')
 req(raw[32+128:32+r]==REPORTS[mode] and raw[32+r:32+r+c]==CSV,'not exact requested GUI rows')
 code,proof=native(images['bundle'],[],{},raw)
 req(code==0 and proof==raw[-128:],'native bundle inspector')
 name=mode.encode();n=len(name)
 ids=struct.unpack_from('<4Q',first,96+48)
 req(ids[:2]!=ids[2:],'duplicate authority')
 req(journal==struct.pack('<8sIIQQII64s128s',b'PZWAUT01',1,0,*ids[:2],n,0,name,proof),'journal mismatch')
 tok=first[96+144:96+176]
 body=struct.pack('<8s10I4Q64s32s',b'PZWOUT01',1,208,0,1,4,4,4,1,n,0,*ids,name,tok)
 raw1=body+sha(body)
 out1=dict(verification='consistent',status=0,admitted=1,attempted=4,completed=4,checked=4,final=1,name=mode,token=tok.hex(),record_body_sha256=raw1[-32:].hex())
 req(first==envelope(b'PZWSUP01',FIRST_PINS,raw1,line(out1)),'first tier mismatch')
 ids2=struct.unpack_from('<8Q',second,96+48)
 req(ids2[:4]==ids and len({ids2[:2],ids2[2:4],ids2[4:6]})==3,'second tier authority mismatch')
 body=struct.pack('<8s10I8Q32s32s64s64s',b'PZRSOUT1',1,336,0,1,2,2,2,0,n,n,*ids2,tok,first[-32:],name,name)
 raw2=body+sha(body)
 out2=dict(verification='resync-outcome-consistent',status=0,admitted=1,attempted=2,completed=2,checked=2,historical_wait_status=0,resync_wait_status=0,name=mode,stored_name=mode,expected_device=ids2[6],expected_inode=ids2[7],token=tok.hex(),envelope_body_sha256=first[-32:].hex(),record_body_sha256=raw2[-32:].hex())
 req(second==envelope(b'PZRSSUP1',SECOND_PINS,raw2,line(out2)),'second tier mismatch')
 j=canonical(report);w=j.get('workflow') if type(j) is dict else None;req(type(w) is dict,'report object')
 device,inode=w.get('stored_device'),w.get('stored_inode')
 req(type(device) is int and type(inode) is int and 0<=device<2**64 and 0<inode<2**64,'publication identity')
 nested=dict(inspection='supervised-resync-consistent',supervisor_wait_status=0,verifier_wait_status=0,supervised_body_sha256=second[-32:].hex(),receipt=out2)
 expected=dict(resync='stored-supervised-resynced',sync_attempted=2,sync_completed=2,sync_checked=2,stored_name=mode,stored_device=device,stored_inode=inode,stored_bytes=len(second),envelope=nested)
 req(report==line(dict(publisher_exit=0,workflow_exit=0,workflow=expected)),'final session report mismatch')
 return tok.hex(),ids2,(device,inode)
def verify_local(images,fds,mode,content,stats,report):
 tok,ids,last=content;actual=tuple(v for f in fds[:3] for v in ident(os.fstat(f)))
 req(actual==ids[:6] and ident(stats[2])==ids[6:] and ident(stats[3])==last,'origin identity mismatch')
 targets=dict(zip(range(4,8),fds))
 code,out=native(images['plan'],[],{k:targets[k] for k in (4,5)})
 plan=canonical(out);req(code==0 and plan['snapshot']=='leased-observed-stable' and plan['policy']=='PZWPLAN1','fresh plan failed')
 rows=[v for v in plan['entries'] if v['name']==mode]
 req(rows==[dict(name=mode,journal=1,bundle=1,pair=1,action='retry-resync',token=tok)],'fresh plan token mismatch')
 code,out=native(images['first'],[mode,tok,'0',mode],{k:targets[k] for k in (4,5,6)})
 obs=canonical(out);req(code==0 and obs['stored_device']==ids[6] and obs['stored_inode']==ids[7],'native first inspection failed')
 ctx=[mode,tok,'0',mode,obs['envelope']['envelope_body_sha256'],str(ids[6]),str(ids[7])]
 code,out=native(images['second'],[*ctx,'0',mode],targets)
 obs=canonical(out);req(code==0,'native second inspection failed')
 obs.pop('inspection')
 expected=dict(resync='stored-supervised-resynced',sync_attempted=2,sync_completed=2,sync_checked=2,**obs)
 req(line(dict(publisher_exit=0,workflow_exit=0,workflow=expected))==report,'native final report mismatch')
def packet_files(root,dirs):
 req(set(os.listdir(root))==set(DIRS)|{'desktop.json','summary.json','profile.json'} or set(os.listdir(root))==set(DIRS)|{'desktop.json','summary.json','profile.json','manifest.json'},'unexpected packet contents')
 for d,f in zip(DIRS,dirs):
  req(ident(os.stat(d,dir_fd=root,follow_symlinks=False))==ident(os.fstat(f)) and set(os.listdir(f))==set(MODES),'changed directory or unexpected evidence roles')
 files={};stats={}
 for name,limit in ROLE_LIMITS.items():
  if '/' in name:
   d,n=name.split('/');fd=dirs[DIRS.index(d)]
  else:fd=root;n=name
  files[name],stats[name]=read(fd,n,limit)
 return files,stats
def packet_semantics(c,files,stats,images,dirs=None):
 d=canonical(files['desktop.json'])
 req(d==dict(schema=SCHEMA,challenge=c,status='SELF_ATTESTED_SESSION_PASS',preflight=TARGET,physical_witness=True,accessibility='NOT_CERTIFIED',session_sha256=PINS['session'][2]),'owner assertion or target mismatch')
 origin=[]
 for mode in MODES:
  vals=[files[f'{d}/{mode}'] for d in DIRS];report=files[mode+'.json']
  content=verify_content(images,mode,*vals,report)
  origin.append(content)
  if dirs is not None:verify_local(images,dirs,mode,content,[stats[f'{d}/{mode}'] for d in DIRS],report)
 req(origin[0][1][:6]==origin[1][1][:6] and origin[0][1][6:]!=origin[1][1][6:] and origin[0][2][0]==origin[1][2][0] and origin[0][2]!=origin[1][2],'cross-mode authority mismatch')
def manifest_value(c,files):
 return dict(schema=SCHEMA,challenge=c,claimed_outcome='PASS_CANDIDATE',files=[dict(name=n,size=len(files[n]),sha256=digest(files[n])) for n in ROLE_LIMITS])
@contextlib.contextmanager
def packet_dirs(root):
 ds=[]
 try:
  for d in DIRS:ds.append(privdir(d,root))
  req(len({ident(os.fstat(f)) for f in [root,*ds]})==5,'duplicate directories')
  yield ds
 finally:
  for f in ds:os.close(f)
def verify(c,path,portable=False):
 challenge_ok(c);root=privdir(path)
 try:
  with packet_dirs(root) as dirs,pinned(('bundle',) if portable else ('bundle','plan','first','second')) as images:
   manifest=read(root,'manifest.json',8192)[0];files,stats=packet_files(root,dirs)
   req(manifest==line(manifest_value(c,files)),'manifest mismatch')
   packet_semantics(c,files,stats,images,None if portable else dirs)
   again,st2=packet_files(root,dirs);req(again==files and all(meta(stats[n])==meta(st2[n]) for n in files) and read(root,'manifest.json',8192)[0]==manifest,'changed packet')
  return dict(schema=SCHEMA,integrity='VERIFIED',native_origin_recheck=not portable,review='INDEPENDENT_REVIEW_REQUIRED',authenticated=False,gate_promoted=False,project_complete=False)
 finally:os.close(root)
def collect(c,path,interactive,witness):
 challenge_ok(c);path.mkdir(mode=0o700);root=privdir(path)
 result=dict(schema=SCHEMA,challenge=c,status='BLOCKED',preflight=preflight(),physical_witness=False,accessibility='NOT_CERTIFIED',session_sha256=PINS['session'][2])
 try:
  if not interactive or not witness or result['preflight']!=TARGET:return result
  try:
   display,cookie=local_authority()
   with pinned(PINS) as images:
    for d in DIRS:os.mkdir(d,0o700,dir_fd=root)
    with packet_dirs(root) as dirs:
     for mode in MODES:
      print(mode+': click Received + once; Export. Click Packed + once, then press Shift+Enter exactly once while Packed + is focused. Click Rejected + once; Export. Reset; Export. Close. Allow time for recovery (180s total).',flush=True)
      with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
       sock.settimeout(5);sock.connect(display);sock.settimeout(None)
       result['physical_witness']=True
       code,out=run_session(images,dirs,sock,mode,cookie)
      req(code==0,'native session non-success')
      vals=[];stats=[]
      for fd,limit in zip(dirs,(66320,232,848,1488)):
       b,s=read(fd,mode,limit);vals.append(b);stats.append(s)
      content=verify_content(images,mode,*vals,out)
      verify_local(images,dirs,mode,content,stats,out)
      put(root,mode+'.json',out)
     result['status']='SELF_ATTESTED_SESSION_PASS'
     put(root,'desktop.json',line(result))
     files,stats=packet_files(root,dirs)
     packet_semantics(c,files,stats,images,dirs)
     put(root,'manifest.json',line(manifest_value(c,files)))
  except (OSError,ValueError,TypeError,KeyError,struct.error,sp.SubprocessError):
   result['status']='FAIL' if result['physical_witness'] else 'BLOCKED'
   # If final validation fails after desktop.json creation, leave original
   # evidence intact but with no valid manifest; never overwrite.
  return result
 finally:
  if 'desktop.json' not in os.listdir(root):put(root,'desktop.json',line(result))
  os.close(root)
def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
 a=sub.add_parser('challenge');a.add_argument('challenge',type=pathlib.Path)
 a=sub.add_parser('preflight')
 for cmd in ('collect','verify'):
  a=sub.add_parser(cmd);a.add_argument('challenge',type=pathlib.Path);a.add_argument('packet',type=pathlib.Path)
  if cmd=='collect':a.add_argument('--interactive',action='store_true');a.add_argument('--witness-physical',action='store_true')
  else:a.add_argument('--portable',action='store_true');a.add_argument('--require-acceptance',action='store_true')
 a=p.parse_args()
 try:
  if a.cmd=='challenge':
   f=privdir(a.challenge.parent)
   try:put(f,a.challenge.name,line(challenge()))
   finally:os.close(f)
  elif a.cmd=='preflight':
   r=preflight();ok=False
   if r==TARGET:
    try:
     local_authority()
     with pinned(PINS):ok=True
    except (OSError,ValueError,sp.SubprocessError):pass
   print(line(dict(preflight=r,authorized_cookie_and_images=ok,status='READY_FOR_OWNER_RUN' if ok else 'BLOCKED')).decode(),end='')
   return 0 if ok else 3
  else:
   c=challenge_read(a.challenge)
   if a.cmd=='collect':
    r=collect(c,a.packet,a.interactive,a.witness_physical);print(r['status']);return {'BLOCKED':3,'FAIL':1,'SELF_ATTESTED_SESSION_PASS':0}[r['status']]
   r=verify(c,a.packet,a.portable);print(line(r).decode(),end='');return 3 if a.require_acceptance else 0
  return 0
 except (OSError,ValueError,TypeError,KeyError,AttributeError,struct.error,sp.SubprocessError,RecursionError):
  print('Owner evidence refused; check private directory, reviewed images, authorization and exact reports.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
