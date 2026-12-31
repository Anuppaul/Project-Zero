"""R38 desktop bindings. Handwritten machine bytes in the two R37 services."""
from contextlib import contextmanager
from unittest.mock import patch
from registry_abi import d

def cursor(a):
    h,L,j=a.h,a.l,a.r
    h('41837f4800');j('0f84','cursor_done')
    for x,y,w,height,color in [(0,0,3,15,0x07111e),(0,0,12,3,0x07111e),
                                (1,1,1,13,0xffd58a),(1,1,10,1,0xffd58a),
                                (3,3,3,3,0xffd58a),(6,6,3,3,0xffd58a),(9,9,3,3,0xffd58a)]:
        h('418b4740 418b5744 83c0%02x 83c2%02x 6a%02x59 6a%02x5e 41b8'%(x,y,w,height)+d(color))
        j('e8','fill')
    L('cursor_done');h('c3')

def extra(a):
    h,L,j=a.h,a.l,a.r
    def br(cc,n):j('0f'+cc,n)
    def go(n):j('e9',n)
    def status(n):
        j('488d35',n);j('e8','notify');go('refresh')
    def inside(lo,hi,n):
        h('8d8a'+d(-lo)+'81f9'+d(hi-lo));br('82',n)
    L('devices38')
    h('41f7c400000040');br('85','panel_click')
    for scan,op in [(60,1),(62,2),(63,3),(66,4),(64,5),(65,6)]:
        h('4183fc%02x'%scan);br('85','skip_cmd'+str(op))
        if op<=2:
            h('4183fd09');br('85','regular_key')
        h('c785d8000000'+d(op)+'6a1059 6a015a 6a3e58cd80 c785d800000000000000 4885c0')
        br('88','peripheral_error');status('result'+str(op))
        L('skip_cmd'+str(op))
    go('regular_key')
    L('peripheral_error');h('4883f8f5');br('84','busy38')
    h('4883f8ea');br('84','bad_record')
    h('4883f8ed');br('84','missing')
    status('io_error')
    L('busy38');status('busy_pcm')
    L('missing');status('offline')
    L('bad_record');status('invalid')
    L('panel_click');h('4489e0 25ff030000 4489e2 c1ea0a 81e2ff030000')
    h('8d48d4 83f97e');br('83','result_row')
    for i in range(1,6):inside(116+39*(i-1),150+39*(i-1),'mode'+str(i))
    go('refresh')
    L('result_row');h('4183fd05');br('87','refresh')
    h('2dc6000000 3d7e010000');br('83','refresh')
    h('8d8269ffffff 31d2 6a2359 f7f1 83f806');br('83','refresh')
    h('83fa1f');br('83','refresh')
    h('8b9584000000 83ea05');br('83','hit_offset')
    h('31d2')
    L('hit_offset');h('01d0 3b858c000000');br('83','refresh')
    h('898584000000 4183fd05');br('85','enter')
    h('0fb6848500020000 c1e004 488b940588090000 488995d0000000');go('enter')
    for name,s in [('result1','NVMe saved and verified'),('result2','NVMe loaded / Enter saves'),
                   ('result3','Playing stereo PCM'),('result4','Controller reset requested'),
                   ('result5','PCM stopped'),('result6','PCM capture requested'),('io_error','Device error / F8 reset'),
                   ('busy_pcm','PCM busy'),('offline','Device unavailable'),('invalid','Invalid NVMe record')]:
        L(name);a.raw.extend(s.encode().ljust(32,b'\0'))

@contextmanager
def install(w):
    original=w.shell37.body
    panel=w.shell37.panel
    overlay=w.overlay37.overlay
    def desktop(Bytes):
        class WithHardware(Bytes):
            def h(self,s):
                super().h(s)
                if s=='48ff85c0000000':
                    self.r('e9','devices38');self.l('regular_key')
            def finish(self):
                extra(self)
                return super().finish()
        return original(WithHardware)
    def plane(a):
        class Cursor(w.z.g.Layer):
            def h(self,s):
                if s=='c3':cursor(self.a)
                else:self.a.h(s)
        overlay(Cursor(a))
    def panels(n):
        raw=bytearray(panel(n).replace(b'Native  R37',b'Native  R38'))
        if n:
            tip={1:'F5 audio  F6 stop  F7 loop  F8 reset  Enter open',
                 9:'F2 NVMe save  F4 load  Enter PZFS save  Esc back'}.get(n)
            if tip:
                assert len(tip)<=48
                raw[1360:1408]=tip.encode().ljust(48,b'\0')
        return bytes(raw)
    with patch.object(w.shell37,'body',desktop),patch.object(w.shell37,'panel',panels),patch.object(w.overlay37,'overlay',plane):
        yield
