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
                    if name.value==b"Project Zero Controls":wins.append(w)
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
    exe=Path(sys.argv[1])/"controls-window"
    with tempfile.TemporaryDirectory(prefix="pz-r30dd-") as td:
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
                change=d.x.XChangeKeyboardMapping
                change.argtypes=[C.c_void_p,C.c_int,C.c_int,C.POINTER(C.c_ulong),C.c_int]
                change(d.d,248,1,(C.c_ulong*2)(0x1000995,0x10009bf),2);d.sync(d.d,0)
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
                def focus(i,accent=0x7451a1):
                    wait(lambda:pixel(*[(50,210),(340,74),(575,66),(45,271),(45,326),(175,326),(100,417),(325,472)][i],accent))
                def field():return d.pixels(w,24,78,260,64)
                focus(0)
                empty=field()
                key(97);wait(lambda:field()!=empty);latin=field()
                key(0x1000995);wait(lambda:field()!=latin);ka=field()
                key(0x10009bf);wait(lambda:field()!=ka);mixed=field()
                if len(sys.argv)>2:screenshot(d,w,sys.argv[2])
                key(0xff08);wait(lambda:field()==latin);ok('Bengali grapheme deletion after Latin')
                def pointer(x,y,press=None):
                    wx,wy,*_=d.geom(w)
                    assert d.motion(d.d,0,wx+x,wy+y,0)
                    if press is not None:assert d.button(d.d,1,int(press),0)
                    d.sync(d.d,0)
                def reverse():
                    d.shift(True);key(0xff09);d.shift(False)
                def check(x,y,c):
                    try:wait(lambda:pixel(x,y,c))
                    except AssertionError:raise AssertionError((x,y,hex(c),p.poll()))
                values=[22,48,33,65,57,91,42,72]
                def chart(selected,mode=0,highlight=True,dark=False):
                    bg,ink,accent=(0x233746,0xf5f7fa,0x66dbcc) if dark else (0xede7f6,0x382f48,0x7451a1)
                    frame=[bg]*(288*224)
                    pts=[(36*i,223-223*v//100) for i,v in enumerate(values)]
                    for i,(x,y) in enumerate(pts):
                        c=ink if i==selected and highlight else accent
                        if mode==0:
                            for row in range(y,224):frame[row*288+x:row*288+x+36]=[c]*36
                        else:
                            u,v=pts[max(0,i-1)];n=max(1,x-u,abs(y-v))
                            for k in range(n+1):
                                frame[(v+int((y-v)*k/n))*288+u+(x-u)*k//n]=c
                    if mode:
                        x,y=pts[selected];frame[y*288+x]=ink if highlight else accent
                    digest=hashlib.sha256(struct.pack('<64512I',*frame)).digest()
                    wait(lambda:d.pixels(w,304,244,288,224)==digest)
                chart(3)
                key(0x1000995);key(0x10009bf);wait(lambda:field()==mixed)
                for i in range(1,8):key(0xff09);focus(i)
                key(0xff09);focus(0);wait(lambda:field()==mixed)
                reverse();focus(7);key(0xff53);chart(4)
                key(0xff50);chart(0);key(0xff57);chart(7)
                ok('eight focus stops, passive and disabled skipped, chart keys')
                d.click(w,380,310);focus(7);chart(2)
                d.click(w,47,250);focus(3);chart(2,highlight=False)
                key(0x20);chart(2)
                d.click(w,176,302);focus(5);chart(2,1)
                check(48,306,0xe0d2f4)
                d.click(w,48,306);focus(4);chart(2);check(176,306,0xe0d2f4)
                ok('checkbox, radio exclusion, chart modes and pointer selection')
                pointer(40,400,True);focus(6)
                pointer(660,400);values[2]=100;chart(2);check(255,433,0x7451a1)
                key(0xff09);pointer(-10,400,False);values[2]=0;chart(2);focus(6);check(45,433,0xe0d2f4)
                key(0xff57);values[2]=100;chart(2);key(0xff51);values[2]=99;chart(2)
                ok('drag outside both edges, capture blocks Tab, slider and progress')
                pointer(180,400,True);values[2]=148*100//231;chart(2)
                d.resize(w,320,272);wait(lambda:d.geom(w)[2:]==(320,272))
                check(30,216,0x7451a1);pointer(10,200,False)
                d.click(w,290,20);check(20,50,0x233746)
                d.resize(w,640,544);focus(2,0x66dbcc);chart(2,dark=True)
                key(0xff0d);focus(2);chart(2)
                ok('resize cancels drag, scaled hit and shared theme')
                d.click(w,100,480);wait(lambda:not pixel(575,66,0x7451a1))
                key(0x20);key(0xff09);focus(0);wait(lambda:field()==mixed)
                pointer(333,45,True);focus(1);pointer(650,42,False)
                reverse();focus(0);wait(lambda:field()==mixed)
                d.click(w,332,42);focus(1);reverse();focus(0);key(0xff08);wait(lambda:field()==empty)
                chart(2);ok('disabled click, outside button release, mixed select all')
                d.wm_close(w);assert p.wait(timeout=5)==0;wait(lambda:not d.windows());ok('WM close')
                p=launch(exe,port,cookie);procs.append(p);w=wait(seen);focus(0)
                d.close(d.d);d=None;server.terminate();server.wait(timeout=5)
                assert p.wait(timeout=5) in (3,4);ok("server disconnect bounded exit")
            finally:
                if d is not None:d.close(d.d)
                for p in procs:
                    if p.poll() is None:p.kill();p.wait()
                if server.poll() is None:server.terminate();server.wait(timeout=5)
    return rows
if __name__=="__main__": main()
