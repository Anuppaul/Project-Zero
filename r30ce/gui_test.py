"""Authenticated actual Xorg, external input, independent pixels and selection consumer."""
import ctypes as C,os,socket,struct,subprocess as sp,sys,time,tempfile,hashlib,json,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
import window
sys.path.insert(0,str(ROOT/"r26e"))
from gui_test import Display,auth_record,wait
def launch(exe,port,cookie):
    sock=socket.create_connection(("127.0.0.1",port),timeout=3);sock.setblocking(True)
    try:keep=os.dup(3)
    except OSError:keep=None
    os.dup2(sock.fileno(),3);p=sp.Popen([str(exe)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(3,))
    if keep is None:
        if sock.fileno()!=3:os.close(3)
    else:os.dup2(keep,3);os.close(keep)
    sock.close();p.stdin.write(cookie);p.stdin.close();p.stdin=None;return p
class D(Display):
    def windows(self):
        ro=C.c_ulong();pa=C.c_ulong();children=C.POINTER(C.c_ulong)();n=C.c_uint()
        assert self.tree(self.d,self.root,C.byref(ro),C.byref(pa),C.byref(children),C.byref(n))
        wins=[]
        try:
            for w in children[:n.value]:
                name=C.c_char_p()
                if self.fetch(self.d,w,C.byref(name)) and name:
                    if name.value==b"Project Zero Bengali Editor":wins.append(w)
                    self.free(C.cast(name,C.c_void_p))
        finally:
            if children:self.free(children)
        return wins
    def f(self,name,rest,*args):
        f=getattr(self.x,name);f.restype=rest;f.argtypes=args;return f
    def press(self,sym,modifier=None):
        m=self.keycode(self.d,modifier) if modifier else 0
        if m:assert self.key(self.d,m,1,0)
        k=self.keycode(self.d,sym);assert k and self.key(self.d,k,1,0) and self.key(self.d,k,0,0)
        if m:assert self.key(self.d,m,0,0)
        self.sync(self.d,0)
    def atom(self,name):return self.f("XInternAtom",C.c_ulong,C.c_void_p,C.c_char_p,C.c_int)(self.d,name,0)
    def owner(self):return self.f("XGetSelectionOwner",C.c_ulong,C.c_void_p,C.c_ulong)(self.d,self.atom(b"CLIPBOARD"))
    def request(self,target,none=False):
        P=C.c_void_p;U=C.c_ulong;I=C.c_int
        win=self.f("XCreateSimpleWindow",U,P,U,I,I,C.c_uint,C.c_uint,C.c_uint,U,U)(self.d,self.root,0,0,1,1,0,0,0)
        selection=self.atom(b"CLIPBOARD");target=self.atom(target);prop=0 if none else self.atom(b"PZ_TEST")
        self.f("XConvertSelection",I,P,U,U,U,U,U)(self.d,selection,target,prop,win,0);self.sync(self.d,0)
        class E(C.Structure):
            _fields_=[("type",I),("serial",U),("send_event",I),("display",P),("requestor",U),("selection",U),("target",U),("property",U),("time",U)]
        buf=(C.c_long*24)()
        def notified():
            if self.f("XCheckTypedWindowEvent",I,P,U,I,P)(self.d,win,31,buf):return True
            return False
        wait(notified);e=E.from_buffer(buf);assert e.selection==selection and e.target==target
        if not e.property:result=None
        else:
            typ=U();fmt=I();n=U();after=U();ptr=P()
            get=self.f("XGetWindowProperty",I,P,U,U,C.c_long,C.c_long,I,U,C.POINTER(U),C.POINTER(I),C.POINTER(U),C.POINTER(U),C.POINTER(P))
            assert get(self.d,win,e.property,0,1024,1,0,C.byref(typ),C.byref(fmt),C.byref(n),C.byref(after),C.byref(ptr))==0 and after.value==0
            try:
                result=(typ.value,fmt.value,C.string_at(ptr,n.value) if fmt.value==8 else list(C.cast(ptr,C.POINTER(U))[:n.value]))
            finally:
                if ptr:self.free(ptr)
        self.f("XDestroyWindow",I,P,U)(self.d,win);self.sync(self.d,0);return result
    def drag(self,w,x1,y1,x2,y2,during=None):
        wx,wy,_,_=self.geom(w);assert self.motion(self.d,0,wx+x1,wy+y1,0) and self.button(self.d,1,1,0)
        self.sync(self.d,0);time.sleep(.06)
        assert self.motion(self.d,0,wx+x2,wy+y2,0);self.sync(self.d,0);time.sleep(.06)
        if during:during()
        assert self.button(self.d,1,0,0);self.sync(self.d,0)
    def configure_bengali(self):
        syms=(C.c_ulong*4)(0x1000995,0x10009bf,0x10009cd,0x10009b7)
        changer=self.f("XChangeKeyboardMapping",C.c_int,C.c_void_p,C.c_int,C.c_int,C.POINTER(C.c_ulong),C.c_int)
        changer(self.d,248,1,syms,4);self.sync(self.d,0)
        assert all(self.keycode(self.d,s)==248+i for i,s in enumerate(syms))
    def preview(self,w,path):
        image=self.image(self.d,w,0,0,W,H,0xffffffff,2);assert image
        try:
            data=bytearray()
            for y in range(H):
                data.append(0)
                for x in range(W):
                    c=self.pixel(image,x,y);data.extend(((c>>16)&255,(c>>8)&255,c&255))
        finally:self.destroy(image)
        def chunk(kind,data):return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
        Path(path).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",W,H,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(data))+chunk(b"IEND",b""))
    def external_owner(self):
        P=C.c_void_p;U=C.c_ulong;I=C.c_int
        win=self.f("XCreateSimpleWindow",U,P,U,I,I,C.c_uint,C.c_uint,C.c_uint,U,U)(self.d,self.root,0,0,1,1,0,0,0)
        self.f("XSetSelectionOwner",I,P,U,U,U)(self.d,self.atom(b"CLIPBOARD"),win,0);self.sync(self.d,0)
        assert self.owner()==win;return win
    def external_reply(self,win,payload,wrong_type=False,refuse=False):
        P=C.c_void_p;U=C.c_ulong;I=C.c_int
        class Request(C.Structure):
            _fields_=[("type",I),("serial",U),("send_event",I),("display",P),("owner",U),("requestor",U),("selection",U),("target",U),("property",U),("time",U)]
        class Notify(C.Structure):
            _fields_=[("type",I),("serial",U),("send_event",I),("display",P),("requestor",U),("selection",U),("target",U),("property",U),("time",U)]
        buf=(C.c_long*24)();wait(lambda:self.f("XCheckTypedWindowEvent",I,P,U,I,P)(self.d,win,30,buf))
        r=Request.from_buffer(buf);assert r.selection==self.atom(b"CLIPBOARD") and r.target==self.atom(b"UTF8_STRING") and r.property
        if not refuse:
            data=C.create_string_buffer(payload)
            typ=self.atom(b"STRING") if wrong_type else r.target
            self.f("XChangeProperty",I,P,U,U,U,I,I,P,I)(self.d,r.requestor,r.property,typ,8,0,data,len(payload))
        e=Notify();e.type=31;e.display=self.d;e.requestor=r.requestor;e.selection=r.selection;e.target=r.target;e.property=0 if refuse else r.property;e.time=r.time
        assert self.f("XSendEvent",I,P,U,I,C.c_long,P)(self.d,r.requestor,0,0,C.byref(e));self.sync(self.d,0)
def mix(a,b,t):return sum((((a>>i&255)*(256-t)+(b>>i&255)*t)>>8)<<i for i in (0,8,16))
W,H=window.W,window.H
font=(ROOT/"r30c/fixtures/font.pzf").read_bytes();count,fw,fh,adv=struct.unpack_from("<4I",font,8)
keys=struct.unpack_from("<"+"I"*count,font,24)
glyph={k:font[24+4*count+i*240:24+4*count+(i+1)*240] for i,k in enumerate(keys)}
def rect(p,c):
    _,_,x,y,w,h,r,a,b,o,tex,axis=c
    for j in range(h):
        for i in range(w):
            dx=max(r-i,i-(w-1-r),0);dy=max(r-j,j-(h-1-r),0)
            if dx*dx+dy*dy>r*r:continue
            n,d=(i,w-1) if axis==0 else (j,h-1)
            col=a if axis==2 or not d else mix(a,b,n*256//d)
            k=(y+j)*W+x+i;p[k]=mix(p[k],col,o)
background=[0]*(W*H)
for c in window.scene():rect(background,c)
for x,y,color,text in window.labels():
    for n,ch in enumerate(text):
        for j in range(20):
            for i in range(12):
                k=(y+j)*W+x+n*12+i;v=glyph[ord(ch)][j*12+i];background[k]=mix(background[k],color,v+(v>>7))
sys.path.insert(0,str(ROOT/"r30cc"))
from hb_oracle import Oracle
from font_data import FONT
oracle=Oracle(FONT)
mask=(ROOT/"r30cc/fixtures/bengali.pzm").read_bytes()
def scale(x):return (abs(x)*32+500)//1000*(1 if x>=0 else -1)
def geometry(s):
    gs=oracle.run(s);n=C.c_uint32();infos=oracle.info(oracle.buf,C.byref(n))
    clusters=[infos[i].cluster for i in range(n.value)]
    boundary={0:0};pen=0
    for i,g in enumerate(gs):
        if i==0 or clusters[i]!=clusters[i-1]:
            boundary[len(s.encode()[:clusters[i]].decode())]=scale(pen)
        pen+=g[1]
    boundary[len(s)]=scale(pen)
    return gs,boundary
def expected(s,c,a,w=W,h=H):
    p=background.copy();gs,b=geometry(s);lo,hi=sorted((b[c],b[a]));x=window.ORIGIN;y=window.BASELINE
    if hi>lo:rect(p,window.rect(x+lo,87,hi-lo,46,0,0xc5b6e5))
    pen=0
    for gid,adv,dx,dy in gs:
        off,gw,gh,bx,by,n=struct.unpack_from("<IHHhhI",mask,16+gid*16)
        gx=x+scale(pen+dx)+bx;gy=y-scale(dy)+by
        if n:
            assert 0<=gx<=W-gw and 0<=gy<=H-gh
            for j in range(gh):
                for i in range(gw):
                    v=mask[off+j*gw+i];k=(gy+j)*W+gx+i;p[k]=mix(p[k],0x382f48,v+(v>>7))
        pen+=adv
    rect(p,window.rect(x+b[c],86,2,48,0,0x7451a1))
    if (w,h)!=(W,H):p=[p[(y*H//h)*W+x*W//w] for y in range(h) for x in range(w)]
    return hashlib.sha256(struct.pack("<"+"I"*len(p),*p)).digest()
def main(preview=None):
    rows=[]
    def ok(s):rows.append(s);print("PASS",s,flush=True)
    exe=HERE/"fixtures/shaped-editor"
    with tempfile.TemporaryDirectory(prefix="pz-r30ce-") as td:
        t=Path(td);cookie=os.urandom(16);display=next(i for i in range(97,200) if not Path(f"/tmp/.X{i}-lock").exists());port=6000+display
        auth=t/"auth";auth.write_bytes(auth_record(cookie,display));auth.chmod(0o600)
        os.environ["DISPLAY"]=f"127.0.0.1:{display}";os.environ["XAUTHORITY"]=str(auth)
        with (t/"xorg.out").open("wb") as log:
            server=sp.Popen(["Xorg",f":{display}","-config",str(ROOT/"r26e/xorg.conf"),"-noreset","-nolisten","unix","-nolisten","local","-listen","tcp","-auth",str(auth),"-logfile",str(t/"xorg.log"),"-novtswitch","-sharevts"],stdout=log,stderr=log)
            p=None;d=None
            try:
                def ready():
                    if server.poll() is not None:raise AssertionError((t/"xorg.out").read_text())
                    try:s=socket.create_connection(("127.0.0.1",port),timeout=.2);s.close();return True
                    except OSError:return False
                wait(ready);d=D();d.configure_bengali()
                p=launch(exe,port,b"wrong");assert p.wait(timeout=5)==1 and not d.windows()
                p=launch(exe,port,bytes(16));assert p.wait(timeout=5)==3 and not d.windows();ok("invalid length and wrong cookie rejected")
                p=launch(exe,port,cookie)
                def seen():
                    if p.poll() is not None:raise AssertionError(("app exited",p.returncode,p.stderr.read()))
                    wins=d.windows();return wins[0] if len(wins)==1 else None
                w=wait(seen);ok("authenticated native Bengali editor window")
                def frame(s,c,a,ww=W,hh=H):
                    want=expected(s,c,a,ww,hh)
                    def matches():
                        if p.poll() is not None:raise AssertionError(("app exited",p.returncode,p.stderr.read()))
                        return d.pixels(w,0,0,ww,hh)==want
                    wait(matches)
                frame("",0,0);ok("empty control exact full-frame pixels")
                d.click(w,60,100);frame("",0,0)
                d.press(0x1000995);frame("ক",1,1)
                d.press(0x10009bf);frame("কি",2,2)
                d.press(0xff51);frame("কি",0,0)
                d.press(0xff53);frame("কি",2,2)
                d.press(0xff08);frame("",0,0)
                ok("actual Bengali UCS keymap typing prebase vowel and grapheme backspace")
                d.press(0x1000995);frame("ক",1,1)
                d.press(0x10009cd);frame("ক্",2,2)
                d.press(0x10009b7);frame("ক্ষ",3,3)
                d.press(0xff51);frame("ক্ষ",0,0)
                d.press(0xff53);frame("ক্ষ",3,3)
                ok("actual conjunct formation and whole-cluster arrow navigation")
                ext=d.external_owner();time.sleep(.1);d.press(ord("a"),0xffe3);frame("ক্ষ",3,0)
                s="বাংলাদেশ শিক্ষা প্রগতি";d.press(ord("v"),0xffe3);d.external_reply(ext,s.encode());frame(s,len(s),len(s));ok("external Bengali UTF8 paste renders exact shaped pixels")
                _,b=geometry(s);ends=list(b);pass
                left,right=ends[1],ends[5]
                d.click(w,window.ORIGIN+b[left],112);frame(s,left,left)
                mid=(b[ends[0]]+b[ends[1]])//2
                d.click(w,window.ORIGIN+mid-1,112);frame(s,ends[0],ends[0])
                d.click(w,window.ORIGIN+mid,112);frame(s,ends[1],ends[1])
                d.click(w,window.ORIGIN+b[right],45);frame(s,ends[1],ends[1])
                ok("mouse click midpoint tie goes right; outside field preserves caret")
                d.drag(w,window.ORIGIN+b[left],112,window.ORIGIN+b[right],112,lambda:frame(s,right,left));frame(s,right,left)
                ok("actual mouse forward drag selects whole visual clusters before release")
                d.press(ord("c"),0xffe3);wait(lambda:d.owner()==w);assert d.request(b"UTF8_STRING")[2]==s[left:right].encode()
                ok("native mouse selection clipboard bytes exact")
                d.drag(w,window.ORIGIN+b[right],112,window.ORIGIN+b[left],112);frame(s,left,right)
                ok("actual reverse drag preserves active caret")
                if preview:d.preview(w,preview)
                d.press(ord("x"),0xffe3);removed=s[:left]+s[right:];frame(removed,left,left);assert d.request(b"UTF8_STRING")[2]==s[left:right].encode()
                d.press(ord("v"),0xffe3);frame(s,right,right);ok("actual native cut and paste restores original shaped text")
                d.press(0xff50);frame(s,0,0);d.press(0xff53,0xffe1);frame(s,ends[1],0);d.press(0xffff);removed=s[ends[1]:];frame(removed,0,0);ok("home shift-right and delete remove entire shaped grapheme")
                ext2=d.external_owner();time.sleep(.1);d.press(ord("a"),0xffe3);frame(removed,len(removed),0)
                for payload in (b"A",b"\xff","ক্খ".encode(),("ক "*100).encode()):
                    d.press(ord("v"),0xffe3);d.external_reply(ext2,payload);time.sleep(.15);frame(removed,len(removed),0)
                ok("unsupported malformed and overwide edits refused atomically")
                d.press(ord("v"),0xffe3);d.external_reply(ext2,s.encode());frame(s,len(s),len(s))
                _,b=geometry(s);d.shift(True);d.click(w,window.ORIGIN+b[left],112);d.shift(False);frame(s,left,len(s));ok("shift-click extends selection")
                d.f("XResizeWindow",C.c_int,C.c_void_p,C.c_ulong,C.c_uint,C.c_uint)(d.d,w,768,384);d.sync(d.d,0)
                wait(lambda:d.geom(w)[2:]==(768,384));frame(s,left,len(s),768,384)
                # source coordinate round-trip after 1.2x scaling
                x=(window.ORIGIN+b[right])*768//W+1;y=112*384//H
                d.click(w,x,y);frame(s,right,right,768,384);ok("resized surface exact pixels and transformed hit-testing")
                d.click(w,50,50,3);assert p.wait(timeout=5)==0;wait(lambda:not d.windows());ok("close removes native window")
                p=launch(exe,port,cookie);w=wait(seen);frame("",0,0)
                d.close(d.d);d=None;server.terminate();server.wait(timeout=5)
                assert p.wait(timeout=5) in (3,4);ok("server disconnect bounded exit")
            finally:
                if d:d.close(d.d)
                if p and p.poll() is None:p.kill();p.wait()
                if server.poll() is None:server.terminate();server.wait(timeout=5)
    return rows
if __name__=="__main__":Path(sys.argv[1]).write_text(json.dumps(main(sys.argv[2] if len(sys.argv)>2 else None),indent=2)+"\n")
