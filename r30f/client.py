"""External assistive client. Only public libatspi calls."""
import ctypes as C
l=C.CDLL('libatspi.so.0')
P=C.c_void_p;I=C.c_int;S=C.c_char_p
def fn(name,ret,*args):
    f=getattr(l,'atspi_'+name);f.argtypes=args;f.restype=ret;return f
init=fn('init',I)
desktop=fn('get_desktop',P,I)
count=fn('accessible_get_child_count',I,P,P)
child=fn('accessible_get_child_at_index',P,P,I,P)
name=fn('accessible_get_name',S,P,P)
role=fn('accessible_get_role',I,P,P)
states=fn('accessible_get_state_set',P,P)
contains=fn('state_set_contains',I,P,I)
actions=fn('accessible_get_action_iface',P,P)
activate=fn('action_do_action',I,P,I,P)
import time
events=[]
Callback=C.CFUNCTYPE(None,P,P)
@Callback
def receive(event,user):
    events.append(C.cast(event,C.POINTER(S))[0])
def test():
    assert init()==0
    desk=desktop(0);assert desk and count(desk,None)==1
    root=child(desk,0,None);assert root
    assert (name(root,None),role(root,None),count(root,None))==(b'Preferences',75,4)
    nodes=[]
    for i,title in enumerate([b'Mail',b'News',b'Tips',b'Sync']):
        node=child(root,i,None);assert node
        assert name(node,None)==title and role(node,None)==7
        ss=states(node,None)
        for flag in [8,11,24,25,30,41]:assert contains(ss,flag),(title,flag)
        assert bool(contains(ss,4))==(i in (0,2))
        assert bool(contains(ss,12))==(i==0)
        nodes.append(node)
    listener=fn('event_listener_new',P,Callback,P,P)(receive,None,None)
    reg=fn('event_listener_register',I,P,S,P)
    assert reg(listener,b'object:state-changed',None)
    action=actions(nodes[3]);assert action
    assert fn('action_get_n_actions',I,P,P)(action,None)==1
    assert fn('action_get_action_name',S,P,I,P)(action,0,None)==b'toggle'
    assert activate(action,0,None)
    step=l.g_main_context_iteration;step.argtypes=[P,I];step.restype=I
    until=time.monotonic()+2
    while time.monotonic()<until and len(events)<3:
        step(None,0);time.sleep(.005)
    assert events.count(b'object:state-changed:focused')>=2 and b'object:state-changed:checked' in events,events
    print('PASS libatspi tree, names, roles, flags, toggle and notifications',events,flush=True)
if __name__=='__main__':test()
