"""External offline reviewer/owner tool. Never a DBES runtime or gate promoter."""
import argparse,contextlib,fcntl,hashlib,os,pathlib,re,secrets,struct,subprocess as sp,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'r28bj'))
import owner_session as B
SCHEMA='PZDBES-REVIEW-LEDGER-1'
BASE='cac04cecb02b3734b6a25a4becae6604f82dc143'
GATE='physical-native-session'
PUB_PREFIX=bytes.fromhex('302a300506032b6570032100')
PRIV_PREFIX=bytes.fromhex('302e020100300506032b657004220420')
ZERO='0'*64
MAX=256
req,exact,line,canonical,digest,hex64=B.req,B.exact,B.line,B.canonical,B.digest,B.hex64
def keybytes(p):
 req(type(p) is str and re.fullmatch('[0-9a-f]{88}',p) is not None,'public key encoding')
 data=bytes.fromhex(p);req(data[:12]==PUB_PREFIX,'not Ed25519 SPKI');return data
def sigbytes(s):
 req(type(s) is str and re.fullmatch('[0-9a-f]{128}',s) is not None,'signature encoding');return bytes.fromhex(s)
def read_path(path,cap):
 fd=B.privdir(path.parent)
 try:return B.read(fd,path.name,cap)
 finally:os.close(fd)
def write_path(path,data):
 fd=B.privdir(path.parent)
 try:B.put(fd,path.name,data);os.fsync(fd)
 finally:os.close(fd)
def public(path):
 raw,_=read_path(path,44);keybytes(raw.hex());return raw.hex()
def private(path):
 raw,_=read_path(path,48);req(len(raw)==48 and raw[:16]==PRIV_PREFIX,'not unencrypted Ed25519 PKCS8 DER');return raw
