"""External native ABI and independent X11 protocol peer oracle."""
import argparse, csv, ctypes as C, mmap, os, random, socket, struct, subprocess as sp
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--fixtures',type=Path,required=True);p.add_argument('--root',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 f=a.fixtures.resolve();root=a.root.resolve();rows=[]
 def ok(s):rows.append((s,'PASS'))
 maps=[]
 def native(id,result,*args):
  # External verification only. Load exact catalog bytes; no instruction synthesis.
  m=mmap.mmap(-1,4096,prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC);m.write((f/f'{id}.bin').read_bytes())
  maps.append(m);return C.CFUNCTYPE(result,*args)(C.addressof(C.c_char.from_buffer(m)))
 hit=native(107,C.c_int32,C.c_uint64,C.c_int32,C.c_int32)
 draw=native(108,C.c_int32,C.c_void_p,C.c_uint32,C.c_uint32,C.c_uint64)
 toggle=native(109,C.c_int32,C.c_uint32,C.c_uint32,C.c_uint32)
 def pack(r):return int.from_bytes(struct.pack('<hhHH',*r),'little')
 rng=random.Random(26005)
 rects=[(0,0,0,0),(-32768,-32768,65535,65535),(32767,32767,65535,65535),(200,55,100,40),(-5,-4,1,1),(0,0,1,0),(0,0,0,1)]
 rects += [(rng.randrange(-32768,32768),rng.randrange(-32768,32768),rng.randrange(65536),rng.randrange(65536)) for _ in range(200)]
 for i,r in enumerate(rects):
  x,y,w,h=r
  for xx in (x-1,x,x+w-1,x+w,-2**31,2**31-1):
   for yy in (y-1,y,y+h-1,y+h,-2**31,2**31-1):
    assert hit(pack(r),xx,yy)==int(x<=xx<x+w and y<=yy<y+h),(r,xx,yy)
  ok(f'geometry-{i}-36-points')
  b=C.create_string_buffer(b'Z'*24,24)
  d,g=rng.getrandbits(32),rng.getrandbits(32)
  assert draw(C.addressof(b)+2,d,g,pack(r))==20
  assert b.raw==b'ZZ'+struct.pack('<BBHIIhhHH',70,0,5,d,g,*r)+b'ZZ'
  ok(f'draw-{i}-canaries')
 assert draw(None,0,0,0)==-22;ok('draw-null')
 for s in (0,1,2,0xffffffff):
  for h in (0,1,2,0xffffffff):
   for b in (0,1,2,3,0xffffffff):
    want=-22 if s>1 or h>1 else s^(h if b==1 else 0)
    assert toggle(s,h,b)==want
    ok(f'toggle-{s}-{h}-{b}')
 # Independent peer: actual TCP stream and native child, X11 request decoding
 # without a real X server. Auth cookie is synthetic and not a desktop secret.
 exe=f/'signal-panel';cookie=bytes(range(16));WIN=0x02000001;GC=WIN+1;FONT=WIN+2
 def exact(sock,n):
  b=b''
  while len(b)<n:
   chunk=sock.recv(n-len(b));assert chunk,('unexpected EOF',n,len(b));b+=chunk
  return b
 def request(sock):
  head=exact(sock,4);n=struct.unpack_from('<H',head,2)[0];assert 1<=n<=4096
  return head+exact(sock,n*4-4)
 def launch(inp=cookie):
  # FD 3 is the first free descriptor in a clean subprocess, explicitly
  # passed through shell exec after binding a fresh loopback listener.
  listener=socket.socket();listener.bind(('127.0.0.1',0));listener.listen(1)
  c=socket.create_connection(listener.getsockname());s,_=listener.accept();listener.close();s.settimeout(3)
  proc=sp.Popen(['bash','-c','exec 3<&"$1"; exec "$2" fd','peer',str(c.fileno()),str(exe)],pass_fds=(c.fileno(),),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
  c.close();proc.stdin.write(inp);proc.stdin.close();return proc,s
 def dinner(proc,s,want):
  s.close();assert proc.wait(timeout=3)==want;assert not proc.stdout.read() and not proc.stderr.read()
 def setup(proc,s):
  assert exact(s,48)==struct.pack('<BBHHHHH',108,0,11,0,18,16,0)+b'MIT-MAGIC-COOKIE-1\0\0'+cookie
  body=bytearray(72);struct.pack_into('<III',body,0,1,0x02000000,0x1fffff);body[20]=1
  struct.pack_into('<IIII',body,32,0x100,0,0xffffff,0)
  # Deliberately fragment setup and event messages.
  msg=struct.pack('<BBHHH',1,0,11,0,len(body)//4)+body
  for i in range(0,len(msg),7):s.sendall(msg[i:i+7])
  reqs=[request(s) for _ in range(5)]
  assert [q[0] for q in reqs]==[1,18,45,55,8]
  assert struct.unpack_from('<IIhhHH',reqs[0],4)==(WIN,0x100,20,20,360,220)
  assert b'Signal Panel' in reqs[1] and b'fixed' in reqs[2]
  assert struct.unpack_from('<II',reqs[3],4)==(GC,WIN)
 def expose(s,window=WIN,count=0):
  e=bytearray(32);e[0]=12;struct.pack_into('<I',e,4,window);struct.pack_into('<H',e,16,count);s.sendall(e)
 def button(s,x,y,b=1,window=WIN):
  e=bytearray(32);e[0]=4;e[1]=b;struct.pack_into('<I',e,12,window);struct.pack_into('<hh',e,24,x,y);s.sendall(e)
 def frame(s,state):
  # Draw order: clear, heading, label/outline, optional fill, status, close.
  qs=[request(s) for _ in range(10+sum(state))]
  assert qs[0][0]==61 and struct.unpack_from('<I',qs[0],4)[0]==WIN
  texts=[q[16:16+q[1]] for q in qs if q[0]==76]
  assert texts==[b'SIGNAL PANEL',b'Input A',b'ON' if state[0] else b'OFF',b'Input B',b'ON' if state[1] else b'OFF',b'Close'],texts
  fills=[struct.unpack_from('<IIhhHH',q,4) for q in qs if q[0]==70]
  assert fills==[(WIN,GC,204,y+4,92,32) for y,on in zip((55,115),state) if on]
  assert [struct.unpack_from('<hhHH',q,12) for q in qs if q[0]==67]==[(200,55,99,39),(200,115,99,39),(20,175,99,31)]
 proc,s=launch()
 try:
  setup(proc,s);ok('native-x11-setup')
  expose(s);frame(s,(0,0));ok('initial-frame')
  for x,y,st in [(200,55,(1,0)),(299,94,(0,0)),(300,55,(0,0)),(199,55,(0,0)),(200,95,(0,0)),(200,115,(0,1)),(299,154,(0,0)),(250,130,(0,1)),(250,75,(1,1)),(0,0,(1,1))]:
   button(s,x,y);frame(s,st);ok(f'click-{x}-{y}-{len(rows)}')
  # ignored nonleft and other-window clicks are followed by a real redraw.
  button(s,250,75,3);button(s,250,130,1,WIN+99);expose(s,WIN+99);expose(s,count=1);expose(s);frame(s,(1,1));ok('ignored-events-preserve-state')
  button(s,119,206);dinner(proc,s,0);ok('close-boundary')
 finally:
  if proc.poll() is None:proc.kill();proc.wait()
  s.close()
 for mode in ('setup-refusal','truncated-event','protocol-error'):
  proc,s=launch()
  try:
   if mode=='setup-refusal':
    exact(s,48);s.sendall(b'\0'*8)
   else:
    setup(proc,s)
    s.sendall(b'\0'*(32 if mode=='protocol-error' else 7));s.shutdown(socket.SHUT_WR)
   dinner(proc,s,3);ok(mode)
  finally:
   if proc.poll() is None:proc.kill();proc.wait()
   s.close()
 for argv,inp,want in [([],b'',1),(['bad'],b'',1),(['fd'],b'x',1),(['fd'],b'x'*17,1)]:
  r=sp.run([exe,*argv],input=inp,capture_output=True,timeout=3);assert (r.returncode,r.stdout,r.stderr)==(want,b'',b'');ok(f'invalid-{len(rows)}')
 req=(f/'signal-panel.pzs').read_bytes()
 r=sp.run([root/'r26a/pz-sdk','0'*64],input=req,capture_output=True,timeout=3);assert r.returncode==4 and not r.stdout;ok('wrong-catalog-pin')
 r=sp.run([root/'r25g/pz-core','inspect'],input=exe.read_bytes(),capture_output=True,timeout=3);assert r.returncode==0 and r.stdout;ok('strict-core-inspect')
 with a.report.open('w',newline='') as file:
  w=csv.writer(file,lineterminator='\n');w.writerow(['case','result']);w.writerows(rows)
 print(len(rows),'case groups; geometry points',len(rects)*36)
if __name__=='__main__':main()
