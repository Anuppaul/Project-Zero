"""External transport and output backpressure tests with production executable."""
import array,csv,errno,os,pathlib,select,socket,subprocess as sp,sys,tempfile,time
from test import NATIVE,PACK,INDEX,receive,authority
R=pathlib.Path(__file__).resolve().parent
def main(out):
 rows=[]
 def ok(label,c):assert c,label;rows.append((label,'pass'))
 # Actual native production streaming through a pipe; no output before EOF.
 a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
 with a,b:
  p=sp.Popen(NATIVE,stdin=sp.PIPE,stdout=b,stderr=sp.PIPE);b.close()
  try:
   for i in range(0,len(PACK),4096):
    p.stdin.write(PACK[i:i+4096]);p.stdin.flush();ok('no handoff before EOF '+str(i),not select.select([a],[],[],.002)[0])
   p.stdin.close();p.stdin=None;_,err=p.communicate(timeout=15)
   index,fd=receive(a);ok('stream exact index',p.returncode==0 and err==b'' and index==INDEX and fd is not None)
   try:authority(fd)
   finally:os.close(fd)
  finally:
   if p.poll() is None:p.kill();p.communicate()
 # Wrong socket type, pipe, /dev/null, disconnected and closed peer.
 for t in (socket.SOCK_STREAM,socket.SOCK_DGRAM):
  a,b=socket.socketpair(socket.AF_UNIX,t)
  with a,b:
   p=sp.run(NATIVE,input=PACK,stdout=b,stderr=sp.PIPE,timeout=15);ok('wrong socket type '+str(t),p.returncode==1 and not p.stderr)
 p=sp.run(NATIVE,input=PACK,capture_output=True,timeout=15);ok('stdout pipe refused',(p.returncode,p.stdout,p.stderr)==(1,b'',b''))
 with open('/dev/null','wb') as f:
  p=sp.run(NATIVE,input=PACK,stdout=f,stderr=sp.PIPE,timeout=15);ok('stdout file refused',p.returncode==1 and not p.stderr)
 try:s=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
 except PermissionError:print('SKIP standalone socket creation denied by lab; socketpair tests retained')
 else:
  with s:
   p=sp.run(NATIVE,input=PACK,stdout=s,stderr=sp.PIPE,timeout=15);ok('unconnected socket refused',p.returncode==1 and not p.stderr)
 a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
 with a,b:
  a.close();p=sp.run(NATIVE,input=PACK,stdout=b,stderr=sp.PIPE,timeout=15);ok('closed peer no SIGPIPE',p.returncode==1 and not p.stderr)
 # Fill outbound queue with packets from caller; native cannot block or emit partial index/FD.
 a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
 with a,b:
  b.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,4096)
  count=0
  while True:
   try:b.send(b'F'*1024,socket.MSG_DONTWAIT);count+=1
   except BlockingIOError:break
  start=time.monotonic();p=sp.run(NATIVE,input=PACK,stdout=b,stderr=sp.PIPE,timeout=15);b.close()
  ok('backpressure nonblocking refusal',p.returncode==1 and not p.stderr and time.monotonic()-start<3)
  for i in range(count):
   msg,anc,_,_=a.recvmsg(2048,128,socket.MSG_CMSG_CLOEXEC);ok('queued caller packet unchanged '+str(i),msg==b'F'*1024 and not anc)
  msg,fd=receive(a);ok('no additional packet or descriptor',msg==b'' and fd is None)
 # Extra inherited FD discarded from coordinator (not just child).
 a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
 with a,b,tempfile.TemporaryFile() as extra:
  p=sp.Popen(NATIVE,stdin=sp.PIPE,stdout=b,stderr=sp.PIPE,pass_fds=(extra.fileno(),));b.close()
  try:
   stop=time.monotonic()+2
   while time.monotonic()<stop:
    try:
     links=[os.readlink(x) for x in pathlib.Path(f'/proc/{p.pid}/fd').iterdir()]
     if any('timerfd' in x for x in links):break
    except FileNotFoundError:pass
    time.sleep(.002)
   else:raise AssertionError('coordinator not initialized')
   ok('extra inherited authority discarded',os.readlink(f'/proc/self/fd/{extra.fileno()}') not in links)
   p.stdin.close();p.stdin=None;_,err=p.communicate(timeout=15);msg,fd=receive(a)
   ok('empty stdin refusal after FD close',p.returncode==1 and not err and msg==b'' and fd is None)
  finally:
   if p.poll() is None:p.kill();p.communicate()
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('case','result'));w.writerows(rows)
 print(len(rows),'transport/stream/backpressure assertions passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
