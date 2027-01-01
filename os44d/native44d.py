"""Native memory ownership and per-frame copies for the R44-D browser."""
from contextlib import contextmanager
from layout44d import *
import registry_abi as abi
import scene36,frames,surface44,view44d


@contextmanager
def profile():
    build,scene,maps,boundary=frames.emit,scene36.emit,records.mappings,c.boundary
    Layer=c.k.abi.z.g.Layer
    mem=c.memory.bootstrap42.f.k.c
    original_memory=mem.memory_code
    class Identity(Layer):
        def h(self,s):
            self.a.h("498b4668 4883f810" if s=="498b4668 4883f804" else s)
    def extended(a,size,guards):
        class Data(Identity):
            def h(self,s):
                if s=='4c89ef 48be0300000000000080 483d'+d(mem.IDT):
                    self.a.h('483d'+d(size));self.a.r('0f82','ordinary_data')
                    self.a.h('483d'+d(PHYSICAL));self.a.r('0f82','data_next')
                    self.a.l('ordinary_data')
                super().h(s)
        return original_memory(Data(a),END,guards)
    class Frame(Layer):
        def h(self,s):
            self.a.h(s)
            if s=='498b87'+d(0x123000)+'49894500':
                h,j,L=self.a.h,self.a.r,self.a.l
                h('4181bf'+d(abi.WORK+12)+d(base.IDENT));j('0f85','other_app')
                # One signed instance. The parent registry owns the slot until drop.
                h('498dbf'+d(PHYSICAL)+'31c0 b9'+d((STAGED-PHYSICAL)//8)+'f348ab')
                h('498d87'+d(TABLE)+'4883c807 49898508200000')
                h('498d87'+d(PHYSICAL)+'48ba0700000000000080 4809d0')
                h('498dbd80310000 b9'+d(0x1d0))
                L('document_leaves');h('48ab 480500100000 ffc9');j('0f85','document_leaves')
                h('498dbf'+d(TABLE)+'b9'+d((SIZE-0x1d0000)//4096))
                L('image_leaves');h('48ab 480500100000 ffc9');j('0f85','image_leaves')
                L('other_app')
            if s=='49c7450800000000 0f20d8 0f22d8 bb1f000000':
                h,j,L=self.a.h,self.a.r,self.a.l
                h('4983bd0820000000');j('0f84','ordinary_drop')
                h('498dbf'+d(PHYSICAL)+'31c0 b9'+d((FROZEN-PHYSICAL)//8)+'f348ab')
                L('ordinary_drop')
    class Scene(Layer):
        def h(self,s):
            self.a.h(s)
            if s=='498db7'+d(records.SIDE)+'498dbf'+d(records.FROZEN)+'b900080000 f348a5':
                self.a.h('498db7'+d(STAGED)+'498dbf'+d(FROZEN)+'b9'+d((SIZE-LIST)//8)+'f348a5')
                self.a.l('document_frozen')
    class Publish(Layer):
        def h(self,s):
            if s=='41c785f0000000'+d(c.TAG):
                h,j,L=self.a.h,self.a.r,self.a.l
                h('498dbf'+d(STAGED)+'b9'+d((SIZE-LIST)//8)+'48be'+q(U+0x53c)+'813e00020000')
                j('0f87','ui_denied')
                h('833e00');j('0f84','plain_frame')
                h('48be'+q(CTX+LIST)+'f348a5');j('e9','staged_frame')
                L('plain_frame');h('31c0 f348ab')
                L('staged_frame')
            self.a.h(s)
    def table(a):
        maps(a)
        a.h('498d87'+d(FROZEN)+'48ba0500000000000080 4809d0')
        a.h('498dbc24'+d(0x3000+(SNAP-VA)//512)+'b9'+d((SIZE-LIST)//4096))
        a.l('document_readonly');a.h('48ab 480500100000 ffc9');a.r('0f85','document_readonly')
    from lab43u import lab
    install=lab.install
    def catalog(*args,**kw):
        with patch.object(frames,"emit",build),patch.object(scene36,"emit",scene),patch.object(mem,"memory_code",original_memory),patch.object(records,"mappings",maps):
            return install(*args,**kw)
    with patch.object(lab,'install',catalog),patch.object(c.memory,'ARENA',c.memory.PT_BASE+16*4096),patch.object(mem,'memory_code',extended),patch.object(frames,'emit',lambda a,*args:build(Frame(a),*args)), \
         patch.object(scene36,'emit',lambda a,*args:scene(Scene(a),*args)), \
         patch.object(records,'mappings',table),patch.object(c,'boundary',lambda a:boundary(Publish(a))), \
         patch.object(surface44,'surface',view44d.surface), c.profile(),patch.object(c.memory,'IMAGE_END',END),patch.object(c,'PHYS',c.PHYS+0x4000):
        yield
