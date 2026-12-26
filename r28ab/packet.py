"""Independent external review intake, deliberately not an attestation engine."""
import argparse,hashlib,json,os,pathlib,re,secrets,stat,subprocess,sys
from audit import BASE,ROOT,canonical,require,digest
SCHEMA='PZDBES-OWNER-REVIEW-1'
LIMIT=2*1024*1024
# Fixed names, no user-directed path traversal or executable payloads.
GATES={
 'actual-local-display-path':('local-gate.json','local.txt','path.txt'),
 'physical-desktop':('desktop.json','summary.receipt','profile.receipt'),
 'accessibility':('accessibility.txt','desktop.json'),
 'codex-thread':('codex.json',),
 'hosted-model':('hosted.json','provider-review.txt'),
 'dependency-record':('dependency.json','wheel-review.txt'),
 'dependency-footprint':('dependency.json','resource-review.txt'),
 'legal-vulnerability':('sbom.json','legal-review.txt','security-review.txt'),
 'production-signing':('key-policy.txt','signature-review.txt'),
 'physical-durability':('durability-review.txt',),
 'runtime-security':('security-review.txt',),
 'authenticated-evidence-ledger':('trust-policy.txt','review-record.txt'),
 'search-characterization':('search-review.txt',),
 'native-export-sinks':('sink-review.txt',),
 'final-fair-comparison':('comparison-review.txt',)
}
HEX=re.compile('[0-9a-f]{64}').fullmatch
def unique(pairs):
 d={}
 for k,v in pairs:
  require(k not in d,'duplicate JSON key');d[k]=v
 return d
def parse(b):
 return json.loads(b.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON value')))
def exact(d,keys):
 require(type(d) is dict and set(d)==set(keys),'unexpected JSON schema')
def hex64(x):return type(x) is str and HEX(x) is not None
def create(gate):
 require(gate in GATES,'unknown gate')
 return dict(schema=SCHEMA,baseline_commit=BASE,gate=gate,nonce=secrets.token_hex(32),required=list(GATES[gate]))
def challenge_ok(c):
 exact(c,('schema','baseline_commit','gate','nonce','required'))
 require(c['schema']==SCHEMA and c['baseline_commit']==BASE and type(c['gate']) is str and c['gate'] in GATES and hex64(c['nonce']) and c['required']==list(GATES[c['gate']]),'invalid challenge')
# Explicit private packet directory. Only bounded regular single-link files
# opened by name relative to the directory; no symlink, device, FIFO reads.
def read_entry(fd,name,max_size=LIMIT):
 require(type(name) is str and re.fullmatch('[a-z][a-z0-9.-]{0,63}',name) is not None,'invalid evidence name')
 before=os.stat(name,dir_fd=fd,follow_symlinks=False)
 require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<before.st_size<=max_size,'invalid file shape')
 f=os.open(name,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
 try:
  s=os.fstat(f);require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=max_size and (s.st_dev,s.st_ino)==(before.st_dev,before.st_ino),'invalid file shape')
  data=bytearray()
  while len(data)<=max_size:
   b=os.read(f,min(65536,max_size+1-len(data)))
   if not b:break
   data.extend(b)
  t=os.fstat(f);n=os.stat(name,dir_fd=fd,follow_symlinks=False)
  key=lambda z:(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns,z.st_nlink)
  require(len(data)==s.st_size and key(s)==key(t)==key(n),'changed evidence file')
  return bytes(data)
 finally:os.close(f)
def folder(path):
 fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  s=os.fstat(fd);require(s.st_uid==os.geteuid() and s.st_mode&0o077==0,'packet directory must be private to owner')
  return fd
 except BaseException:os.close(fd);raise
def roles(c,outcome):
 require(outcome in ('PASS_CANDIDATE','BLOCKED','FAIL'),'invalid outcome')
 return tuple(c['required']) if outcome=='PASS_CANDIDATE' else ('reason.txt',)
