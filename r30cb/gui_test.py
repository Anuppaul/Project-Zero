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
                    if name.value==b"Project Zero Grapheme Editor":wins.append(w)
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
W,H=384,256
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
def expected(s,c,a,w=W,h=H):
    p=background.copy();scroll=max(0,c-27);lo,hi=sorted((c,a))
    for i,ch in enumerate(s[scroll:scroll+28]):
        x=24+i*12
        if lo<=i+scroll<hi:rect(p,window.rect(x,90,12,26,0,0xc5b6e5))
        m=glyph.get(ord(ch),glyph[0xfffd])
        for y in range(20):
            for j in range(12):
                k=(93+y)*W+x+j;v=m[y*12+j];p[k]=mix(p[k],0x382f48,v+(v>>7))
    rect(p,window.rect(24+(c-scroll)*12,90,1,26,0,0x382f48))
    if (w,h)!=(W,H):p=[p[(y*H//h)*W+x*W//w] for y in range(h) for x in range(w)]
    return hashlib.sha256(struct.pack("<"+"I"*len(p),*p)).digest()
def main(preview=None):
    rows=[]
    def ok(s):rows.append(s);print("PASS",s,flush=True)
    exe=HERE/"fixtures/grapheme-editor"
    with tempfile.TemporaryDirectory(prefix="pz-r30ca-") as td:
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
                wait(ready);d=D()
                p=launch(exe,port,b"wrong");assert p.wait(timeout=5)==1 and not d.windows()
                p=launch(exe,port,bytes(16));assert p.wait(timeout=5)==3 and not d.windows();ok("invalid length and wrong cookie rejected")
                p=launch(exe,port,cookie)
                def seen():
                    if p.poll() is not None:raise AssertionError(("app exited",p.returncode,p.stderr.read()))
                    wins=d.windows();return wins[0] if len(wins)==1 else None
                w=wait(seen);ok("authenticated native editor window")
                def frame(s,c,a,ww=W,hh=H):
                    want=expected(s,c,a,ww,hh)
                    def matches():
                        if p.poll() is not None:raise AssertionError(("app exited",p.returncode,p.stderr.read()))
                        return d.pixels(w,0,0,ww,hh)==want
                    wait(matches)
                frame("",0,0);ok("empty control exact full-frame pixels")
                d.click(w,60,100);time.sleep(.1)
                for i,ch in enumerate("hello"):
                    d.press(ord(ch));frame("hello"[:i+1],i+1,i+1)
                ok("five actual keyboard inserts exact pixels")
                d.press(0xff51);frame("hello",4,4)
                d.press(0xff51,0xffe1);frame("hello",3,4)
                ok("left and shift-left exact selection")
                d.press(ord("c"),0xffe3);wait(lambda:d.owner()==w)
                assert d.request(b"UTF8_STRING")== (d.atom(b"UTF8_STRING"),8,b"l")
                assert d.request(b"TARGETS")== (4,32,[d.atom(b"TARGETS"),d.atom(b"UTF8_STRING")])
                assert d.request(b"UTF8_STRING",True)==(d.atom(b"UTF8_STRING"),8,b"l")
                assert d.request(b"PZ_UNSUPPORTED")==None
                ok("actual CLIPBOARD ownership and UTF8, TARGETS, None-property, unsupported target")
                d.press(ord("x"),0xffe3);frame("helo",3,3);assert d.request(b"UTF8_STRING")[2]==b"l"
                d.press(ord("v"),0xffe3);frame("hello",4,4);ok("actual cut and owned-clipboard paste")
                d.press(0xff50);frame("hello",0,0)
                d.press(0xffff);frame("ello",0,0)
                d.press(0xff57);frame("ello",4,4)
                d.press(0xff08);frame("ell",3,3)
                ok("home end backspace delete exact")
                d.press(ord("a"),0xffe3);frame("ell",3,0)
                d.press(ord("z"),0xffe1);frame("Z",1,1);ok("select all and shifted replacement")
                ext=d.external_owner();time.sleep(.1)
                d.press(ord("v"),0xffe3);d.external_reply(ext,"éΩ".encode());frame("ZéΩ",3,3);ok("external actual UTF8 clipboard paste")
                for payload,wrong,refuse in [(b"\xff",False,False),(b"q"*1025,False,False),(b"x",True,False),(b"",False,True)]:
                    d.press(ord("v"),0xffe3);d.external_reply(ext,payload,wrong,refuse);time.sleep(.15);frame("ZéΩ",3,3)
                ok("malformed oversized wrong-type and refused external clipboard leave text unchanged")
                d.press(ord("a"),0xffe3);frame("ZéΩ",3,0)
                # Real external UTF-8 clipboard with combining sequence, Bengali conjunct,
                # emoji ZWJ sequence and RI pair. Scalar-cell renderer deliberately unchanged.
                clusters=["A","e\u0301","ক্ষ","👩\u200d❤️\u200d💋\u200d👨","🇮🇳","Z"]
                text="".join(clusters);ends=[0]
                for cl in clusters:ends.append(ends[-1]+len(cl))
                d.press(ord("v"),0xffe3);d.external_reply(ext,text.encode());frame(text,len(text),len(text))
                ok("external clipboard mixed combining Bengali emoji RI clusters")
                for index in range(len(clusters)-1,-1,-1):
                    d.press(0xff51);frame(text,ends[index],ends[index])
                for index in range(1,len(clusters)+1):
                    d.press(0xff53);frame(text,ends[index],ends[index])
                ok("actual left and right move whole graphemes")
                d.press(0xff51);frame(text,ends[-2],ends[-2])
                d.press(0xff51,0xffe1);frame(text,ends[-3],ends[-2])
                d.press(ord("c"),0xffe3);wait(lambda:d.owner()==w)
                assert d.request(b"UTF8_STRING")[2]==clusters[-2].encode()
                ok("shift selects whole RI cluster and clipboard bytes exact")
                d.press(ord("x"),0xffe3);removed="".join(clusters[:-2])+clusters[-1];frame(removed,ends[-3],ends[-3])
                d.press(ord("v"),0xffe3);frame(text,ends[-2],ends[-2])
                d.press(0xff08);frame(removed,ends[-3],ends[-3])
                d.press(0xff08);removed2="".join(clusters[:3])+clusters[-1];frame(removed2,ends[3],ends[3])
                d.press(0xff08);removed3="".join(clusters[:2])+clusters[-1];frame(removed3,ends[2],ends[2])
                ok("cut paste and backspace remove entire flag emoji and Bengali conjunct")
                d.press(0xff51,0xffe1);frame(removed3,ends[1],ends[2])
                if preview:d.preview(w,preview)
                d.press(0xffff);frame("AZ",1,1);ok("actual delete removes selected combining cluster")
                # Insert a joining combining mark at an existing boundary.
                ext2=d.external_owner();time.sleep(.1)
                d.press(ord("v"),0xffe3);d.external_reply(ext2,"\u0301".encode());frame("A\u0301Z",2,2)
                d.press(0xff51);frame("A\u0301Z",0,0);d.press(0xffff);frame("Z",0,0)
                ok("inserted combining mark joins existing cluster and next delete removes it")
                d.press(0xff57);frame("Z",1,1)
                for _ in range(31):d.press(ord("a"))
                frame("Z"+"a"*31,32,32);ok("horizontal scroll keeps caret visible")
                d.f("XResizeWindow",C.c_int,C.c_void_p,C.c_ulong,C.c_uint,C.c_uint)(d.d,w,576,384);d.sync(d.d,0)
                wait(lambda:d.geom(w)[2:]==(576,384));frame("Z"+"a"*31,32,32,576,384);ok("actual resize exact pixels")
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
