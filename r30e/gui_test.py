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
                    if name.value==b"Project Zero Navigator":wins.append(w)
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
  width,height=640,544;p=self.image(self.d,w,0,0,width,height,0xffffffff,2);assert p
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
    exe=Path(sys.argv[1])/"navigation-window"
    with tempfile.TemporaryDirectory(prefix="pz-r30e-") as td:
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
                w=wait(seen);assert d.geom(w)[2:]==(640,544);ok("native window mapped")
                def key(sym):
                    code=d.keycode(d.d,sym)
                    assert code and d.key(d.d,code,1,0) and d.key(d.d,code,0,0)
                    d.sync(d.d,0)
                def pixel(x,y,c):
                    return d.pixels(w,x,y,1,1)==hashlib.sha256(struct.pack('<I',c)).digest()
                def check(x,y,c):
                    try:wait(lambda:pixel(x,y,c),2)
                    except AssertionError:raise AssertionError((x,y,hex(c),p.poll()))
                accent,sel,light,paper=0x196957,0xbce7d5,0xe3eae9,0xffffff
                check(40,499,accent)
                check(630,543,0xfbf7f1)
                if len(sys.argv)>2:screenshot(d,w,sys.argv[2])
                def click(x,y,b=1):d.click(w,x,y,b)
                def cell(row,col=0):check(60+270*col,153+row*56,accent)
                def rev():d.shift(True);key(0xff09);d.shift(False)
                def readrow():return d.pixels(w,40,160,230,44)
                first=readrow()
                key(0xff53);cell(0,1)
                key(0xff54);cell(1,1)
                key(0xff56);cell(5,1);check(598,240,accent)
                key(0xff57);check(598,470,accent);cell(5,1)
                key(0xff50);cell(0,1);wait(lambda:readrow()==first)
                click(50,280);cell(2);click(360,390);cell(4,1)
                ok('table cell selection and keyboard paging')
                click(60,270,5);check(598,164,light);cell(3,1)
                click(60,270,4);check(598,164,accent);cell(4,1)
                click(594,408);check(598,390,accent);cell(5,1)
                click(590,180);check(598,280,accent);cell(0,1);key(0xff50);check(598,164,accent)
                ok('wheel and pointer scroll track in both directions')
                click(60,55);check(34,40,sel);check(500,164,sel)
                key(0xff53);check(180,40,sel)
                key(0xff51);check(34,40,sel)
                click(505,180);check(540,165,sel)
                key(0xff54);check(540,221,sel)
                key(0xff50);check(540,165,sel);ok('tabs, one-column list and keyboard')
                click(401,45);check(314,90,sel)
                click(329,151);wait(lambda:readrow()!=first);autumn=readrow()
                key(0xff0d);check(314,156,sel);key(0xff54);check(314,90,sel)
                key(0xff1b);check(314,90,0xfbf7f1);assert readrow()==autumn
                key(0x20);key(0xff52);key(0xff0d);wait(lambda:readrow()==first)
                click(360,35);check(314,90,sel);click(50,345);check(314,90,0xfbf7f1);check(540,165,sel)
                ok('dropdown pointer, keyboard commit, Escape and outside dismissal')
                key(0xff09);check(500,81,accent);key(0xff0d);check(377,90,sel)
                key(0xff54);key(0xff0d);check(598,470,accent);check(540,445,sel)
                click(530,32);check(377,140,sel);click(395,210);check(150,300,sel)
                click(200,50);click(40,200,4);check(150,300,sel)
                key(0xff1b);check(500,81,accent);check(598,470,accent);check(34,40,sel)
                ok('menu actions and modal background isolation')
                key(0xff0d);key(0xff0d);check(150,300,sel)
                key(0xff09);check(334,300,sel);key(0xff0d)
                check(40,499,accent);check(180,40,sel);cell(0);check(598,164,accent)
                rev();check(500,81,accent);rev();check(320,81,accent);rev();check(44,81,accent)
                ok('keyboard modal reset, focus restoration and reverse traversal')
                click(530,32);click(395,210);check(150,300,sel);click(200,310);check(500,81,accent)
                click(50,40);click(530,32);click(395,210);check(150,300,sel);click(420,300);cell(0)
                d.resize(w,320,272);wait(lambda:d.geom(w)[2:]==(320,272))
                click(206,143);check(170,133,accent)
                d.resize(w,640,544);wait(lambda:d.geom(w)[2:]==(640,544));cell(2,1)
                d.redraw(w);cell(2,1);ok('pointer modal cancel and reset, scaled click, redraw')
                d.wm_close(w);assert p.wait(timeout=5)==0;wait(lambda:not d.windows());ok('WM close')
                p=launch(exe,port,cookie);procs.append(p);w=wait(seen);check(40,499,accent)
                d.close(d.d);d=None;server.terminate();server.wait(timeout=5)
                assert p.wait(timeout=5) in (3,4);ok("server disconnect bounded exit")
            finally:
                if d is not None:d.close(d.d)
                for p in procs:
                    if p.poll() is None:p.kill();p.wait()
                if server.poll() is None:server.terminate();server.wait(timeout=5)
    return rows
if __name__=="__main__": main()
