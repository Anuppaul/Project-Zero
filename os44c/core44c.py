"""R44-C supervisor and compositor linkage, all new guest instructions are literal bytes."""
from pathlib import Path
from contextlib import contextmanager
from unittest.mock import patch
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os44b'))
import access44 as files
from access44 import base, k, rig, U, d, q
import reader44, overlay37, hid38, records, controls
from scene36 import LIVE, STATE
from resident37 import Q
from records import SIDE, VIEW2, WORK, STACK, CANVAS, SDK
Bytes=reader44.Bytes
IDENT=base.IDENT
PAINT=0x434252
PICK=PAINT+1
TASK=PAINT+2
TAG=0x43425233
import layout43u as memory
# The R36 font stack is live even while the frame is being painted.
# Reserve separate compositor-only pages after its complete workspace.
SURFACE=base.VA+0x6c0000
SURFACE_BYTES=640*440*4
PHYS=memory.IMAGE_END
assert SURFACE_BYTES%4096==0 and SURFACE+SURFACE_BYTES<=base.VA+0x800000
EXT=SDK+4096+len(records.CODE)
BIG=(6,34,628,440)
SMALL=(40,42,554,422)


def boundary(a):
    h,j,L=a.h,a.r,a.l
    def br(c,n): j('0f'+c,n)
    def reject(c): br(c,'ui_denied')
    L('web_route')
    # A minimized view becomes visible when Tasks returns focus to it.
    h('4183bdf400000000');br('84','web_visible')
    h('44396500');br('85','web_visible')
    h('4183bf'+d(Q+8)+'00');br('85','web_visible')
    h('41c785f400000000000000 56');j('e8','ui_outer');h('5e')
    L('web_visible')
    h('49817e58'+d(PAINT));br('82','file_client')
    h('49817e58'+d(TASK));br('87','file_client')
    # R12 and R13 are the authenticated slot and active window.
    h('4489e0 c1e005 4181bc07'+d(files.audit40.b.C+64+24)+d(IDENT));reject('85')
    h('49817e58'+d(PAINT));br('84','web_update')
    # Only the current foreground task can ask the desktop to open Files
    # or Tasks. Route through the same modal keyboard path as F9 or Tab.
    h('44396500');reject('85')
    h('4183bf'+d(Q+8)+'00');reject('85')
    h('b843000000 ba0f000000 49817e58'+d(TASK)+'0f44c2')
    h('83f80f');br('85','web_dialog')
    h('41c785f400000001000000')
    L('web_dialog');j('e8','web_modal');j('e9','ui_success')
    L('web_modal');h('9c fa fc 53 55 4154 4155 4156');j('e9','desktop_input')
    L('web_update')
    # Only supported window geometries. The painter uses a private surface.
    for off,lo,hi in [(16,554,628),(20,422,440)]:
        h('41817d%02x'%off+d(lo));reject('82')
        h('41817d%02x'%off+d(hi));reject('87')
    h('48be'+q(U+0x500)+'8b868c000000 83f82f');reject('87')
    h('89c3 4c89e7 48c1e70a 498dbc3f'+d(SIDE)+'6a1259 f348a5')
    # No private pointers or user-supplied lengths cross this boundary.
    # Copy at most eleven complete row records and clear the tail.
    h('b830000000 29d8 83f80b 6a0b59 0f47c1 6bc80a')
    h('6bdb50 48be'+q(base.ROWS)+'4801de 6a6e5a 29ca f348a5 89d1 31c0 f348ab')
    h('41c785f0000000'+d(TAG))
    j('e8','ui_outer');j('e9','ui_success')


@contextmanager
def profile():
    from surface44 import surface, glyphs
    with files.profile():
        tail=k.pool
        mouse=hid38.emit
        worker=overlay37.worker
        painter=surface()
        font=glyphs()
        payload=painter.ljust(0x8000,b'\xcc')+font
        assert len(painter)<=0x8000 and len(font)<=4096
        code=records.CODE+payload.ljust(0x9000,b'\xcc')
        assert len(code)<=0x3f000
        def pool(a):
            tail(a)
            edges=[i for i,(_,t) in enumerate(a.fix) if t=='file_client']
            assert len(edges)==1
            i=edges[0]
            a.fix[i]=(a.fix[i][0],'web_route')
            boundary(a)
        class Pointer(k.abi.z.g.Layer):
            def l(self,n):
                self.a.l(n)
                if n=='active38':
                    self.a.h('81baf0000000'+d(TAG));self.a.r('0f85','ordinary_click')
                    self.a.h('4489c8 c1e00a 4409c0 0d00000040');self.a.r('e9','deliver38')
                    self.a.l('ordinary_click')
        def render(B,fault=False):
            class Windows(B):
                def h(self,s):
                    super().h(s)
                    if s=='41ffc4 c1e008 4d8d2c07 49837d0000':
                        # Defer until after the worker's window-present check.
                        self.pending_web=True
                def r(self,op,label):
                    super().r(op,label)
                    if getattr(self,'pending_web',False):
                        self.pending_web=False
                        super().h('4181bdf0000000'+d(TAG))
                        super().r('0f85','legacy_window')
                        super().h('4183bdf400000000')
                        super().r('0f85','next')
                        super().h('4989e3 48bc'+q(STACK)+'4153 4153 48b8'+q(EXT)+'ffd0 5c')
                        super().r('e9','next')
                        self.l('legacy_window')
            return worker(Windows,fault)
        mapping=records.mappings
        def maps(a):
            mapping(a)
            pte=records.PT+(SURFACE-base.VA-0x200000)//512
            a.h('498d87'+d(PHYS)+'48ba0700000000000080 4809d0')
            a.h('498dbf'+d(pte)+'b9'+d(SURFACE_BYTES//4096))
            a.l('web_surface_map');a.h('48ab 480500100000 ffc9');a.r('0f85','web_surface_map')
        with patch.object(memory,'IMAGE_END',PHYS+SURFACE_BYTES),patch.object(records,'mappings',maps),patch.object(k,'pool',pool),patch.object(hid38,'emit',lambda a:mouse(Pointer(a))), \
             patch.object(overlay37,'worker',render),patch.object(records,'CODE',code):
            yield
