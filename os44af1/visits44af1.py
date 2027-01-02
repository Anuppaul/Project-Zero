"""External native history replay. Replace only the fetch and repaint exits."""
from layout44af1 import *
import ctypes as ct
import mmap
import history44af1 as nav

def suite():
    data=mmap.mmap(-1,0x102000,prot=3)
    base=ct.addressof(ct.c_char.from_buffer(data))
    ui=0x100000
    a=Bytes()
    ops=('add','back_j','forward_j','reload_j')
    for i,op in enumerate(ops):
        a.l('op'+str(i));a.h('55 4889fd')
        if i:a.r('e9',op)
        else:a.h('31c0');a.r('e9','submit')
    a.l('fetch');a.h('31c0 488db530020000 488dbdd8030000 6a0659 f348a5');a.r('e9','submit')
    a.l('link_child');a.h('48be'+q(base+LINKS)+'48bf'+q(base+LAST)+'6a3059 f348a5 6a0158')
    a.l('submit');a.h('89851c040000 50')
    with patch.object(nav,'WORK',base):
        nav.hook(a,'fetch_next')
        a.h('58 c7850402000000000000 b8e8030000');a.r('e8','commit_j')
        a.h('6a0158 5d c3')
        a.l('refresh_ui');a.h('31c0 5d c3')
        nav.history(a)
    code=a.finish()
    mem=mmap.mmap(-1,len(code),prot=3)
    mem.write(code)
    begin=ct.addressof(ct.c_char.from_buffer(mem))
    assert ct.CDLL(None).mprotect(ct.c_void_p(begin),len(mem),5)==0
    call=ct.CFUNCTYPE(ct.c_int,ct.c_void_p)
    add,back,forward,reload_page=[call(begin+a.labels['op'+str(i)]-a.labels['op0']) for i in range(4)]
    arg=base+ui
    def check(count,index):
        assert struct.unpack_from('<3I',data,HISTORY)==(count,index,0)
    def visit(i):
        name=('example.test/page%d'%i).encode()
        data[ui+0x3d8:ui+0x408]=name.ljust(48,b'\0')
        assert add(arg)
        struct.pack_into('<I',data,ui+0x204,i+10)
    def position(i):
        assert data[ui+0x3d8:ui+0x408].split(b'\0')[0]==('example.test/page%d'%i).encode()
        assert struct.unpack_from('<I',data,ui+0x204)[0]==i+10
    for i in range(41):
        visit(i)
        check(min(i+1,16),min(i,15))
    for i in range(39,24,-1):
        assert back(arg)
        check(16,i-25);position(i)
    assert not back(arg)
    for i in range(26,41):
        assert forward(arg)
        check(16,i-25);position(i)
    assert not forward(arg) and reload_page(arg)
    check(16,15);position(40)
    for i in range(5):assert back(arg)
    visit(70)
    check(12,11)
    assert not forward(arg) and back(arg)
    position(35)
    print('PASS 41 visits, oldest 25 evicted, 15 back and 15 forward steps, scroll, boundaries, reload and branch')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    suite()
