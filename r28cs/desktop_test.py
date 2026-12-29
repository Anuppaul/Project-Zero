"""External automated desktop test. Never a human witness or owner acceptance."""
import argparse, ctypes as C, importlib.util, json, os, pathlib, socket, subprocess as sp, sys, tempfile, time
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'r28cq'))
import owner_session_fix as F
B=F.load_frozen()
spec=importlib.util.spec_from_file_location('x11_test_helpers',ROOT/'r24d/gui_test.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
P,U,I=C.c_void_p,C.c_ulong,C.c_int
PU,PI=C.POINTER(U),C.POINTER(I)
def req(ok,msg):
    if not ok:raise ValueError(msg)
def select_window(hits,parents,qualified):
    if not qualified:
        return None
    # A window manager may duplicate the client title and properties on
    # its ancestors. Only the deepest qualifying title on one ancestry
    # chain is eligible. Independent matches always fail closed.
    candidates=[]
    for w in qualified:
        ancestors=set();node=w
        while node in parents:
            req(node not in ancestors,'window ancestry cycle')
            ancestors.add(node);node=parents[node]
        if set(hits)<=ancestors:candidates.append(w)
    req(len(candidates)==1,'unrelated or ambiguous matching windows')
    return candidates[0]

class Display(G.Display):
    def __init__(self):
        super().__init__()
        def bind(lib,name,rest,args):
            f=getattr(lib,name);f.restype=rest;f.argtypes=args;return f
        self.translate=bind(self.x,'XTranslateCoordinates',I,[P,U,U,I,I,PI,PI,PU])
        self.query=bind(self.x,'XQueryPointer',I,[P,U,PU,PU,PI,PI,PI,PI,C.POINTER(C.c_uint)])
        self.grab=bind(self.x,'XGrabServer',I,[P]);self.ungrab=bind(self.x,'XUngrabServer',I,[P])
        self.xtest=bind(self.t,'XTestQueryExtension',I,[P,PI,PI,PI,PI])
        self.atom=bind(self.x,'XInternAtom',U,[P,C.c_char_p,I])
        self.property=bind(self.x,'XGetWindowProperty',I,[P,U,U,C.c_long,C.c_long,I,U,PU,PI,PU,PU,C.POINTER(C.POINTER(C.c_ubyte))])
        self.protocols=self.atom(self.d,b'WM_PROTOCOLS',0)
        self.delete=self.atom(self.d,b'WM_DELETE_WINDOW',0)
        req(self.xtest(self.d,*[C.byref(I()) for _ in range(4)]),'XTEST unavailable')
    def children(self,w):
        ro,pa=U(),U();children=C.POINTER(U)();n=C.c_uint()
        req(self.tree(self.d,w,C.byref(ro),C.byref(pa),C.byref(children),C.byref(n)),'window tree unavailable')
        try:return list(children[:n.value])
        finally:
            if children:self.free(children)
    def named_tree(self):
        pending=[(w,self.root) for w in self.children(self.root)];hits=[];parents={}
        while pending:
            w,parent=pending.pop()
            req(w not in parents and len(parents)<4096,'window tree limit');parents[w]=parent
            name=C.c_char_p()
            if self.fetch(self.d,w,C.byref(name)) and name:
                try:
                    if name.value==b'Inventory Tally':hits.append(w)
                finally:self.free(C.cast(name,P))
            pending.extend((child,w) for child in self.children(w))
        return hits,parents
    def property32(self,w,prop,kind,expected):
        actual,n,after=U(),U(),U();fmt=I();data=C.POINTER(C.c_ubyte)()
        code=self.property(self.d,w,prop,0,len(expected),0,kind,C.byref(actual),C.byref(fmt),C.byref(n),C.byref(after),C.byref(data))
        try:
            if code!=0 or actual.value!=kind or fmt.value!=32 or n.value!=len(expected) or after.value or not data:return False
            values=C.cast(data,PU)
            return all((values[i]&0xffffffff)==v for i,v in enumerate(expected))
        finally:
            if data:self.free(C.cast(data,P))
    def fingerprint(self,w):
        return (self.property32(w,self.protocols,4,[self.delete])
                and self.property32(w,40,41,[16,0,0,0,0,540,360,0,0,0,0,0,0,0,0,0,0,0]))
    def resolve(self):
        hits,parents=self.named_tree()
        return select_window(hits,parents,[w for w in hits if self.fingerprint(w)])
    def snapshot(self,raw=False):
        self.grab(self.d);self.sync(self.d,0)
        try:return self.named_tree()[0] if raw else self.resolve()
        finally:self.ungrab(self.d);self.sync(self.d,0)
    def pointer(self,w):
        root,child=U(),U();v=[I() for _ in range(4)];mask=C.c_uint()
        req(self.query(self.d,w,C.byref(root),C.byref(child),*[C.byref(x) for x in v],C.byref(mask)),'pointer query unavailable')
        return child.value,mask.value,(v[0].value,v[1].value)
    def hit(self,w):
        node=self.root
        for _ in range(64):
            child,_,_=self.pointer(node)
            if node==w:return not child
            if not child:return False
            node=child
        return False
    def click_target(self,w,x,y):
        req(self.resolve()==w,'expected same unique native client window')
        _,_,width,height=self.geom(w)
        req(width>=540 and height>=360,'test window too small')
        tx,ty=I(),I();child=U()
        req(self.translate(self.d,w,self.root,x+(width-540)//2,y+(height-360)//2,C.byref(tx),C.byref(ty),C.byref(child)),'coordinate translation failed')
        return tx.value,ty.value
    def check_modifiers(self,mask):
        # Ignore Lock and NumLock, but refuse other active modifier/button masks.
        req(not(mask&0x1fed),'release mouse buttons and active modifiers')
    def guarded_click(self,w,x,y,bulk=False):
        # XWayland can defer applying XTEST motion until after the server grab
        # is released. Move first, then revalidate under a fresh grab.
        self.grab(self.d);self.sync(self.d,0)
        try:
            target=self.click_target(w,x,y)
            self.check_modifiers(self.pointer(self.root)[1])
            req(self.motion(self.d,0,*target,0),'pointer motion unavailable')
        finally:
            self.ungrab(self.d);self.sync(self.d,0)
        deadline=time.monotonic()+1
        while self.pointer(self.root)[2]!=target:
            req(time.monotonic()<deadline,'pointer did not reach the requested coordinates')
            time.sleep(.02)

        self.grab(self.d);self.sync(self.d,0)
        shift=False;pressed=False
        try:
            req(self.click_target(w,x,y)==target,'test window moved during pointer positioning')
            _,mask,position=self.pointer(self.root)
            self.check_modifiers(mask)
            req(position==target,'pointer moved before the click')
            req(self.hit(w),'test window obscured')
            if bulk:
                k=self.keycode(self.d,0xffe1);req(k,'Shift key unavailable')
                req(self.key(self.d,k,1,0),'Shift press failed');shift=True
            req(self.button(self.d,1,1,0),'button press failed');pressed=True
            req(self.button(self.d,1,0,0),'button release failed');pressed=False
        finally:
            if pressed:self.button(self.d,1,0,0)
            if shift:self.key(self.d,k,0,0)
            self.ungrab(self.d);self.sync(self.d,0)
        time.sleep(.20)

def child(sock,ds,mode):
    cookie=sys.stdin.buffer.read(17)
    req(len(cookie)==16,'cookie input')
    with B.pinned(B.PINS) as images,socket.socket(fileno=sock) as display:
        code,out=B.run_session(images,ds,display,mode,cookie,60)
        if code!=0:return 1
        sys.stdout.buffer.write(out);return 0

def run(root,connect,cookie):
    result=dict(schema='PZDBES-AUTOMATED-DESKTOP-1',status='FAIL',physical_witness=False,gate_promoted=False,production='NOT_ACCEPTED',modes={})
    fd=B.privdir(root);d=None
    try:
        for name in B.DIRS:os.mkdir(name,0o700,dir_fd=fd)
        d=Display()
        req(not d.snapshot(raw=True),'close any existing Inventory Tally window first')
        with B.packet_dirs(fd) as ds,B.pinned(B.PINS) as images:
            for mode in B.MODES:
                result['stage']=mode+'-launch'
                with connect() as s:
                    p=sp.Popen([sys.executable,'-B',__file__,'--child',str(s.fileno()),*(str(i) for i in ds),mode],pass_fds=(s.fileno(),*ds),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
                try:
                    p.stdin.write(cookie);p.stdin.close();p.stdin=None
                    def seen():
                        req(p.poll() is None,'native session exited before window')
                        return d.snapshot()
                    w=G.wait(seen,8);time.sleep(.5)
                    result['stage']=mode+'-interaction'
                    for x,y,bulk in ((435,94,False),(255,302,False),(435,154,False),(435,154,True),(435,214,False),(255,302,False),(80,302,False),(255,302,False),(430,302,False)):
                        d.guarded_click(w,x,y,bulk)
                    result['stage']=mode+'-native-verification'
                    out,err=p.communicate(timeout=20)
                    req(p.returncode==0 and not err,'native session failed')
                    vals=[];stats=[]
                    for f,limit in zip(ds,(66320,232,848,1488)):
                        b,st=B.read(f,mode,limit);vals.append(b);stats.append(st)
                    content=B.verify_content(images,mode,*vals,out)
                    B.verify_local(images,ds,mode,content,stats,out)
                    B.put(fd,mode+'.json',out)
                    G.wait(lambda:not d.snapshot(raw=True),5)
                    result['modes'][mode]='EXACT_NATIVE_ORIGIN_VERIFIED'
                    print(mode+': EXACT_NATIVE_ORIGIN_VERIFIED',flush=True)
                finally:
                    if p.poll() is None:
                        p.terminate()
                        try:p.communicate(timeout=5)
                        except sp.TimeoutExpired:p.kill();p.communicate()
        result.update(status='AUTOMATED_DESKTOP_PASS',stage='completed')
    except (OSError,ValueError,AssertionError,sp.SubprocessError) as e:
        result['reason']=str(e)
    finally:
        if d is not None:d.close(d.d)
        try:B.put(fd,'automated.json',B.line(result))
        finally:os.close(fd)
    return result

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--run-local',action='store_true',help='authorize automated pointer input to new test window')
    args=a.parse_args()
    if not args.run_local:a.error('--run-local required; keep test window unobscured and hands off mouse and keyboard')
    if B.preflight()!=B.TARGET:
        print('BLOCKED: expected local Ubuntu 26.04 x86-64 target');return 3
    B.cookie_from_output=F.cookie_from_selected_output
    try:path,cookie=B.local_authority()
    except (ValueError,OSError,sp.SubprocessError):print('BLOCKED: local authorization');return 3
    def connect():
        s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        try:s.settimeout(5);s.connect(path);s.settimeout(None);return s
        except BaseException:s.close();raise
    os.umask(0o077)
    root=pathlib.Path(tempfile.mkdtemp(prefix='automated-desktop-',dir=ROOT))
    print('Private automated evidence:',root,flush=True)
    result=run(root,connect,cookie)
    print(json.dumps(result,indent=2));return 0 if result['status']=='AUTOMATED_DESKTOP_PASS' else 1

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--child':
        sys.exit(child(int(sys.argv[2]),tuple(map(int,sys.argv[3:7])),sys.argv[7]))
    sys.exit(main())
