"""Private authenticated Xorg integration and independent HarfBuzz pixel oracle."""
import sys,struct,hashlib,json,os,socket,tempfile,time,ctypes as C,subprocess as sp,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
import window
sys.path.insert(0,str(ROOT/"r30cn"))
import oracle as line_oracle
sys.path.pop(0)
spec=importlib.util.spec_from_file_location("prior_gui",ROOT/"r30ce/gui_test.py");prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
prior.mask=(HERE/"fixtures/fallback.pzm").read_bytes()
from mixed_oracle import Mixed
mixed_oracle=Mixed()
_D=prior.D
W,H=window.W,window.H;VX,VY,VW,VH=window.VX,window.VY,window.VW,window.VH;ORIGIN=window.ORIGIN
class D(_D):
    def windows(self):
        ro=C.c_ulong();pa=C.c_ulong();children=C.POINTER(C.c_ulong)();n=C.c_uint()
        assert self.tree(self.d,self.root,C.byref(ro),C.byref(pa),C.byref(children),C.byref(n))
        wins=[]
        try:
            for w in children[:n.value]:
                name=C.c_char_p()
                if self.fetch(self.d,w,C.byref(name)) and name:
                    if name.value==b"Project Zero Bengali Latin Editor":wins.append(w)
                    self.free(C.cast(name,C.c_void_p))
        finally:
            if children:self.free(children)
        return wins
def layout(s,word=True):
    # Independent HarfBuzz clusters, then preferred breaks after spaces.
    # In this actual Bengali text test profile all nonspace graphemes
    # belong to alphabetic words; explicit LF handled paragraph-wise.
    rows=[];base=0;break_flags=line_oracle.flags(s);byte_offsets=[0]
    for ch in s:byte_offsets.append(byte_offsets[-1]+len(ch.encode()))
    for part in s.split("\n"):
        raw=part.encode();records=mixed_oracle.records(part);gs=[q[:4] for q in records];clusters=[q[4] for q in records];groups=[];i=0
        while i<len(gs):
            end=i+1
            while end<len(gs) and clusters[end]==clusters[i]:end+=1
            lo=base+len(raw[:clusters[i]].decode());hi=base+len(raw[:clusters[end] if end<len(gs) else len(raw)].decode())
            groups.append((lo,hi,gs[i:end],sum(q[1] for q in gs[i:end])));i=end
        if not groups:rows.append(([],[(base,0)]))
        i=0
        while i<len(groups):
            j=i;pen=0;best=None
            while j<len(groups):
                lo,hi,g,adv=groups[j]
                if j>i and prior.scale(pen+adv)>window.MAX_WIDTH:break
                pen+=adv;j+=1
                if break_flags[byte_offsets[hi]]==1:best=j
            if word and j<len(groups) and best is not None:j=best
            row=[];st=[(groups[i][0],0)];pen=0
            for lo,hi,g,adv in groups[i:j]:row.extend(g);pen+=adv;st.append((hi,prior.scale(pen)))
            rows.append((row,st));i=j
        base+=len(part)+1
    return rows
