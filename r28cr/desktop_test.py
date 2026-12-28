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
class Display(G.Display):
    def __init__(self):
        super().__init__()
        def bind(lib,name,rest,args):
            f=getattr(lib,name);f.restype=rest;f.argtypes=args;return f
        self.translate=bind(self.x,'XTranslateCoordinates',I,[P,U,U,I,I,PI,PI,PU])
        self.query=bind(self.x,'XQueryPointer',I,[P,U,PU,PU,PI,PI,PI,PI,C.POINTER(C.c_uint)])
        self.grab=bind(self.x,'XGrabServer',I,[P]);self.ungrab=bind(self.x,'XUngrabServer',I,[P])
        self.xtest=bind(self.t,'XTestQueryExtension',I,[P,PI,PI,PI,PI])
        req(self.xtest(self.d,*[C.byref(I()) for _ in range(4)]),'XTEST unavailable')
    def children(self,w):
        ro,pa=U(),U();children=C.POINTER(U)();n=C.c_uint()
        req(self.tree(self.d,w,C.byref(ro),C.byref(pa),C.byref(children),C.byref(n)),'window tree unavailable')
        try:return list(children[:n.value])
        finally:
            if children:self.free(children)
    def windows(self):
        pending=self.children(self.root);hits=[];seen=set()
        while pending:
            w=pending.pop()
            req(w not in seen and len(seen)<4096,'window tree limit');seen.add(w)
            name=C.c_char_p()
            if self.fetch(self.d,w,C.byref(name)) and name:
                try:
                    if name.value==b'Inventory Tally':hits.append(w)
                finally:self.free(C.cast(name,P))
            pending.extend(self.children(w))
        return hits
    def pointer(self,w):
        root,child=U(),U();v=[I() for _ in range(4)];mask=C.c_uint()
        req(self.query(self.d,w,C.byref(root),C.byref(child),*[C.byref(x) for x in v],C.byref(mask)),'pointer query unavailable')
        return child.value,mask.value
    def hit(self,w):
        node=self.root
        for _ in range(64):
            child,_=self.pointer(node)
            if node==w:return not child
            if not child:return False
            node=child
        return False
    def guarded_click(self,w,x,y,bulk=False):
        self.grab(self.d);self.sync(self.d,0)
        shift=False;pressed=False
        try:
            req(self.windows()==[w],'expected unique test window')
            _,_,width,height=self.geom(w)
            req(width>=540 and height>=360,'test window too small')
            tx,ty=I(),I();child=U()
            req(self.translate(self.d,w,self.root,x+(width-540)//2,y+(height-360)//2,C.byref(tx),C.byref(ty),C.byref(child)),'coordinate translation failed')
            _,mask=self.pointer(self.root)
            # Ignore Lock and NumLock, but refuse other active modifier/button masks.
            req(not(mask&0x1fed),'release mouse buttons and active modifiers')
            req(self.motion(self.d,0,tx.value,ty.value,0),'pointer motion unavailable')
            self.sync(self.d,0)
            req(self.hit(w),'test window obscured or pointer movement unsupported')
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
        req(not d.windows(),'close any existing Inventory Tally window first')
        with B.packet_dirs(fd) as ds,B.pinned(B.PINS) as images:
            for mode in B.MODES:
                result['stage']=mode+'-launch'
                with connect() as s:
                    p=sp.Popen([sys.executable,'-B',__file__,'--child',str(s.fileno()),*(str(i) for i in ds),mode],pass_fds=(s.fileno(),*ds),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
                try:
                    p.stdin.write(cookie);p.stdin.close();p.stdin=None
                    def seen():
                        req(p.poll() is None,'native session exited before window')
                        ws=d.windows();req(len(ws)<=1,'multiple matching windows')
                        return ws[0] if ws else None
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
                    G.wait(lambda:not d.windows(),5)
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
