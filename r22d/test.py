import ctypes as C, pathlib, mmap, os, socket, time, fcntl, sys, hashlib, random, threading
ROOT=pathlib.Path(__file__).resolve().parent
class SDK:
 def __init__(self,lib=None):
  if lib:
   self.lib=C.CDLL(str(lib)); f=[self.lib.init,self.lib.receive,self.lib.transmit,self.lib.end]
  else:
   raw=(ROOT/'network.bin').read_bytes();self.mm=mmap.mmap(-1,len(raw),prot=3);self.mm.write(raw)
   base=C.addressof(C.c_char.from_buffer(self.mm));libc=C.CDLL(None)
   assert libc.mprotect(C.c_void_p(base),C.c_size_t(len(raw)),5)==0
   offsets={k:int(v,16) for v,k in (x.split() for x in (ROOT/'network.map').read_text().splitlines())}
   sigs=[(C.c_void_p,C.c_uint,C.c_uint,C.c_int,C.c_int),(C.c_void_p,C.c_void_p,C.c_size_t),(C.c_void_p,C.c_void_p,C.c_size_t),(C.c_void_p,)]
   f=[C.CFUNCTYPE(C.c_int,*sig)(base+offsets['sdk.'+name]) for name,sig in zip(('init','recv','send','eof'),sigs)]
  self.init,self.recv,self.send,self.eof=f
  for fun,args in zip(f,[(C.c_void_p,C.c_uint,C.c_uint,C.c_int,C.c_int),(C.c_void_p,C.c_void_p,C.c_size_t),(C.c_void_p,C.c_void_p,C.c_size_t),(C.c_void_p,)]):
   fun.argtypes=args;fun.restype=C.c_int
def tests(s):
 n=0;R=random.Random(2204)
 for length in [0,1,2,7,15,16,31,63,64,255,256,1024,4095,4096]:
  for pin in [0,os.getpid()]:
   a,b=socket.socketpair()
   with a,b:
    ctx=C.create_string_buffer(32);d=R.randbytes(length);out=C.create_string_buffer(length)
    assert s.init(ctx,32,1,a.fileno(),pin)==0
    assert s.send(ctx,d,length)==0
    assert b.recv(length,socket.MSG_WAITALL)==d
    b.sendall(d);b.shutdown(socket.SHUT_WR)
    assert s.recv(ctx,out,length)==0 and out.raw==d
    assert s.eof(ctx)==0;n+=1
 for kind in ('version','size','pin','fd','null','dgram','pipe','uninit','oversize','nullspan','premature','tail','reserved','deadline','reuse'):
  a,b=socket.socketpair()
  with a,b:
   ctx=C.create_string_buffer(32);p=a.fileno();flags=fcntl.fcntl(p,fcntl.F_GETFL)
   if kind=='version':assert s.init(ctx,32,2,p,0)==-1
   elif kind=='size':assert s.init(ctx,31,1,p,0)==-1
   elif kind=='pin':assert s.init(ctx,32,1,p,2147483647)==-1
   elif kind=='fd':assert s.init(ctx,32,1,-1,0)==-1
   elif kind=='null':assert s.init(None,32,1,p,0)==-1
   elif kind=='dgram':
    x,y=socket.socketpair(type=socket.SOCK_DGRAM)
    with x,y:assert s.init(ctx,32,1,x.fileno(),0)==-1
   elif kind=='pipe':
    x,y=os.pipe()
    try:assert s.init(ctx,32,1,x,0)==-1
    finally:os.close(x);os.close(y)
   elif kind=='uninit':assert s.recv(ctx,None,0)==-1 and s.send(None,None,0)==-1 and s.eof(ctx)==-1
   else:
    assert s.init(ctx,32,1,p,0)==0
    if kind=='oversize':assert s.send(ctx,b'x',4097)==-1
    elif kind=='nullspan':assert s.recv(ctx,None,1)==-1
    elif kind=='premature':b.shutdown(socket.SHUT_WR);assert s.recv(ctx,C.create_string_buffer(1),1)==-1
    elif kind=='tail':b.sendall(b'x');b.shutdown(socket.SHUT_WR);assert s.eof(ctx)==-1
    elif kind=='reserved':ctx[24]=b'x';assert s.send(ctx,None,0)==-1
    elif kind=='deadline':
     t=time.monotonic();assert s.recv(ctx,C.create_string_buffer(1),1)==-1;elapsed=time.monotonic()-t;assert .8<=elapsed<1.5;print('deadline',elapsed)
    elif kind=='reuse':assert s.send(ctx,None,1)==-1
    assert s.send(ctx,None,0)==-1
   if kind in ('version','size','pin','fd','null','dgram','pipe','uninit'):assert fcntl.fcntl(p,fcntl.F_GETFL)==flags
   n+=1
 # Independent contexts interleaved, separate deadlines and descriptors.
 a,b=socket.socketpair();c,d=socket.socketpair()
 with a,b,c,d:
  x=C.create_string_buffer(32);y=C.create_string_buffer(32)
  assert s.init(x,32,1,a.fileno(),0)==s.init(y,32,1,c.fileno(),0)==0
  assert s.send(x,b'A',1)==s.send(y,b'B',1)==0
  assert b.recv(1)==b'A' and d.recv(1)==b'B'
  assert s.recv(x,None,1)==-1 and s.send(y,b'C',1)==0 and d.recv(1)==b'C';n+=1
 # Guarded buffer edges and context canaries: PROT_NONE adjacent page.
 page=mmap.PAGESIZE; mm=mmap.mmap(-1,page*3,prot=3)
 base=C.addressof(C.c_char.from_buffer(mm));libc=C.CDLL(None)
 assert libc.mprotect(C.c_void_p(base),C.c_size_t(page),0)==0
 assert libc.mprotect(C.c_void_p(base+2*page),C.c_size_t(page),0)==0
 try:
  for length in (1,7,64,4096):
   for at in (base+page,base+2*page-length):
    a,b=socket.socketpair()
    with a,b:
     raw=C.create_string_buffer(b'Z'*48);ctx=C.addressof(raw)+8
     assert s.init(ctx,32,1,a.fileno(),0)==0
     data=R.randbytes(length);b.sendall(data)
     assert s.recv(ctx,at,length)==0 and C.string_at(at,length)==data
     assert s.send(ctx,at,length)==0 and b.recv(length,socket.MSG_WAITALL)==data
     assert raw.raw[:8]==b'Z'*8 and raw.raw[40:48]==b'Z'*8;n+=1
 finally:
  mm.close()
 print(n,'positive and negative cases passed')
if __name__=='__main__':
 tests(SDK())
 if len(sys.argv)>1:tests(SDK(pathlib.Path(sys.argv[1])))