@contextlib.contextmanager
def memory(data):
 fd=os.memfd_create('pz-review-data',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
 try:
  p=0
  while p<len(data):
   n=os.write(fd,data[p:]);req(n>0,'memfd write');p+=n
  fcntl.fcntl(fd,1033,15);req(fcntl.fcntl(fd,1034)==15,'memfd seal');os.lseek(fd,0,os.SEEK_SET);yield fd
 finally:os.close(fd)
def crypto(sign,key,payload,signature=b''):
 # OpenSSL is a locally installed external review dependency; no custom
 # crypto, no credential arguments/environment, no output of private key.
 with memory(key) as k,memory(payload) as m,memory(signature) as s:
  path=lambda f:f'/proc/self/fd/{f}'
  args=['/usr/bin/openssl','pkeyutl','-sign' if sign else '-verify','-rawin','-keyform','DER','-inkey',path(k),'-in',path(m)]
  if not sign:args+=['-pubin','-sigfile',path(s)]
  p=sp.run(args,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(k,m,s),env={'LC_ALL':'C'},timeout=10)
  req(p.returncode==0,'signature operation refused')
  if sign:req(len(p.stdout)==64 and not p.stderr,'signature shape');return p.stdout
def message(domain,payload):return b'PZDBES-REVIEW-LEDGER-1\x00'+domain.encode('ascii')+b'\x00'+line(payload)
def signed(domain,payload,priv,pub):
 sig=crypto(True,priv,message(domain,payload));crypto(False,keybytes(pub),message(domain,payload),sig)
 return dict(payload=payload,signature=sig.hex())
def verify_signed(domain,doc,pub):
 exact(doc,('payload','signature'));req(type(doc['payload']) is dict,'payload')
 crypto(False,keybytes(pub),message(domain,doc['payload']),sigbytes(doc['signature']));return doc['payload']
def policy_ok(doc,pin):
 req(hex64(pin),'out-of-band owner key fingerprint required')
 exact(doc,('payload','signature'));p=doc['payload']
 exact(p,('schema','baseline','gate','ledger_id','owner_public','reviewer_public','epoch'))
 req(p['schema']==SCHEMA and p['baseline']==BASE and p['gate']==GATE and hex64(p['ledger_id']) and type(p['epoch']) is int and p['epoch']==1,'policy scope')
 owner=keybytes(p['owner_public']);reviewer=keybytes(p['reviewer_public'])
 req(digest(owner)==pin and owner!=reviewer,'untrusted owner or non-distinct reviewer')
 verify_signed('policy',doc,p['owner_public']);return p
def policy_body(owner,reviewer):
 return dict(schema=SCHEMA,baseline=BASE,gate=GATE,ledger_id=secrets.token_hex(32),owner_public=owner,reviewer_public=reviewer,epoch=1)
def head_at(state,seq):
 req(type(seq) is int and 0<=seq<=len(state['heads'])-1,'checkpoint sequence')
 return state['heads'][seq]
def checkpoint_body(state,seq):
 return dict(schema=SCHEMA,ledger_id=state['policy']['ledger_id'],policy_sha256=state['policy_hash'],sequence=seq,head_sha256=head_at(state,seq))
def anchor_ok(state,doc,exact_head=True):
 c=verify_signed('checkpoint',doc,state['policy']['owner_public'])
 exact(c,('schema','ledger_id','policy_sha256','sequence','head_sha256'))
 req(c==checkpoint_body(state,c['sequence']),'checkpoint mismatch')
 if exact_head:req(c['sequence']==len(state['entries']),'checkpoint does not match current head')
 return c
def entry_ok(state,doc,seq,prev,nonces,packets):
 e=verify_signed('review',doc,state['policy']['reviewer_public'])
 exact(e,('schema','ledger_id','policy_sha256','sequence','previous_sha256','challenge_sha256','challenge_nonce','packet_manifest_sha256','verification','decision','gate_promoted','authenticated_physical_witness'))
 req(e['schema']==SCHEMA and e['ledger_id']==state['policy']['ledger_id'] and e['policy_sha256']==state['policy_hash'] and type(e['sequence']) is int and e['sequence']==seq and e['previous_sha256']==prev,'review chain mismatch')
 req(all(hex64(e[k]) for k in ('challenge_sha256','challenge_nonce','packet_manifest_sha256')),'review digest shape')
 req(e['verification'] in ('PORTABLE_CONTENT','ORIGIN_NATIVE_RECHECK') and e['decision'] in ('REVIEWED_CANDIDATE','REJECTED_CANDIDATE') and e['gate_promoted'] is False and e['authenticated_physical_witness'] is False,'review semantics')
 req(e['challenge_nonce'] not in nonces and e['packet_manifest_sha256'] not in packets,'replay detected')
 nonces.add(e['challenge_nonce']);packets.add(e['packet_manifest_sha256']);return e
def filename(seq):return f'entry-{seq:06d}.json'
@contextlib.contextmanager
def locked(path,exclusive=False):
 fd=B.privdir(path)
 try:
  fcntl.flock(fd,(fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)|fcntl.LOCK_NB)
  yield fd
 finally:os.close(fd)
def scan(fd,pin):
 names=set(os.listdir(fd));req('policy.json' in names and len(names)<=MAX+1,'ledger shape')
 raw,pstat=B.read(fd,'policy.json',4096);doc=canonical(raw);p=policy_ok(doc,pin)
 state=dict(policy=p,policy_hash=digest(raw),heads=[ZERO],entries=[],nonces=set(),packets=set())
 count=len(names)-1
 req(names=={'policy.json'}|{filename(i) for i in range(1,count+1)},'ledger missing/extra record')
 saved={'policy.json':(raw,pstat)}
 for i in range(1,count+1):
  n=filename(i);b,s=B.read(fd,n,4096);d=canonical(b)
  e=entry_ok(state,d,i,state['heads'][-1],state['nonces'],state['packets'])
  state['entries'].append(e);state['heads'].append(digest(b));saved[n]=(b,s)
 req(set(os.listdir(fd))==names,'ledger changed')
 for n,(b,s) in saved.items():
  other,t=B.read(fd,n,4096);req(other==b and B.meta(s)==B.meta(t),'ledger changed')
 return state
def anchor_read(path):
 raw,_=read_path(path,4096);return canonical(raw)
def separate(path,ledger):
 # Explicit independent checkpoint directory; no checkpoint file inside
 # the ledger. Reviewer/owner must independently retain actual latest bytes.
 a=B.privdir(path.parent);b=B.privdir(ledger)
 try:req(B.ident(os.fstat(a))!=B.ident(os.fstat(b)),'checkpoint must be external')
 finally:os.close(a);os.close(b)
def initialize(ledger,owner,reviewer,owner_key,pin,checkpoint):
 p=policy_body(public(owner),public(reviewer));req(digest(keybytes(p['owner_public']))==pin,'owner fingerprint mismatch')
 raw=line(signed('policy',p,private(owner_key),p['owner_public']));policy_ok(canonical(raw),pin)
 ledger.mkdir(mode=0o700)
 with locked(ledger,True) as fd:
  separate(checkpoint,ledger);B.put(fd,'policy.json',raw);os.fsync(fd);st=scan(fd,pin)
  write_path(checkpoint,line(signed('checkpoint',checkpoint_body(st,0),private(owner_key),p['owner_public'])))
 return dict(status='GENESIS_CREATED',sequence=0,gate_promoted=False)
def packet_binding(challenge_path,packet,portable):
 # Bind the independently supplied challenge and manifest bytes to the
 # exact BJ verification performed between stable reads.
 raw,cs=read_path(challenge_path,4096);c=canonical(raw);B.challenge_ok(c)
 root=B.privdir(packet)
 try:
  manifest,ms=B.read(root,'manifest.json',8192)
  r=B.verify(c,packet,portable)
  after,mt=B.read(root,'manifest.json',8192)
  cr,ct=read_path(challenge_path,4096)
  check=B.privdir(packet)
  try:req(B.ident(os.fstat(root))==B.ident(os.fstat(check)),'packet directory changed')
  finally:os.close(check)
  req(after==manifest and B.meta(ms)==B.meta(mt) and raw==cr and B.meta(cs)==B.meta(ct),'packet binding changed')
  req(r['integrity']=='VERIFIED' and r['native_origin_recheck'] is (not portable) and r['authenticated'] is False and r['gate_promoted'] is False,'packet verification refused')
  return digest(raw),c['nonce'],digest(manifest),'PORTABLE_CONTENT' if portable else 'ORIGIN_NATIVE_RECHECK'
 finally:os.close(root)
def append(ledger,pin,checkpoint,review_key,challenge_path,packet,portable,decision):
 req(decision in ('REVIEWED_CANDIDATE','REJECTED_CANDIDATE'),'explicit review decision required')
 separate(checkpoint,ledger)
 with locked(ledger,True) as fd:
  state=scan(fd,pin);anchor_ok(state,anchor_read(checkpoint));seq=len(state['entries'])+1;req(seq<=MAX,'ledger full')
  ch,nonce,manifest,mode=packet_binding(challenge_path,packet,portable)
  e=dict(schema=SCHEMA,ledger_id=state['policy']['ledger_id'],policy_sha256=state['policy_hash'],sequence=seq,previous_sha256=state['heads'][-1],challenge_sha256=ch,challenge_nonce=nonce,packet_manifest_sha256=manifest,verification=mode,decision=decision,gate_promoted=False,authenticated_physical_witness=False)
  doc=signed('review',e,private(review_key),state['policy']['reviewer_public'])
  entry_ok(state,doc,seq,state['heads'][-1],state['nonces'],state['packets'])
  # Recheck actual exact predecessor before append. Create exclusive, no
  # overwrite, fsync file and directory. Crash residue fails closed.
  check=scan(fd,pin);req(check['heads']==state['heads'] and check['policy_hash']==state['policy_hash'],'ledger changed');anchor_ok(check,anchor_read(checkpoint))
  B.put(fd,filename(seq),line(doc));os.fsync(fd);final=scan(fd,pin)
  req(final['heads']==state['heads']+[digest(line(doc))],'append verification failed')
  return dict(status='SIGNED_REVIEW_PENDING_OWNER_CHECKPOINT',sequence=seq,head_sha256=final['heads'][-1],gate_promoted=False)
def checkpoint(ledger,pin,previous,output,owner_key):
 separate(previous,ledger);separate(output,ledger)
 with locked(ledger) as fd:
  state=scan(fd,pin);last=anchor_ok(state,anchor_read(previous),False)
  req(len(state['entries'])==last['sequence']+1,'owner checkpoint requires exactly one new review')
  body=checkpoint_body(state,len(state['entries']))
  raw=line(signed('checkpoint',body,private(owner_key),state['policy']['owner_public']))
  write_path(output,raw)
  return dict(status='OWNER_CHECKPOINT_CREATED',sequence=body['sequence'],head_sha256=body['head_sha256'],gate_promoted=False)
def verify(ledger,pin,checkpoint):
 separate(checkpoint,ledger)
 with locked(ledger) as fd:
  st=scan(fd,pin);anchor_ok(st,anchor_read(checkpoint))
  return dict(schema=SCHEMA,status='SIGNED_CHAIN_AND_CHECKPOINT_VERIFIED',sequence=len(st['entries']),head_sha256=st['heads'][-1],review_signatures_verified=True,owner_key_fingerprint=pin,authenticated_physical_witness=False,gate_promoted=False,project_complete=False)
def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
 a=sub.add_parser('fingerprint');a.add_argument('public',type=pathlib.Path)
 for cmd in ('init','append','checkpoint','verify'):
  a=sub.add_parser(cmd);a.add_argument('ledger',type=pathlib.Path);a.add_argument('--owner-pin',required=True)
  if cmd=='init':
   for n in ('owner-public','reviewer-public','owner-key','checkpoint'):a.add_argument('--'+n,required=True,type=pathlib.Path)
  elif cmd=='append':
   for n in ('checkpoint','reviewer-key','challenge','packet'):a.add_argument('--'+n,required=True,type=pathlib.Path)
   a.add_argument('--portable',action='store_true');a.add_argument('--decision',required=True,choices=('REVIEWED_CANDIDATE','REJECTED_CANDIDATE'))
  elif cmd=='checkpoint':
   for n in ('previous','output','owner-key'):a.add_argument('--'+n,required=True,type=pathlib.Path)
  else:
   a.add_argument('--checkpoint',required=True,type=pathlib.Path);a.add_argument('--require-acceptance',action='store_true')
 a=p.parse_args()
 try:
  if a.cmd=='fingerprint':print(digest(keybytes(public(a.public))));return 0
  if a.cmd=='init':r=initialize(a.ledger,a.owner_public,a.reviewer_public,a.owner_key,a.owner_pin,a.checkpoint)
  elif a.cmd=='append':r=append(a.ledger,a.owner_pin,a.checkpoint,a.reviewer_key,a.challenge,a.packet,a.portable,a.decision)
  elif a.cmd=='checkpoint':r=checkpoint(a.ledger,a.owner_pin,a.previous,a.output,a.owner_key)
  else:r=verify(a.ledger,a.owner_pin,a.checkpoint)
  print(line(r).decode(),end='');return 3 if a.cmd=='verify' and a.require_acceptance else 0
 except (OSError,ValueError,KeyError,TypeError,AttributeError,RecursionError,struct.error,sp.SubprocessError):
  print('Review ledger refused; check explicit trust pin, private paths, signatures, current checkpoint and evidence.',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