LOCAL_ROWS=(
 'private mount user network namespaces actual Xorg filesystem socket',
 'Xorg TCP transport disabled','frozen v4 real absolute local path baseline',
 'actual local Xorg rejects empty cookie','actual local Xorg rejects wrong cookie',
 'fragmented correct cookie on direct filesystem path accepted',
 'direct path owns exactly one CLOEXEC display socket','actual local mouse keyboard and explicit CSV',
 'centered local-path resize exact canvas','local shrink restore preserves logical state',
 'actual local-path window screenshot','standard WM close via actual local socket no implicit export',
 '107-byte absolute pathname accepted via real Xorg alias',
 *('native direct path refusal '+x for x in ('108-byte pathname','relative pathname','empty selector','missing pathname','directory pathname','regular-file pathname','dangling symlink')),
 'real local Xorg client disconnect exits 3','real local Xorg shutdown exits 3','local path refused after server shutdown')
PATH_ROWS=(
 'invalid short cookie makes no connection','invalid oversized cookie makes no connection',
 'exact cookie without EOF does not connect','EOF admits actual Unix connection and exact MIT cookie frame',
 'empty cookie sends exact no-auth header to synthetic local peer','borrowed listening Unix socket rejected before write',
 'stale Unix socket inode refused','actual 107-byte Unix listener pathname and exact auth frame','108-byte pathname refused before connection')
def semantics(g,files):
 if g=='actual-local-display-path':
  d=parse(files['local-gate.json']);exact(d,('actual_local_Xorg','filesystem_path_peer','milestone_complete'))
  require(d['milestone_complete'] is True,'no passing local gate')
  for k,n in [('actual_local_Xorg','local.txt'),('filesystem_path_peer','path.txt')]:
   x=d[k];require(x['status']=='PASS' and type(x['passing_groups']) is int and x['passing_groups']>0,'nonpassing local subgate')
   lines=files[n].decode().splitlines()
   require(tuple(lines)==(LOCAL_ROWS if n=='local.txt' else PATH_ROWS) and len(lines)==x['passing_groups'],'local exact group sequence')
 elif g=='codex-thread':
  d=parse(files['codex.json']);require(d['thread_acceptance']=='PASS' and d['blocker'] is None,'Codex thread not PASS')
  names=[r['case'] for r in d['results'] if r['status']=='PASS']
  require(len(names)==len(d['results'])==len(set(names)) and 'actual read-only Codex thread created' in names,'missing actual thread')
  for p in ('pz_author','pz_author_v2'):
   for op in ('contract','build','validate','repair','explicit save','duplicate refusal','no implicit save'):
    require(p+' real Codex '+op in names,'missing actual thread tool')
 elif g=='physical-desktop':
  d=parse(files['desktop.json']);require(d.get('schema')=='PZDBES-PHYSICAL-RECEIPT-2' and d['status']=='SELF_ATTESTED_RECEIPTS_PASS' and d['physical_witness'] is True and d['publisher_sha256']=='c9cb027e5490b180c0bf789b2af6a5422baa4b2e96acc41c1d1d371a7ec4a065','missing owner observation')
  require(d['preflight']=={'arch':'x86_64','os_id':'ubuntu','os_version':'26.04','page_size':4096,'local_x11_display':True},'wrong target')
  for mode in ('summary','profile'):
   b=files[mode+'.receipt'];require(d['receipts'][mode]==digest(b),'receipt digest mismatch')
   ins=ROOT/'r28aa/fixtures/receipt-inspect.elf';require(not ins.is_symlink() and digest(ins.read_bytes())=='33f4ac9030fbbaf730d53cdb9b6b8ed73125c0e9250236a1ec3db2461c8d7145','inspector pin');p=subprocess.run([ins],input=b,capture_output=True,timeout=5)
   require(p.returncode==0 and not p.stderr and p.stdout==(ROOT/f'r28aa/{mode}-report.json').read_bytes() and b[12:16]==int(mode=='profile').to_bytes(4,'little'),'unexpected physical report')
 elif g=='hosted-model':
  d=parse(files['hosted.json'])
  # Existing native challenge verifier records artifact results, not provider identity.
  exact(d,('schema','challenge_sha256','request_sha256','before_sha256','after_sha256','patch_sha256','exact_native_replay','exclusive_save','bounded_isolated_execution','provider_provenance','hosted_model_acceptance'))
  require(d['schema']=='PZDBES-HOSTED-ARTIFACT-RECEIPT-1' and all(hex64(d[n]) for n in ('challenge_sha256','request_sha256','before_sha256','after_sha256','patch_sha256')) and all(d[n]=='PASS' for n in ('exact_native_replay','exclusive_save','bounded_isolated_execution')) and d['provider_provenance']=='UNVERIFIED' and d['hosted_model_acceptance']=='OPEN','hosted artifact evidence incomplete or synthetic')
 elif g=='dependency-record':
  d=parse(files['dependency.json']);require(d['schema']=='PZDBES-DEPENDENCY-AUDIT-1','dependency schema')
  m=d['optional_mcp'];require(type(m['hashed_record_entries']) is int and m['hashed_record_entries']>0 and m['verified_record_entries']==m['hashed_record_entries'] and m['issues']==[],'unresolved installed RECORD issue')
 # Other gates deliberately require an independent domain review, not keyword matching.
