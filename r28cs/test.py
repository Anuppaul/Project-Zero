"""Actual authenticated Xorg, including duplicate-title reparented native windows."""
import ctypes as C,os,pathlib,socket,subprocess as sp,tempfile
from unittest.mock import Mock,call,patch
import desktop_test as A
Base=A.Display
class Reparented(Base):
    def __init__(self):
        super().__init__();self.frame=None;self.reparented=0
        def bind(name,rest,args):
            f=getattr(self.x,name);f.restype=rest;f.argtypes=args;return f
        P,U,I=A.P,A.U,A.I
        self.create=bind('XCreateSimpleWindow',U,[P,U,I,I,C.c_uint,C.c_uint,C.c_uint,U,U])
        self.name=bind('XStoreName',I,[P,U,C.c_char_p])
        self.map=bind('XMapWindow',I,[P,U])
        self.reparent=bind('XReparentWindow',I,[P,U,U,I,I])
        self.destroywin=bind('XDestroyWindow',I,[P,U])
    def snapshot(self,raw=False):
        if self.frame is not None and raw and not self.children(self.frame):
            self.destroywin(self.d,self.frame);self.sync(self.d,0);self.frame=None
        value=super().snapshot(raw)
        if raw or not value or self.frame is not None:return value
        w=value;_,_,width,height=self.geom(w)
        self.frame=self.create(self.d,self.root,90,50,width+10,height+25,0,0,0)
        assert self.frame
        self.name(self.d,self.frame,b'Inventory Tally')
        self.reparent(self.d,w,self.frame,5,20)
        self.map(self.d,self.frame);self.map(self.d,w);self.sync(self.d,0)
        assert sorted(super().snapshot(raw=True))==sorted([self.frame,w])
        assert super().snapshot()==w
        # Unrelated same-title window must be rejected even when only
        # the real client has the exact native properties.
        other=self.create(self.d,self.root,0,0,80,80,0,0,0)
        self.name(self.d,other,b'Inventory Tally');self.map(self.d,other);self.sync(self.d,0)
        try:
            try:super().snapshot()
            except ValueError:pass
            else:raise AssertionError('unrelated duplicate accepted')
        finally:self.destroywin(self.d,other);self.sync(self.d,0)
        self.reparented+=1
        print('real duplicate-title frame selected native child; unrelated duplicate refused',flush=True)
        return super().snapshot()

def unit():
    p={11:1,12:11,13:1}
    assert A.select_window([11,12],p,[12])==12
    assert A.select_window([11,12],p,[11,12])==12
    assert A.select_window([11],p,[]) is None
    for hits,qualified in [([11,12,13],[12]),([11,13],[11,13]),([11,12],[11])]:
        try:A.select_window(hits,p,qualified)
        except ValueError:pass
        else:raise AssertionError('ambiguous window accepted')
    print('ancestry selection: normal, nested duplicate, copied properties; unrelated and parent-only refused')

def pointer_regression():
    target=(435,94)
    previous=(400,94)
    for confirmed in (target,previous):
        display=Mock(d=1,root=2)
        display.click_target.return_value=target
        display.pointer.side_effect=[(0,0,p) for p in (previous,previous,target,confirmed)]
        try:
            with patch.object(A.time,'sleep'):
                A.Display.guarded_click(display,3,*target)
        except ValueError as e:
            assert confirmed!=target and str(e)=='pointer moved before the click'
            display.button.assert_not_called()
        else:
            assert confirmed==target
            assert display.button.call_args_list==[call(1,1,1,0),call(1,1,0,0)]
        assert display.grab.call_count==display.ungrab.call_count==2
        calls=display.mock_calls
        assert calls.index(call.motion(1,0,*target,0))<calls.index(call.ungrab(1))
        assert calls.index(call.ungrab(1))<calls.index(call.pointer(2),calls.index(call.ungrab(1)))
    print('deferred pointer motion settles after ungrab; coordinate drift refuses click')

def main():
    unit()
    pointer_regression()
    with tempfile.TemporaryDirectory() as tmp:
        t=pathlib.Path(tmp);cookie=os.urandom(16)
        n=next(i for i in range(97,200) if not pathlib.Path(f'/tmp/.X{i}-lock').exists());port=6000+n
        auth=t/'auth';auth.write_bytes(A.G.auth_record(cookie,n));auth.chmod(0o600)
        os.environ.update(DISPLAY=f'127.0.0.1:{n}',XAUTHORITY=str(auth))
        with (t/'server.log').open('wb') as log:
            p=sp.Popen(['Xorg',f':{n}','-config',str(A.G.R/'xorg.conf'),'-noreset','-nolisten','unix','-nolisten','local','-listen','tcp','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=log,stderr=log)
            try:
                def ready():
                    if p.poll() is not None:raise RuntimeError('private Xorg startup failed')
                    try:socket.create_connection(('127.0.0.1',port),timeout=.2).close();return True
                    except OSError:return False
                A.G.wait(ready,8)
                def connect():
                    s=socket.create_connection(('127.0.0.1',port),timeout=3);s.settimeout(None);return s
                for tag,cls in [('normal',Base),('reparented',Reparented)]:
                    root=t/tag;root.mkdir(mode=0o700);A.Display=cls
                    obs=A.run(root,connect,cookie)
                    assert obs['status']=='AUTOMATED_DESKTOP_PASS',obs
                    assert not obs['physical_witness'] and not obs['gate_promoted'] and not (root/'manifest.json').exists()
                    print(tag+': private authenticated Xorg both native workflows verified; no owner acceptance')
            finally:
                A.Display=Base
                if p.poll() is None:p.terminate();p.wait(timeout=5)
if __name__=='__main__':main()
