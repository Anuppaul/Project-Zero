"""Independent packaged lab oracle, no source-tree imports. Public test keys only."""
import array,ctypes as C,hashlib,json,mmap,os,pathlib,socket,struct,subprocess as sp,tempfile,time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=pathlib.Path(__file__).resolve().parent.parent
BIN=ROOT/'bin';LIB=ROOT/'lib';DATA=ROOT/'data';checks=0
def ck(cond,msg):
 global checks
 assert cond,msg
 checks+=1
def digest(b):return hashlib.sha256(b).digest()
def key(label):return Ed25519PrivateKey.from_private_bytes(digest(label.encode()))
def pub(k):return k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
AUTH=key('PZ R22-Q PUBLIC TEST ONLY deployment authorization')
SERVER=key('PZ R22-Q PUBLIC TEST ONLY authority response')
TRANS=key('PZ R22-O PUBLIC TRANSITION TEST ONLY 0')
RELEASE=key('PZ R22-L PUBLIC TEST ONLY 0')
PACKAGES=[LIB/'network-sdk-v1.0.bin',LIB/'network-sdk-v1.1.bin']
def record(seq,old,new):
 package=PACKAGES[new].read_bytes()
 m=b'PZREL001'+pub(RELEASE)+struct.pack('<II',new,len(package))+digest(package)
 manifest=m+RELEASE.sign(m)
 ck(manifest==(DATA/f'v{new}.manifest').read_bytes(),'release manifest reproduces')
 tr=struct.pack('<8sQII',b'PZTRN001',seq,old,new)
 return tr+TRANS.sign(tr)+manifest+package
def ticket(dep,rec):
 m=b'PZANCQ01'+(b'PZ-DEPLOYMENT-A!' if dep=='a' else b'PZ-DEPLOYMENT-B!')+struct.pack('<Q',1)+rec
 ck(len(m)==6599,'wire length')
 return m+AUTH.sign(m)
def fnv(b):
 h=14695981039346656037
 for x in b:h=((h^x)*1099511628211)&0xffffffffffffffff
 return h
def run(name,args=(),data=b'',expected=b'',code=0,fds=()):
 p=sp.run([BIN/name,*map(str,args)],input=data,capture_output=True,pass_fds=fds,timeout=10)
 ck((p.returncode,p.stdout,p.stderr)==(code,expected,b''),(name,p.returncode,len(p.stdout),code,p.stderr[:100]))
class Broker:
 def __init__(self,root,dep):
  self.a,self.b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
  self.a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
  self.fd=os.open(root,os.O_DIRECTORY)
  self.p=sp.Popen([BIN/'authority-handoff',str(self.a.fileno()),str(self.fd),dep,str(os.geteuid()),str(os.geteuid()),str(os.getpid()),str(os.geteuid()),str(os.getegid())],pass_fds=(self.a.fileno(),self.fd),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
  self.p.stdin.write(digest(b'PZ R22-Q PUBLIC TEST ONLY authority response')+pub(SERVER));self.p.stdin.close();self.a.close()
 def connect(self):
  a,b=socket.socketpair();self.b.sendmsg([b'C'],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[a.fileno()]))]);a.close();return b
 def close(self):
  self.b.close()
  try:ck((self.p.wait(timeout=8),self.p.stdout.read(),self.p.stderr.read())==(0,b'',b''),'broker clean exit')
  finally:
   if self.p.poll() is None:self.p.kill();self.p.wait()
   os.close(self.fd)
def client(br,dep,op='q',data=b'',expected=b'',code=0):
 with br.connect() as s:run('client',(s.fileno(),dep,op),data,expected,code,(s.fileno(),))
def cache(br,fd,dep,op='q',data=b'',expected=b'',code=0):
 with br.connect() as s:run('cache',(s.fileno(),fd,dep,op),data,expected,code,(s.fileno(),fd))
def exchange(br,fd,dep,body,code=0,mode='a'):
 expected=struct.pack('<QQ',len(body),fnv(body))+body if code==0 else b''
 with br.connect() as s:run('exchange',(s.fileno(),fd,dep,mode),struct.pack('<Q',len(body))+body,expected,code,(s.fileno(),fd))
 return expected
def ping(br,fd,dep,minor):
 a,b=socket.socketpair()
 with br.connect() as s:
  p=sp.Popen([BIN/'ping',str(s.fileno()),str(fd),dep,str(a.fileno())],pass_fds=(s.fileno(),fd,a.fileno()),stdout=sp.PIPE,stderr=sp.PIPE);a.close()
  with b:
   b.settimeout(5);data=b''
   while chunk:=b.recv(8192):data+=chunk
   body=b'PZ-PING-1';ck(data==b'PZE1\x01\x01\x00\x00'+struct.pack('<Q',len(body))+body,'ping frame')
   b.sendall(b'PZE1\x01\x02\x00\x00'+struct.pack('<QQ',len(body),fnv(body)));b.shutdown(socket.SHUT_WR)
  out,err=p.communicate(timeout=8);ck((p.returncode,out,err)==(0,struct.pack('<IQ',minor,fnv(body)),b''),'ping exact receipt')
def crc(b):
 c=0xffffffff
 for x in b:
  c^=x
  for _ in range(8):c=(c>>1)^(0x82f63b78 if c&1 else 0)
 return c^0xffffffff
