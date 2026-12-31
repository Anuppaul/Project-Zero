"""Bind SVGA II and DISPI to the existing pinned compositor, shell and authority."""
import svga41 as gpu
from svga41 import net,w,f,z,d,patch,G
from contextlib import contextmanager
market=gpu.market
class Scene(w.Route):
    def l(self,n):
        if n!='ui_span':super().l(n)
    def h(self,s):
        if s.startswith('696a14000a0000 8d6c8500'):
            self.a.r('e8','gpu_dirty');self.a.h('85c0');self.a.r('0f85','ui_offline')
            return
        if s in ('4189ca 41c1e202 41bb000a0000 4529d3','51 f3a5 59 4c01de 4c01df 41ffc8'):return
        if s.startswith('4889ee 498dbf'+d(gpu.SNAP)):
            self.a.h('0faee8 0f31 48c1e220 4809d0 498987'+d(G+0xa8))
        super().h(s)
    def r(self,s,n):
        if n!='ui_span':self.a.r(s,n)
class Routes(market.store.Routes):
    def l(self,n):
        if n=='desktop_file':
            self.a.l(n)
            self.a.h('83bdd80000000e');self.a.r('0f83','gpu_action')
            for k,entry in [(7,'link_grant'),(8,'link_reset')]:
                self.a.h('83bdd8000000%02x'%k);self.a.r('0f84',entry)
            self.a.h('83bdd800000000');self.a.r('0f85','peripheral_action')
        else:super().l(n)
    def h(self,s):
        if s=='498db7'+d(0x19d500)+'488dbd00040000 b9a0000000 f348a5':
            self.a.h('418b87'+d(G+12)+'8985000e0000 418b87'+d(G+24)+'8985040e0000')
        super().h(s)

previous=market.desktop
@contextmanager
def desktop():
    with previous():
        ui=net.driver.ui38;prior=ui.install
        @contextmanager
        def install(mod):
            with prior(mod):
                original=mod.shell37.body
                original_panel=mod.shell37.panel
                def body(Bytes):
                    class Display(Bytes):
                        def h(self,s):
                            super().h(s)
                            if s=='48ff85c0000000':
                                self.h('4183fd01');self.r('0f85','gpu_keys_end')
                                for scan,op in [(31,14),(34,15),(19,16)]:
                                    self.h('4183fc%02x'%scan);self.r('0f85','skip_gpu_'+str(op))
                                    self.h('c785d8000000'+d(op)+'6a1059 6a015a 6a3e58cd80 c785d800000000000000 4885c0')
                                    self.r('0f88','gpu_notice_0');self.r('e9','gpu_notice_'+str(op))
                                    self.l('skip_gpu_'+str(op))
                                self.l('gpu_keys_end')
                        def l(self,n):
                            super().l(n)
                            if n=='apps':
                                self.h('4183fd01');self.r('0f85','display_header_end')
                                self.r('488d35','display_header')
                                self.h('498dbf10050000 6a0659 f348a5 8b85040e0000 0430 41888710050000')
                                self.h('83bd000e000000');self.r('0f85','display_header_end')
                                self.h('41c78713050000'+b'CPU '.hex())
                                self.l('display_header_end')
                        def finish(self):
                            for op,s in [(0,'GPU unavailable / CPU display'),(14,'Display scale changed'),
                                         (15,'Display backend changed'),(16,'GPU reset / queue renewed')]:
                                self.l('gpu_notice_'+str(op));self.r('488d35','gpu_text_'+str(op))
                                self.r('e8','notify');self.r('e9','refresh')
                                self.l('gpu_text_'+str(op));self.raw.extend(s.encode().ljust(32,b'\0'))
                            self.l('display_header');self.raw.extend(b'1x Auto   S Scale   G GPU on/off   R GPU reset'.ljust(48,b' '))
                            return super().finish()
                    return original(Display)
                def panel(n):return original_panel(n).replace(b'Native  R40',b'Native  R41')
                with patch.object(mod.shell37,'body',body),patch.object(mod.shell37,'panel',panel):yield
        with patch.object(ui,'install',install):yield

@contextmanager
def layer():
    with patch.object(w,'Route',Scene),patch.object(market.store,'Routes',Routes), \
         patch.object(market,'desktop',desktop),patch.object(f.k.display,'emit',gpu.emit), \
         patch.object(net,'LIMIT',gpu.LIMIT),patch.object(net,'END',gpu.END):
        yield
def image(mod,cfg,key):
    with layer():return market.image(mod,cfg,key)
