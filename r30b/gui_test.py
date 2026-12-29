"""Actual authenticated Xorg; external Xlib only for independent inspection."""
import ctypes as C,os,socket,struct,subprocess as sp,sys,time,tempfile,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r26e"))
from gui_test import Display,auth_record,wait
# This file is invoked as __main__; imported gui_test resolves r26e first.
def launch(exe,port,cookie):
    sock=socket.create_connection(("127.0.0.1",port),timeout=3);sock.setblocking(True)
    try:keep=os.dup(3)
    except OSError:keep=None
    os.dup2(sock.fileno(),3)
    p=sp.Popen([str(exe)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(3,))
    if keep is None:
        if sock.fileno()!=3:os.close(3)
    else:os.dup2(keep,3);os.close(keep)
    sock.close();p.stdin.write(cookie);p.stdin.close();p.stdin=None
    return p
class NativeDisplay(Display):
    def windows(self):
        ro=C.c_ulong();pa=C.c_ulong();children=C.POINTER(C.c_ulong)();n=C.c_uint()
        assert self.tree(self.d,self.root,C.byref(ro),C.byref(pa),C.byref(children),C.byref(n))
        wins=[]
        try:
            for w in children[:n.value]:
                name=C.c_char_p()
                if self.fetch(self.d,w,C.byref(name)) and name:
                    if name.value==b"Project Zero Native Surface":wins.append(w)
                    self.free(C.cast(name,C.c_void_p))
        finally:
            if children:self.free(children)
        return wins
    def resize(self,w,width,height):
        f=self.x.XResizeWindow;f.argtypes=[C.c_void_p,C.c_ulong,C.c_uint,C.c_uint];f.restype=C.c_int
        assert f(self.d,w,width,height);self.sync(self.d,0)
    def wm_close(self,w):
        class Client(C.Structure):
            _fields_=[("type",C.c_int),("serial",C.c_ulong),("send_event",C.c_int),("display",C.c_void_p),("window",C.c_ulong),("message_type",C.c_ulong),("format",C.c_int),("data",C.c_long*5)]
        intern=self.x.XInternAtom;intern.argtypes=[C.c_void_p,C.c_char_p,C.c_int];intern.restype=C.c_ulong
        e=Client();e.type=33;e.display=self.d;e.window=w;e.message_type=intern(self.d,b"WM_PROTOCOLS",0);e.format=32;e.data[0]=intern(self.d,b"WM_DELETE_WINDOW",0)
        send=self.x.XSendEvent;send.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_long,C.c_void_p];send.restype=C.c_int
        assert send(self.d,w,0,0,C.byref(e));self.sync(self.d,0)
def expected(t,w,h):
    q=sp.run([ROOT/"r30a/fixtures/graphics-demo"],input=struct.pack("<I",t),capture_output=True,check=True)
    raw=q.stdout
    return hashlib.sha256(b"".join(raw[(y*256//h*384+x*384//w)*4:(y*256//h*384+x*384//w)*4+4] for y in range(h) for x in range(w))).digest()
def main():
    rows=[]
    def ok(s):rows.append(s);print("PASS",s,flush=True)
    exe=HERE/"fixtures/surface-demo"
    with tempfile.TemporaryDirectory(prefix="pz-r30b-") as td:
        t=Path(td);cookie=os.urandom(16);display=next(i for i in range(97,200) if not Path(f"/tmp/.X{i}-lock").exists());port=6000+display
        auth=t/"auth";auth.write_bytes(auth_record(cookie,display));auth.chmod(0o600)
        os.environ["DISPLAY"]=f"127.0.0.1:{display}";os.environ["XAUTHORITY"]=str(auth)
        with (t/"xorg.out").open("wb") as log:
            server=sp.Popen(["Xorg",f":{display}","-config",str(ROOT/"r26e/xorg.conf"),"-noreset","-nolisten","unix","-nolisten","local","-listen","tcp","-auth",str(auth),"-logfile",str(t/"xorg.log"),"-novtswitch","-sharevts"],stdout=log,stderr=log)
            procs=[];d=None
            try:
                def ready():
                    if server.poll() is not None:raise AssertionError((t/"xorg.out").read_text()+(t/"xorg.log").read_text())
                    try:s=socket.create_connection(("127.0.0.1",port),timeout=.2);s.close();return True
                    except OSError:return False
                wait(ready);d=NativeDisplay();ok("actual private Xorg authenticated display")
                for cookie_bad in (b"",b"x",bytes(17)):
                    p=launch(exe,port,cookie_bad);procs.append(p);assert p.wait(timeout=5)==1 and not d.windows()
                ok("three invalid cookie lengths refused")
                p=launch(exe,port,bytes(16));procs.append(p);assert p.wait(timeout=5)==3 and not d.windows();ok("wrong cookie refused")
                p=launch(exe,port,cookie);procs.append(p)
                def seen():
                    if p.poll() is not None:raise AssertionError(("app exited",p.returncode,p.stderr.read()))
                    wins=d.windows();return wins[0] if len(wins)==1 else None
                w=wait(seen);assert d.geom(w)[2:]==(384,256);ok("native window mapped")
                def matches(t,wid,ht):return d.pixels(w,0,0,wid,ht)==expected(t,wid,ht)
                wait(lambda:matches(0,384,256));ok("initial actual pixels match native independent frame")
                for phase in (16384,32768,49152,65536,0):
                    d.click(w,50,50);wait(lambda:matches(phase,384,256));ok("actual click phase "+str(phase))
                d.click(w,50,50);wait(lambda:matches(16384,384,256))
                for wid,ht in ((576,384),(200,140),(384,256)):
                    d.resize(w,wid,ht);wait(lambda:d.geom(w)[2:]==(wid,ht));wait(lambda:matches(16384,wid,ht));ok("resize exact pixels "+str(wid)+"x"+str(ht))
                d.resize(w,780,300);wait(lambda:d.geom(w)[2:]==(780,300))
                white=hashlib.sha256(struct.pack("<I",0xffffff)*(780*300)).digest()
                wait(lambda:d.pixels(w,0,0,780,300)==white);ok("oversized surface cleared within memory bound")
                d.resize(w,384,256);wait(lambda:d.geom(w)[2:]==(384,256));wait(lambda:matches(16384,384,256));ok("restore after oversized surface retains phase")
                d.redraw(w);wait(lambda:matches(16384,384,256));ok("exposure preserves phase")
                d.click(w,50,50,3);assert p.wait(timeout=5)==0 and not p.stdout.read();wait(lambda:not d.windows());ok("close action removes window")
                p=launch(exe,port,cookie);procs.append(p);w=wait(seen);wait(lambda:matches(0,384,256))
                d.wm_close(w);assert p.wait(timeout=5)==0;wait(lambda:not d.windows());ok("standard WM_DELETE_WINDOW closes actual window")
                p=launch(exe,port,cookie);procs.append(p);w=wait(seen);wait(lambda:matches(0,384,256))
                d.close(d.d);d=None;server.terminate();server.wait(timeout=5)
                assert p.wait(timeout=5) in (3,4);ok("server disconnect bounded exit")
            finally:
                if d is not None:d.close(d.d)
                for p in procs:
                    if p.poll() is None:p.kill();p.wait()
                if server.poll() is None:server.terminate();server.wait(timeout=5)
    return rows
if __name__=="__main__":
    rows=main();Path(sys.argv[1]).write_text(json.dumps(rows,indent=2)+"\n")