def transaction(gen,entries):
 r=bytearray(4096);struct.pack_into('<QI4s',r,0,gen,len(entries),b'PZT1')
 for j,(k,v) in enumerate(sorted(entries.items())):
  o=16+j*256;struct.pack_into('<QII',r,o,k,len(v),0);r[o+16:o+16+len(v)]=v
 struct.pack_into('<I',r,4092,crc(r[:4092]));return bytes(r)
def raw_tests(tmp):
 libc=C.CDLL(None,use_errno=True);libc.mprotect.argtypes=(C.c_void_p,C.c_size_t,C.c_int);libc.munmap.argtypes=(C.c_void_p,C.c_size_t)
 maps=[]
 def raw(name,sig):
  code=(LIB/name).read_bytes();m=mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE);m.write(code)
  addr=C.addressof(C.c_char.from_buffer(m));ck(libc.mprotect(addr,len(code),mmap.PROT_READ|mmap.PROT_EXEC)==0,'raw RX mapping')
  maps.append(m);return sig(addr)
 try:
  sha=raw('sha256.bin',C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint64,C.c_void_p))
  for b in (b'',b'abc',bytes(range(256))*20):
   src=C.create_string_buffer(b);out=C.create_string_buffer(32)
   ck(sha(src,len(b),out)==0 and out.raw==digest(b),'native SHA256 oracle')
  load=raw('loader.bin',C.CFUNCTYPE(C.c_void_p,C.c_char_p));resolve=raw('resolver.bin',C.CFUNCTYPE(C.c_void_p,C.c_void_p,C.c_uint64,C.c_uint32,C.c_uint32))
  for p in PACKAGES:
   base=load(os.fsencode(p));ck(bool(base),'version aware native loader')
   try:
    ck(C.string_at(base,6335)==p.read_bytes(),'exact loaded snapshot')
    for i,offset in enumerate((160,4384,4518,5360,5530),1):ck(resolve(base,6335,i,1)==base+offset,'raw export offset')
    for args in ((6334,1,1),(6335,6,1),(6335,1,2)):ck(not resolve(base,*args),'wrong ABI rejected')
   finally:ck(libc.munmap(base,8192)==0,'unmap snapshot')
   b=b'local native payload';run('local-exchange',(p,'a'),struct.pack('<Q',len(b))+b,struct.pack('<QQ',len(b),fnv(b))+b)
  bad=tmp/'bad.bin';p=bytearray(PACKAGES[0].read_bytes());p[-1]^=1;bad.write_bytes(p)
  ck(not load(os.fsencode(bad)),'mutated image fails native loader')
  run('local-exchange',(bad,),struct.pack('<Q',0),code=3)
 finally:
  for m in maps:m.close()
def integration(tmp,dep):
 auth=tmp/f'auth-{dep}';cached=tmp/f'cache-{dep}';store=tmp/f'store-{dep}'
 for d in (auth,cached,store):d.mkdir(mode=0o700)
 fd=os.open(cached,os.O_DIRECTORY);br=Broker(auth,dep);records=[];receipts=[]
 try:
  client(br,dep,code=2);cache(br,fd,dep,code=2)
  for seq,old,new in ((1,0xffffffff,0),(2,0,1),(3,1,0)):
   rec=record(seq,old,new);auth_ticket=ticket(dep,rec)
   if seq==1:cache(br,fd,dep,'a',auth_ticket,rec)
   else:
    client(br,dep,'a',auth_ticket,rec)
    # Previous authentic cache is stale and must not execute.
    exchange(br,fd,dep,b'not authorized',code=3)
    cache(br,fd,dep,expected=rec)
   ck((auth/'active.pkg').read_bytes()==auth_ticket and (cached/'cache.pkg').read_bytes()==rec,'exact authoritative/cache bytes')
   body=(f'profile:{dep}:{seq}:'.encode()+bytes(range(256)))*2
   receipt=exchange(br,fd,dep,body);ping(br,fd,dep,new)
   receipts.append(digest(receipt));tr=transaction(seq,{1:receipts[-1],2:struct.pack('<Q',seq)});records.append(tr)
   run('store-commit',(store,),tr);run('store-get',(store,),struct.pack('<QQ',seq,1),receipts[-1])
   run('store-check',(store,));run('store-snapshot',(store,),expected=b'PZTV1\0\0\0'+struct.pack('<Q',seq)+b''.join(records))
   client(br,dep,'a',auth_ticket,rec,3)
   run('store-commit',(store,),tr,code=5)
  run('store-get',(store,),struct.pack('<QQ',1,1),receipts[0])
  run('store-get',(store,),struct.pack('<QQ',2**64-1,1),receipts[-1])
  (store/'.pz-txn-pending').write_bytes(b'torn');run('store-recover',(store,));ck(not (store/'.pz-txn-pending').exists(),'store recovery discards pending')
  (cached/'cache.pkg').write_bytes(b'bad');exchange(br,fd,dep,b'tampered',code=3)
  cache(br,fd,dep,expected=rec);exchange(br,fd,dep,b'repaired')
  client(br,'b' if dep=='a' else 'a',code=4)
 finally:br.close();os.close(fd)
def main():
 start=time.monotonic()
 with tempfile.TemporaryDirectory() as p:
  tmp=pathlib.Path(p);raw_tests(tmp)
  for dep in ('a','b'):integration(tmp,dep)
 print('TOTAL',checks,'packaged integration assertions; elapsed_s',round(time.monotonic()-start,3))
if __name__=='__main__':main()
