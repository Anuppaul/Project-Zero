"""Diagnostic syscall counts, not timing benchmark."""
import pathlib,sys,subprocess as sp,socket,tempfile,concurrent.futures,random
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22f'))
from test import header,receipt,record,readall,stop,MAX
def trace(exe,n,out):
 d=random.Random(2208).randbytes(MAX);wire=header(len(d))+d;ack=receipt(d)
 pairs=[socket.socketpair() for _ in range(n)];p=None
 try:
  with tempfile.TemporaryFile() as sink,concurrent.futures.ThreadPoolExecutor(max_workers=n) as pool:
   fds=[a.fileno() for a,b in pairs]
   p=sp.Popen(['strace','-qq','-c','-o',str(out),str(exe),*map(str,fds)],pass_fds=fds,stdout=sink)
   for a,b in pairs:a.close()
   def peer(i):
    b=pairs[i][1];b.settimeout(4);b.sendall(wire);b.shutdown(socket.SHUT_WR);assert readall(b)==ack
   for f in [pool.submit(peer,i) for i in range(n)]:f.result(timeout=5)
   assert p.wait(timeout=5)==0;sink.seek(0);assert sink.read()==b''.join(record(i,d,ack) for i in range(n))
 finally:
  stop(p)
  for a,b in pairs:a.close();b.close()
if __name__=='__main__':trace(pathlib.Path(sys.argv[1]),int(sys.argv[2]),pathlib.Path(sys.argv[3]))