def manifest(c,path,outcome):
 challenge_ok(c);names=roles(c,outcome);fd=folder(path)
 try:
  require(set(os.listdir(fd))==set(names),'unexpected packet contents')
  rows=[]
  for n in names:
   b=read_entry(fd,n);rows.append(dict(name=n,size=len(b),sha256=digest(b)))
  m=dict(schema=SCHEMA,challenge=c,claimed_outcome=outcome,files=rows)
  # Create exclusively with owner-only permissions, never replace.
  f=os.open('manifest.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd)
  with os.fdopen(f,'wb') as out:out.write(canonical(m))
  return m
 finally:os.close(fd)
def verify(c,path):
 challenge_ok(c);fd=folder(path)
 try:
  m=parse(read_entry(fd,'manifest.json'))
  exact(m,('schema','challenge','claimed_outcome','files'));require(m['schema']==SCHEMA and m['challenge']==c,'wrong challenge')
  names=roles(c,m['claimed_outcome']);require(type(m['files']) is list and len(m['files'])==len(names),'wrong file count')
  require(set(os.listdir(fd))==set(names)|{'manifest.json'},'unexpected packet contents')
  fs={}
  for n,row in zip(names,m['files']):
   exact(row,('name','size','sha256'));require(row['name']==n and type(row['size']) is int and hex64(row['sha256']),'invalid descriptor')
   b=read_entry(fd,n);require(row['size']==len(b) and row['sha256']==digest(b),'hash mismatch')
   if n.endswith('.json'):parse(b)
   elif n.endswith('.txt'):require(bool(b.decode('utf-8').strip()),'empty text')
   fs[n]=b
  if m['claimed_outcome']=='PASS_CANDIDATE':semantics(c['gate'],fs)
  return dict(schema=SCHEMA,baseline_commit=BASE,gate=c['gate'],nonce=c['nonce'],claimed_outcome=m['claimed_outcome'],integrity='VERIFIED',review='INDEPENDENT_REVIEW_REQUIRED',authenticated=False,gate_promoted=False,dbes_production='NOT_ACCEPTED',project_complete=False)
 finally:os.close(fd)
def read_challenge(path):
 # Explicit standalone caller input, no symlink/device/FIFO or unbounded input.
 fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:return parse(read_entry(fd,path.name,16384))
 finally:os.close(fd)
def main():
 p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True)
 a=sp.add_parser('challenge');a.add_argument('gate',choices=GATES);a.add_argument('challenge',type=pathlib.Path)
 for cmd in ('manifest','verify'):
  a=sp.add_parser(cmd);a.add_argument('challenge',type=pathlib.Path);a.add_argument('packet',type=pathlib.Path)
  if cmd=='manifest':a.add_argument('outcome',choices=('PASS_CANDIDATE','BLOCKED','FAIL'))
  else:a.add_argument('--require-acceptance',action='store_true')
 a=p.parse_args()
 try:
  if a.cmd=='challenge':
   fd=os.open(a.challenge,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_CLOEXEC,0o600)
   with os.fdopen(fd,'wb') as f:f.write(canonical(create(a.gate)))
  else:
   c=read_challenge(a.challenge)
   if a.cmd=='manifest':manifest(c,a.packet,a.outcome)
   else:
    print(canonical(verify(c,a.packet)).decode(),end='')
    if a.require_acceptance:return 3
  return 0
 except (ValueError,KeyError,TypeError,OSError,UnicodeError,RecursionError,subprocess.SubprocessError):
  print('Evidence intake rejected; check local packet schema, authority, bytes and gate requirements.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
