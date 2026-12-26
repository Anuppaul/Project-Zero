"""Deterministic local fault-injection peer, not a substitute for real Xorg."""
import os,socket,struct,subprocess as sp,sys,time
from pathlib import Path
def u(*v):return struct.pack('<'+'I'*len(v),*v)
def take(s,n):
 b=bytearray()
 while len(b)<n:
  c=s.recv(n-len(b));assert c,('unexpected EOF',len(b),n);b+=c
 return bytes(b)
def req(s):
 h=take(s,4);n=struct.unpack_from('<H',h,2)[0]*4;assert 4<=n<=4096
 return h+take(s,n-4)
def fragment(s,b):
 for i in range(0,len(b),23):s.sendall(b[i:i+23])
def reply(seq,minor=0,words=0,value=0):
 return struct.pack('<BBHII',1,minor,seq,words,value)+bytes(20)
def setup():
 b=bytearray(72);struct.pack_into('<III',b,0,1,0x200000,0x1fffff)
 b[20]=1;b[26]=8;b[27]=255;struct.pack_into('<IIII',b,32,1,0,0xffffff,0)
 return b'\x01\x00\x0b\x00\x00\x00\x12\x00'+b
def launch(exe):
 a,b=socket.socketpair();a.settimeout(4)
 try:keep=os.dup(3)
 except OSError:keep=None
 os.dup2(b.fileno(),3)
 try:p=sp.Popen(['chroot',str(exe.parent),'/'+exe.name,'fd'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(3,))
 finally:
  if keep is not None:os.dup2(keep,3);os.close(keep)
  elif b.fileno()!=3:os.close(3)
  b.close()
 p.stdin.close();p.stdin=None;return p,a
def configure(a,w,h,window=0x200001):
 e=bytearray(32);e[0]=22;struct.pack_into('<II',e,4,0x200001,window);struct.pack_into('<HH',e,20,w,h);a.sendall(e)
def draw(a,small=False):
 # Native clear + 2 notice requests, or complete static/counter/status drawing.
 x=req(a);assert x[0]==61
 if small:
  xs=[req(a),req(a)];assert [q[0] for q in xs]==[76,76] and b'Resize to at least' in xs[0] and b'Max 32767' in xs[1];return xs
 # 2 headline + 3*(label,2 boxes,2 labels,number) + 3*(box,text) + status
 xs=[req(a) for _ in range(27)]
 return xs
def handshake(a,mode):
 assert take(a,12)==bytes.fromhex('6c000b000000000000000000')
 if mode=='empty setup':a.shutdown(socket.SHUT_WR);return
 if mode=='partial setup header':a.sendall(setup()[:4]);a.shutdown(socket.SHUT_WR);return
 if mode=='partial setup body':a.sendall(setup()[:36]);a.shutdown(socket.SHUT_WR);return
 fragment(a,setup())
 assert req(a)[0]==16
 if mode=='partial atom reply':a.sendall(reply(1,value=41)[:15]);a.shutdown(socket.SHUT_WR);return
 a.sendall(reply(1,value=80));assert req(a)[0]==16;a.sendall(reply(2,value=81))
 # Window, protocols, size hints, WM hints, title, font, GC, map, keymap.
 ops=[req(a) for _ in range(9)]
 assert [q[0] for q in ops]==[1,18,18,18,18,45,55,8,101]
 assert ops[-1][4:6]==bytes([8,248])
 if mode=='bad mapping width':a.sendall(reply(11,17,248*17));return
 if mode=='partial mapping body':a.sendall(reply(11,1,248)+bytes(43));a.shutdown(socket.SHUT_WR);return
 fragment(a,reply(11,1,248)+bytes(248*4))
 if mode=='partial event':a.sendall(bytes([12])+bytes(12));a.shutdown(socket.SHUT_WR);return
 if mode=='event EOF':a.shutdown(socket.SHUT_WR);return
 if mode=='write EPIPE':
  a.shutdown(socket.SHUT_RD);configure(a,740,520);return
 if mode=='bounds':
  configure(a,32767,32767);xs=draw(a)
  ox=(32767-540)//2;oy=(32767-360)//2
  expected=[(25,32),(25,51)]
  for y in (76,136,196):expected.extend([(28,y+22),(250,y),(410,y),(272,y+22),(432,y+22),(331,y+22)])
  expected.extend([(25,280),(41,307),(195,280),(211,307),(380,280),(396,307),(25,345)])
  assert len(expected)==len(xs)==27
  assert [struct.unpack_from('<hh',q,12) for q in xs]==[(x+ox,y+oy) for x,y in expected]
  # Both high dimensions fail closed; no signed-coordinate wrap.
  for w,h in [(32768,360),(540,32768),(65535,65535),(0,0)]:
   configure(a,w,h);draw(a,True)
  configure(a,540,360,0x200002);a.settimeout(.1)
  try:assert not a.recv(1),'unrelated ConfigureNotify triggered drawing'
  except TimeoutError:pass
  a.settimeout(4);configure(a,540,360);xs=draw(a)
  assert [struct.unpack_from('<hh',q,12) for q in xs]==expected
  e=bytearray(32);e[:2]=bytes([33,32]);struct.pack_into('<III',e,4,0x200001,80,81);a.sendall(e)
def main(exe,report):
 rows=[]
 for mode in ('empty setup','partial setup header','partial setup body','partial atom reply','bad mapping width','partial mapping body','partial event','event EOF','write EPIPE','bounds'):
  p,a=launch(exe)
  try:
   handshake(a,mode);code=p.wait(timeout=5)
   assert code==(0 if mode=='bounds' else 3) and p.stdout.read()==b'' and p.stderr.read()==b'',(mode,code)
   label='synthetic peer '+mode;rows.append(label);print(label,flush=True)
  finally:
   a.close()
   if p.poll() is None:p.kill();p.wait()
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*map(lambda x:Path(x).resolve(),sys.argv[1:]))