class Model:
    def __init__(self):self.s="";self.c=self.a=self.row=self.sy=0
    def update(self,s,c,a=None,row=None,reveal=True):
        self.s=s;self.c=c;self.a=c if a is None else a
        rows=layout(s);indices=[i for i,(_,st) in enumerate(rows) if any(q[0]==c for q in st)]
        assert indices,(s,c)
        self.row=indices[-1] if row is None else row;assert self.row in indices
        if reveal:self.sy=min(max(0,len(rows)*64-VH),max(0,min(self.sy,self.row*64) if self.row*64<self.sy else max(self.sy,self.row*64+64-VH)))
    def wheel(self,delta):self.sy=max(0,min(max(0,len(layout(self.s))*64-VH),self.sy+delta*64))
    def point(self,row,c):
        x=dict(layout(self.s)[row][1])[c];return VX+ORIGIN+x,VY+row*64+32-self.sy
    def vertical(self,delta,shift=False):
        rows=layout(self.s);x=dict(rows[self.row][1])[self.c];target=max(0,min(len(rows)-1,self.row+delta))
        c=min(rows[target][1],key=lambda q:(abs(q[1]-x),-q[0]))[0];self.update(self.s,c,self.a if shift else c,target)
    def expected(self,w=W,h=H):
        p=prior.background.copy();rows=layout(self.s);lo,hi=sorted((self.c,self.a))
        for i,(gs,st) in enumerate(rows):
            dy=VY+i*64-self.sy
            if dy>=VY+VH or dy+64<=VY:continue
            sw=1024;q=[0xede7f6]*(sw*64)
            xl=max((x for c,x in st if c<=lo),default=0);xh=max((x for c,x in st if c<=hi),default=0)
            if xh>xl:
                for y in range(8,56):q[y*sw+ORIGIN+xl:y*sw+ORIGIN+xh]=[0xc5b6e5]*(xh-xl)
            pen=0
            for gid,adv,dx,dy1 in gs:
                off,gw,gh,bx,by,n=struct.unpack_from("<IHHhhI",prior.mask,16+gid*16)
                gx=ORIGIN+prior.scale(pen+dx)+bx;gy=window.BASELINE-prior.scale(dy1)+by
                if n:
                    assert 0<=gx<=sw-gw and 0<=gy<=64-gh
                    for j in range(gh):
                        for k in range(gw):
                            pos=(gy+j)*sw+gx+k;v=prior.mask[off+j*gw+k];q[pos]=prior.mix(q[pos],0x382f48,v+(v>>7))
                pen+=adv
            if i==self.row:
                x=ORIGIN+dict(st)[self.c]
                for y in range(8,56):q[y*sw+x:y*sw+x+2]=[0x7451a1]*2
            for y in range(max(VY,dy),min(VY+VH,dy+64)):
                start=(y-dy)*sw;p[y*W+VX:y*W+VX+VW]=q[start:start+VW]
        if (w,h)!=(W,H):p=[p[(y*H//h)*W+x*W//w] for y in range(h) for x in range(w)]
        return hashlib.sha256(struct.pack("<"+"I"*len(p),*p)).digest()
def main(preview=None):
    results=[]
    def ok(s):results.append(s);print("PASS",s,flush=True)
    exe=HERE/"fixtures/fallback-editor";m=Model()
    with tempfile.TemporaryDirectory(prefix="pz-r30cp-") as td:
        t=Path(td);cookie=os.urandom(16);display=next(i for i in range(97,200) if not Path(f"/tmp/.X{i}-lock").exists());port=6000+display
        auth=t/"auth";auth.write_bytes(prior.auth_record(cookie,display));auth.chmod(0o600)
        os.environ["DISPLAY"]=f"127.0.0.1:{display}";os.environ["XAUTHORITY"]=str(auth)
        with (t/"xorg.out").open("wb") as log:
            server=sp.Popen(["Xorg",f":{display}","-config",str(ROOT/"r26e/xorg.conf"),"-noreset","-nolisten","unix","-nolisten","local","-listen","tcp","-auth",str(auth),"-logfile",str(t/"xorg.log"),"-novtswitch","-sharevts"],stdout=log,stderr=log)
            p=None;d=None
            try:
                def ready():
                    if server.poll() is not None:raise AssertionError((t/"xorg.out").read_text())
                    try:s=socket.create_connection(("127.0.0.1",port),timeout=.2);s.close();return True
                    except OSError:return False
                prior.wait(ready);d=D();d.configure_bengali()
                syms=(C.c_ulong*2)(0x10020b9,0xe9)
                d.f("XChangeKeyboardMapping",C.c_int,C.c_void_p,C.c_int,C.c_int,C.POINTER(C.c_ulong),C.c_int)(d.d,246,1,syms,2);d.sync(d.d,0)
                p=prior.launch(exe,port,b"wrong");assert p.wait(timeout=5)==1 and not d.windows()
                p=prior.launch(exe,port,bytes(16));assert p.wait(timeout=5)==3 and not d.windows();ok("wrong cookie and invalid length refused")
                p=prior.launch(exe,port,cookie)
                def seen():
                    if p.poll() is not None:raise AssertionError(("app exited",p.returncode,p.stderr.read()))
                    wins=d.windows();return wins[0] if len(wins)==1 else None
                w=prior.wait(seen)
                def frame(ww=W,hh=H):
                    want=m.expected(ww,hh)
                    def matches():
                        if p.poll() is not None:raise AssertionError(("app exited",p.returncode,p.stderr.read()))
                        return d.pixels(w,0,0,ww,hh)==want
                    try:prior.wait(matches)
                    except AssertionError:
                        print("mismatch",repr(m.s),m.c,m.a,m.row,m.sy,flush=True)
                        d.preview(w,"/tmp/cm-actual.png") if (ww,hh)==(W,H) else None
                        raise
                frame();ok("authenticated empty editor exact pixels")
                d.click(w,VX+ORIGIN,VY+32);d.press(0x1000995);m.update("ক",1);frame()
                d.press(0xff0d);m.update("ক\n",2);frame()
                d.press(0x1000995);m.update("ক\nক",3);frame()
                d.press(0x10009bf);m.update("ক\nকি",4);frame();ok("actual Bengali keyboard and Enter create hard multiline rows")
                d.press(0xff52);m.vertical(-1);frame()
                d.press(0xff54,0xffe1);m.vertical(1,True);frame();ok("actual vertical navigation and shift multiline selection")
                d.press(ord("c"),0xffe3);prior.wait(lambda:d.owner()==w);assert d.request(b"UTF8_STRING")[2]==m.s[min(m.c,m.a):max(m.c,m.a)].encode();ok("multiline clipboard UTF8 including LF")
                ext=d.external_owner();time.sleep(.1);d.press(ord("a"),0xffe3);m.update(m.s,len(m.s),0);frame()
                s="বাংলাদেশ শিক্ষা প্রগতি স্কুল জ্ঞান ক্ষতি প্রকৃতি বাংলাদেশ শিক্ষা প্রগতি স্কুল জ্ঞান ক্ষতি প্রকৃতি\n\nবাংলা শিক্ষা\nক্ষতি জ্ঞান\nস্কুল প্রকৃতি\nবাংলাদেশ"
                d.press(ord("v"),0xffe3);d.external_reply(ext,s.encode());m.update(s,len(s));frame();assert m.sy>0 and len(layout(s))>6;ok("native wrapped paste and caret-driven vertical scrolling")
                assert layout(s)!=layout(s,False);assert s[layout(s)[0][1][-1][0]-1]==" ";ok("word-aware break differs from cluster wrap and preserves space")
                for _ in range(3):d.click(w,VX+12,VY+12,4);m.wheel(-1);frame()
                d.click(w,VX+12,VY+12,5);m.wheel(1);frame();ok("actual mouse wheel scroll independent of caret")
                d.f("XClearArea",C.c_int,C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_int)(d.d,w,0,0,W,H,1);d.sync(d.d,0);frame();ok("expose redraw preserves manual scroll")
                # Oversized surface restoration keeps the pre-existing logical selection/viewport.
                d.f("XResizeWindow",C.c_int,C.c_void_p,C.c_ulong,C.c_uint,C.c_uint)(d.d,w,800,400);d.sync(d.d,0);prior.wait(lambda:d.geom(w)[2:]==(800,400));time.sleep(.1)
                d.press(0xff54);d.click(w,VX+12,VY+12,5)
                d.f("XResizeWindow",C.c_int,C.c_void_p,C.c_ulong,C.c_uint,C.c_uint)(d.d,w,W,H);d.sync(d.d,0);prior.wait(lambda:d.geom(w)[2:]==(W,H));frame();ok("oversized restore preserves caret and manual scroll")
                d.press(0xff50);m.update(s,0);frame();assert m.sy==0
                rows=layout(s);assert rows[0][1][-1][0]==rows[1][1][0][0]
                boundary=rows[0][1][-1][0];d.click(w,*m.point(0,boundary));m.update(s,boundary,row=0);frame()
                d.click(w,*m.point(1,boundary));m.update(s,boundary,row=1);frame();ok("both visual affinities at the same soft wrap byte")
                l=rows[0][1][1][0];r=rows[2][1][1][0]
                d.drag(w,*m.point(0,l),*m.point(2,r),lambda:None);m.update(s,r,l,row=2);frame()
                d.press(ord("c"),0xffe3);prior.wait(lambda:d.owner()==w);assert d.request(b"UTF8_STRING")[2]==s[l:r].encode();ok("actual cross-wrap drag and exact clipboard bytes")
                if preview:d.preview(w,preview)
                d.drag(w,*m.point(2,r),*m.point(0,l));m.update(s,l,r,row=0);frame();ok("reverse cross-row drag")
                d.press(ord("x"),0xffe3);removed=s[:l]+s[r:];m.update(removed,l);frame();assert d.request(b"UTF8_STRING")[2]==s[l:r].encode()
                d.press(ord("v"),0xffe3);m.update(s,r);frame();ok("native cross-row cut and paste roundtrip")
                ext=d.external_owner();time.sleep(.1);d.press(ord("a"),0xffe3);m.update(s,len(s),0);frame()
                for raw in ("α\n".encode(),b"\xff",b" "*1025,"ক্খ".encode(),"\u1b05\u1b44\u1b05".encode()):
                    d.press(ord("v"),0xffe3);d.external_reply(ext,raw);time.sleep(.15);frame()
                ok("invalid or unsupported multiline paste refused atomically")
                # Emergency wrap with an unbroken word, then insert a space to
                # establish a preferred boundary and verify actual live reflow.
                long="ক"*64
                d.press(ord("v"),0xffe3);d.external_reply(ext,long.encode());m.update(long,len(long));frame()
                assert len(layout(long))>1 and layout(long)==layout(long,False)
                d.press(0xff50);m.update(long,0);frame()
                split=8;d.click(w,*m.point(0,split));m.update(long,split,row=0);frame()
                d.press(ord(" "));changed=long[:split]+" "+long[split:];m.update(changed,split+1);frame()
                assert layout(changed)!=layout(changed,False)
                ok("emergency grapheme wrap and live space insertion reflow")
                d.press(ord("a"),0xffe3);m.update(changed,len(changed),0);frame()
                d.press(ord("v"),0xffe3);d.external_reply(ext,s.encode());m.update(s,len(s));frame()
                # Previously refused Bengali danda is now accepted and
                # participates in native preferred breaks. Verify actual copy.
                punct=("বাংলা১২৩।শিক্ষা৪৫৬।প্রগতি৭৮৯।স্কুল০।জ্ঞান।ক্ষতি।প্রকৃতি।"*3)
                d.press(ord("a"),0xffe3);m.update(s,len(s),0);frame()
                d.press(ord("v"),0xffe3);d.external_reply(ext,punct.encode());m.update(punct,len(punct));frame()
                assert layout(punct)!=layout(punct,False)
                d.press(ord("a"),0xffe3);m.update(punct,len(punct),0);frame()
                d.press(ord("c"),0xffe3);prior.wait(lambda:d.owner()==w);assert d.request(b"UTF8_STRING")[2]==punct.encode()
                if preview:d.preview(w,preview)
                ok("Bengali digit and danda live admission, contextual wrap and exact clipboard")
                ext=d.external_owner();time.sleep(.1)
                mixed="“বাংলা” — (১২৩) ₹1,234.56\n৳১২৩.৪৫ — কে, কৈ, কৌ!\nশিক্ষা (456) ◌"
                d.press(ord("v"),0xffe3);d.external_reply(ext,mixed.encode());m.update(mixed,len(mixed));frame()
                d.press(ord("!"),0xffe1);mixed+="!";m.update(mixed,len(mixed));frame()
                # Real UCS keyboard mapping for the rupee sign.
                d.press(0x10020b9);mixed+="₹";m.update(mixed,len(mixed));frame()
                if preview:d.preview(w,preview)
                d.press(ord("a"),0xffe3);m.update(mixed,len(mixed),0);frame()
                d.press(ord("c"),0xffe3);prior.wait(lambda:d.owner()==w);assert d.request(b"UTF8_STRING")[2]==mixed.encode()
                ok("mixed Bengali punctuation, numeric and currency paste, live keys and exact clipboard")
                ext=d.external_owner();time.sleep(.1)
                mixed="Project Zero — বাংলা\nAVATAR: Café Café ₹123\nEnglish & বাংলা (456)"
                d.press(ord("v"),0xffe3);d.external_reply(ext,mixed.encode());m.update(mixed,len(mixed));frame()
                d.press(ord(" "));mixed+=" ";m.update(mixed,len(mixed));frame()
                d.press(ord("A"),0xffe1);mixed+="A";m.update(mixed,len(mixed));frame()
                d.press(ord("V"),0xffe1);mixed+="V";m.update(mixed,len(mixed));frame()
                d.press(0xe9);mixed+="é";m.update(mixed,len(mixed));frame()
                if preview:d.preview(w,preview)
                d.press(ord("a"),0xffe3);m.update(mixed,len(mixed),0);frame()
                d.press(ord("c"),0xffe3);prior.wait(lambda:d.owner()==w);assert d.request(b"UTF8_STRING")[2]==mixed.encode()
                ok("live Bengali Latin fallback, kerning, accent keyboard, mixed clipboard and exact pixels")
                ext=d.external_owner();time.sleep(.1)
                d.press(ord("v"),0xffe3);d.external_reply(ext,s.encode());m.update(s,len(s));frame()
                d.press(0xff50);m.update(s,0);frame()
                d.f("XResizeWindow",C.c_int,C.c_void_p,C.c_ulong,C.c_uint,C.c_uint)(d.d,w,768,460);d.sync(d.d,0)
                prior.wait(lambda:d.geom(w)[2:]==(768,460));frame(768,460)
                c=layout(s)[0][1][1][0];x,y=m.point(0,c);d.click(w,(x*768+W-1)//W,(y*460+H-1)//H);m.update(s,c,row=0);frame(768,460);ok("resized viewport exact pixels and coordinate hit")
                d.click(w,50,50,3);assert p.wait(timeout=5)==0;prior.wait(lambda:not d.windows());ok("close removes actual window")
                p=prior.launch(exe,port,cookie);w=prior.wait(seen);m=Model();frame();d.close(d.d);d=None;server.terminate();server.wait(timeout=5);assert p.wait(timeout=5) in (3,4);ok("server disconnect bounded exit")
            finally:
                if d:d.close(d.d)
                if p and p.poll() is None:p.kill();p.wait()
                if server.poll() is None:server.terminate();server.wait(timeout=5)
    return results
if __name__=="__main__":Path(sys.argv[1]).write_text(json.dumps(main(sys.argv[2] if len(sys.argv)>2 else None),indent=2)+"\n")
