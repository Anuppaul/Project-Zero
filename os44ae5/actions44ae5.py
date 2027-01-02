"""External native unit tests. Rebase guest pointers into a local arena.
Stop at the transport and repaint boundaries. Integration is tested via QMP.
"""
from application44ae5 import *
from sign44ae5 import release,NAME
import events44ae5 as dispatch
import ctypes as ct
import mmap

def check():
    from extent44ae5 import unpack
    code=unpack(release()[1][NAME])
    engine=document()
    assert code.count(engine)==1
    arena=mmap.mmap(-1,0x800000,prot=3)
    base=ct.addressof(ct.c_char.from_buffer(arena))
    ui=base+0x380000
    a=Bytes()
    a.l('host');a.h('53 55 4154 4155 4156 4157 4889fd 89f0 85d2');a.r('0f85','activate_i')
    a.h('48ba'+q(base+SCAN+FOCUS)+'833a00');a.r('0f85','field_key_i');a.r('e9','normal_key_i')
    with patch.object(dispatch,'CTX',base),patch.object(dispatch,'WORK',base+SCAN):
        events(a)
    a.l('letters')
    start=code.index(b'1234567890-')-2
    table=code[start:start+59]
    assert table[57]==32 and table[19]==ord('r')
    a.raw.extend(table)
    a.l('signed_layout');a.h('6a0c58 c3')
    a.l('js_entry');a.h('cc')
    exits=[]
    for _,label in a.fix:
        if label not in a.labels:
            a.l(label);a.h('b8'+d(len(exits))+'415f415e415d415c 5d5bc3')
            exits.append(label)
    raw=a.finish()
    buf=mmap.mmap(-1,len(raw)+len(engine),prot=3)
    buf.write(raw+engine)
    p=ct.addressof(ct.c_char.from_buffer(buf))
    assert ct.CDLL(None).mprotect(ct.c_void_p(p),len(buf),5)==0
    route=ct.CFUNCTYPE(ct.c_int,ct.c_void_p,ct.c_int,ct.c_int)(p)
    layout=ct.CFUNCTYPE(ct.c_int,ct.c_void_p,ct.c_char_p,ct.c_uint,ct.c_uint)(p+len(raw))
    def invoke(key=0,action=0):
        return exits[route(ui,key,action)]
    def page(source):
        arena[SCAN+FOCUS:SCAN+FOCUS+8192]=bytes(8192)
        struct.pack_into('<I',arena,SCAN+FOCUS+8,1)
        return layout(base,source,len(source),610)
    def url():
        return arena[SCAN+LINKS:SCAN+LINKS+64].split(b'\0')[0]
    struct.pack_into('<I',arena,0x3803d0,1)
    current=b'https://atlas.test/trip/start?x=2\0'
    arena[SCAN+LAST:SCAN+LAST+len(current)]=current
    markup=b'<form method="GET" action="/find"><input name="q"><input name="zone2"><button>Send</button></form>'
    assert page(markup)>0
    assert invoke(action=65)=='parsed'
    for key in (19,57,53,39,13,51):assert invoke(key)=='parsed'
    assert invoke(1)=='parsed' and invoke(19)=='normal_key_i'
    assert invoke(action=66)=='parsed'
    for key in (3,4,14):assert invoke(key)=='parsed'
    assert invoke(28)=='link_child'
    assert url()==b'https://atlas.test/find?q=r+%2F%3A%3D%3F&zone2=2',url()
    assert invoke(action=67)=='link_child'
    print('PASS two controls, encoded query, GET, Enter, button, Esc and backspace')
    for action in (63,68,112,255):assert invoke(action=action)=='blocked'
    assert page(markup.replace(b'GET',b'post'))>0 and invoke(action=67)=='link_child'
    assert url()==b'https://atlas.test/find'
    start=SCAN+FORM_S+384
    assert arena[start:start+8]==bytes([1,2,1,0,9,0,0,0]) and arena[start+32:start+41]==b'q=&zone2='
    assert page(markup.replace(b'GET',b'put'))>0 and invoke(action=67)=='blocked'
    assert page(b'<input type="password">')<0
    assert page(b'<form><form></form></form>')<0
    assert page(b'<button>ok</button>'*48)>0
    assert page(b'<button>ok</button>'*49)<0
    print('PASS action limits, unsupported input, nested forms and POST body, PUT refusal')
    for path,expected in [(b'http://atlas.test/doc',b'/doc'),(b'notes',b'/trip/notes'),(b'/root',b'/root'),(b'https://atlas.test/about',b'/about')]:
        assert page(b'<a href="'+path+b'">go</a>')>0
        assert invoke(action=64)=='link_child' and url()==b'https://atlas.test'+expected
    for path in [b'https://other.test/page',b'//other.test',b'https://atlas.test.fake/test',b'/bad path',b'/'+b'a'*64,b'http://other.test/',b'#id']:
        assert page(b'<a href="'+path+b'">go</a>')>0
        assert invoke(action=64)=='blocked',path
    print('PASS four same-origin targets and seven unsupported destinations')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    check()
