"""Actual authenticated Xorg; external Xlib only for independent inspection."""
import ctypes as C,os,socket,struct,subprocess as sp,sys,time,tempfile,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r26e"))
from gui_test import Display,auth_record,wait
# This file is invoked as __main__; imported gui_test resolves r26e first.
import bus,fcntl
def launch(exe,port,cookie):
    with socket.create_connection(("127.0.0.1",port),timeout=3) as sock:
        sock.setblocking(True)
        original={}
        xs=fcntl.fcntl(sock.fileno(),fcntl.F_DUPFD_CLOEXEC,20)
        bs=fcntl.fcntl(busfd,fcntl.F_DUPFD_CLOEXEC,20)
        try:
            for dest,fd in [(3,xs),(4,bs)]:
                try:original[dest]=fcntl.fcntl(dest,fcntl.F_DUPFD_CLOEXEC,20)
                except OSError:original[dest]=None
                os.dup2(fd,dest)
            p=sp.Popen([str(exe)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(3,4))
        finally:
            for dest,old in original.items():
                if old is None:os.close(dest)
                else:os.dup2(old,dest,inheritable=False);os.close(old)
            os.close(xs);os.close(bs)
        p.stdin.write(cookie);p.stdin.close();p.stdin=None
        return p
def query(path,iface,method,*args):
    return sp.check_output(['dbus-send','--session','--print-reply','--reply-timeout=1500','--dest=org.projectzero.Preferences','/org/a11y/atspi/accessible/'+path,iface+'.'+method,*args],text=True)
class NativeDisplay(Display):
    def windows(self):
        ro=C.c_ulong();pa=C.c_ulong();children=C.POINTER(C.c_ulong)();n=C.c_uint()
        assert self.tree(self.d,self.root,C.byref(ro),C.byref(pa),C.byref(children),C.byref(n))
        wins=[]
        try:
            for w in children[:n.value]:
                name=C.c_char_p()
                if self.fetch(self.d,w,C.byref(name)) and name:
                    if name.value==b"Project Zero Preferences":wins.append(w)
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
import zlib
def screenshot(self,w,path):
  width,height=self.geom(w)[2:];p=self.image(self.d,w,0,0,width,height,0xffffffff,2);assert p
  try:
   raw=bytearray()
   for y in range(height):
    raw.append(0)
    for x in range(width):
     c=self.pixel(p,x,y);raw.extend(((c>>16)&255,(c>>8)&255,c&255))
  finally:self.destroy(p)
  def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
  Path(path).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
def main():
    rows=[]
    def ok(s):rows.append(s);print("PASS",s,flush=True)
    exe=Path(sys.argv[1])/"preferences-window"
    with tempfile.TemporaryDirectory(prefix="pz-r30f-") as td:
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
                w=wait(seen);assert d.geom(w)[2:]==(560,360);ok("native window mapped")
                def key(sym):
                    code=d.keycode(d.d,sym)
                    assert code and d.key(d.d,code,1,0) and d.key(d.d,code,0,0)
                    d.sync(d.d,0)
                def pixel(x,y,c):
                    return d.pixels(w,x,y,1,1)==hashlib.sha256(struct.pack('<I',c)).digest()
                def check(x,y,c):
                    wait(lambda:pixel(x,y,c),2)
                check(555,355,0xfbf7f2)
                if len(sys.argv)>2:screenshot(d,w,sys.argv[2])
                sp.run([sys.executable,"-B",str(HERE/"client.py")],timeout=15,check=True)
                def assert_state(m,f):
                    for i in range(4):
                        response=query('c'+str(i),'org.a11y.atspi.Accessible','GetState')
                        flags=[int(row.split()[1]) for row in response.splitlines() if 'uint32' in row]
                        assert flags==[0x43000900+16*((m>>i)&1)+4096*(i==f),512],(flags,m,f,i)
                def cell(i,width,height):
                    cols=1 if width<400 else 2 if width<704 else 4
                    return (18+(i%cols)*((width-24)//cols),78+i//cols*((height-72)//(4//cols)))
                def verify(width,height,m,f):
                    wait(lambda:d.geom(w)[2:]==(width,height))
                    for i in range(4):
                        x,y=cell(i,width,height)
                        check(x+15,y+12,0xc3f1e6 if i==f else 0xffffff)
                        check(x+28,y+(((height-72)//(4//(1 if width<400 else 2 if width<704 else 4)))-12)//2,0x1b7258 if (m>>i)&1 else 0xffffff)
                verify(560,360,13,3);assert_state(13,3)
                key(0xff51);verify(560,360,13,2);key(0xff52);verify(560,360,13,0)
                key(0xff09);key(32);verify(560,360,15,1)
                d.shift(True);key(0xff09);d.shift(False);verify(560,360,15,0);assert_state(15,0)
                ok('native keyboard and assistive state agree')
                for width,height in [(240,320),(399,480),(400,480),(703,400),(704,400),(768,440),(320,448)]:
                    d.resize(w,width,height);verify(width,height,15,0)
                    x,y=cell(3,width,height);d.click(w,x+25,y+20);verify(width,height,7,3)
                    key(0xff0d);key(0xff09);verify(width,height,15,0)
                key(0xff54);verify(320,448,15,1);key(32);verify(320,448,13,1)
                assert_state(13,1)
                if len(sys.argv)>3:screenshot(d,w,sys.argv[3])
                ok('seven live reflows, pointer targeting, keyboard wrap and focus retention')
                d.resize(w,200,200);wait(lambda:d.geom(w)[2:]==(200,200));check(28,90,0xffffff)
                d.resize(w,560,360);verify(560,360,13,1)
                assert 'boolean false' in query('c0','org.a11y.atspi.Action','DoAction','int32:1')
                assert_state(13,1)
                ok('out-of-range restore and invalid action refusal')
                d.wm_close(w);assert p.wait(timeout=5)==0
            finally:
                if d is not None:d.close(d.d)
                for p in procs:
                    if p.poll() is None:p.kill();p.wait()
                if server.poll() is None:server.terminate();server.wait(timeout=5)
    return rows
if __name__=='__main__':
    with bus.bus(),bus.connection() as busfd:main()
