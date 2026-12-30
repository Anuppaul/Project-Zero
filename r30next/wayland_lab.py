"""External libwayland-server lab. The native program talks to a real wl_display."""
import ctypes as C
import socket,subprocess,time,os
P=C.c_void_p
I=C.c_int
U=C.c_uint32
lib=C.CDLL('libwayland-server.so.0')

def api(name,result,*args):
    f=getattr(lib,'wl_'+name);f.argtypes=args;f.restype=result;return f
new=api('display_create',P)
destroy=api('display_destroy',None,P)
cleanup=api('display_destroy_clients',None,P)
attach_client=api('client_create',P,P,I)
shm=api('display_init_shm',I,P)
create_global=api('global_create',P,P,P,I,P,P)
resource=api('resource_create',P,P,P,I,U)
release=api('resource_destroy',None,P)
implement=api('resource_set_implementation',None,P,P,P,P)
shm_get=api('shm_buffer_get',P,P)
access=api('shm_buffer_begin_access',None,P)
finish=api('shm_buffer_end_access',None,P)
data=api('shm_buffer_get_data',P,P)
sizes=[api('shm_buffer_get_'+what,I,P) for what in ('width','height','stride','format')]
loop=api('display_get_event_loop',P,P)
dispatch=api('event_loop_dispatch',I,P,I)
flush=api('display_flush_clients',None,P)
post=api('resource_post_event',None,P,U)

def interface(name):
    return C.addressof(C.c_int.in_dll(lib,'wl_'+name+'_interface'))

class Lab:
    def __init__(self):
        self.display=new();assert self.display
        self.errors=[];self.callbacks=[];self.frames=[];self.destroyed=0
        self.buf=None;self.dirty=None;self.frame=None
        def wrapper(target,*args):
            def safe(*v):
                try:target(*v)
                except BaseException as exc:self.errors.append(exc)
            f=C.CFUNCTYPE(None,P,P,*args)(safe);self.callbacks.append(f);return f
        def table(*callbacks):
            t=(P*len(callbacks))(*(C.cast(c,P) if c else None for c in callbacks))
            self.callbacks.append(t);return t
        def remove(client,surface):
            self.destroyed+=1;release(surface)
        def attach(client,surface,b,x,y):
            assert x==y==0 and b and shm_get(b);self.buf=b
        def damage(client,surface,x,y,w,h):
            self.dirty=(x,y,w,h)
        def frame(client,surface,ident):
            self.frame=resource(client,interface('callback'),1,ident);assert self.frame
        def commit(client,surface):
            assert self.buf
            buf=shm_get(self.buf);assert buf
            width,height,stride,fmt=(fn(buf) for fn in sizes)
            assert 0<width<=1024 and 0<height<=1024 and stride==width*4 and fmt==1
            assert self.dirty==(0,0,width,height)
            access(buf)
            try:raw=C.string_at(data(buf),stride*height)
            finally:finish(buf)
            self.frames.append((width,height,raw))
            post(self.buf,0)
            self.buf=self.dirty=None
            if self.frame:
                post(self.frame,0,U(len(self.frames)*16));release(self.frame);self.frame=None
        surface_table=table(wrapper(remove),wrapper(attach,P,I,I),wrapper(damage,I,I,I,I),wrapper(frame,U),None,None,wrapper(commit),None,None,None,None)
        def create(client,comp,ident):
            obj=resource(client,interface('surface'),1,ident);assert obj
            implement(obj,surface_table,None,None)
        comp_table=table(wrapper(create,U),None)
        def bind(client,ptr,version,ident):
            assert version==1
            obj=resource(client,interface('compositor'),1,ident);assert obj
            implement(obj,comp_table,None,None)
        assert create_global(self.display,interface('compositor'),1,None,wrapper(bind,U,U))
        assert shm(self.display)==0
    def run(self,exe,timeout=5):
        # FD 3 carries the transport. No host callbacks execute inside the ELF.
        a,b=socket.socketpair()
        try:
            assert attach_client(self.display,a.detach())
            fd=b.fileno()
            with subprocess.Popen([str(exe)],pass_fds=tuple({3,fd}),preexec_fn=lambda:os.dup2(fd,3),
                                   stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
                b.close()
                try:
                    event_loop=loop(self.display);deadline=time.monotonic()+timeout
                    while time.monotonic()<deadline:
                        assert dispatch(event_loop,10)>=0;flush(self.display)
                        if self.errors:raise self.errors[0]
                        if proc.poll() is not None:
                            assert dispatch(event_loop,0)>=0
                            if self.errors:raise self.errors[0]
                            out,err=proc.communicate()
                            assert proc.returncode==0,(proc.returncode,out,err)
                            return self.frames
                    raise TimeoutError('Wayland surface deadline')
                finally:
                    if proc.poll() is None:proc.kill()
        finally:
            b.close();a.close();cleanup(self.display);destroy(self.display)
