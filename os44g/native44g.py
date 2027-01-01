"""R44-G granted, ordered stream over the configured CONNECT proxy."""
from layout44g import *
from native44e import net39,prior,view44d,surface44,contextmanager,TX,RX,TICK,HW,CFG,DEST,SPORT,DPORT,FLIGHT
from trust44f import proxy,trust
# In direct mode the operator provisions a single TLS service at the
# inherited Q35 peer instead of a managed CONNECT endpoint.
direct_port=None
origin_ipv4=None
U=net39.U

class Access(net39.z.g.Layer):
    def h(self,s):
        h,j,L=self.a.h,self.a.r,self.a.l
        if s=='49817e5801390000':
            h('49817e5804390000');j('0f82','old_link')
            h('4489e0 c1e005 4181bc07'+d(net39.C+88)+d(base.IDENT));j('0f85','link_denied')
            for k,label in [(6,'stream_stop'),(7,'stream_trust'),(4,'stream_begin')]:
                h('49817e58'+d(0x3900+k));j('0f84',label)
            h('837d5c04');j('0f85','link_invalid')
            h('49817e5808390000');j('0f84','stream_recv')
            h('49817e5805390000');j('0f85','link_invalid')
            h('837d0415');j('0f85','link_invalid')
            h('48be'+q(U+0xc00)+'8b0e 8d41ff 3dff010000');j('0f87','link_invalid')
            h('894d50 4883c604 488dbd80000000 f3a4 c7450416000000');j('e9','stream_ok')
            L('stream_recv')
            # Before SYN the same slab still contains the DNS bootstrap flight.
            h('837d0400');j('0f84','stream_ready')
            h('837d0415');j('0f85','link_busy')
            L('stream_ready')
            h('837d5400');j('0f88','link_invalid')
            h('8b8d08090000 81f900200000');j('0f87','link_invalid')
            h('2b8d0c090000');j('0f82','link_invalid');j('0f84','stream_empty')
            h('b800020000 39c1 0f47c8 8b950c090000 018d0c090000')
            h('488db41500100000 48bf'+q(U+0xc04)+'89c8 f3a4 8b950c090000 3b9508090000')
            j('0f85','pool_return')
            h('48c7850809000000000000');j('e9','pool_return')
            L('stream_empty');h('837d0400');j('0f85','link_busy');j('e9','link_invalid')
            L('stream_begin')
            h('837d0400');j('0f85','link_busy')
            j('e9','link_check_size')
            L('stream_stop')
            h('837d5c04');j('0f85','stream_ok')
            h('31c0 894504 48894550 48894558 488dbd80000000 b9f0050000 f348ab')
            L('stream_ok');h('31c0');j('e9','pool_return')
            L('stream_trust')
            # Refuse non-BCD or 12-hour clocks and inconsistent snapshots.
            h('48bf'+q(U+0x800));j('488d35','origin_anchor')
            h('b944000000 f348a5 b00b e670 e471 2406 3c02');j('0f85','link_invalid')
            h('b00a e670 e471 a880');j('0f85','link_busy')
            for reg in [9,8,7,4,2,0]:
                h('b0%02x e670 e471 88c2 c0e804 0430 aa 88d0 240f 0430 aa'%reg)
            h('b00a e670 e471 a880');j('0f85','link_busy')
            h('b000 e670 e471 88c2 c0e804 0430 3847fe');j('0f85','link_busy')
            h('88d0 240f 0430 3847ff');j('0f85','link_busy')
            h('c607'+('01' if direct_port else '00'));j('e9','stream_ok')
            L('origin_anchor');self.a.raw.extend(bytes(544) if direct_port else trust())
            L('old_link')
            h('837d5c04');j('0f84','link_busy')
        if s.startswith('498b4658 83e003 89455c'):s=s.replace('83e003','83e007')
        h(s)

class Wire(previous.Wire):
    def l(self,n):
        super().l(n)
        h,j=self.a.h,self.a.r
        if n=='ip_route' and origin_ipv4 is not None:
            # Only browser TCP in the service phase uses this assigned A
            # record. Keep the resolver and R39 datagram routes unchanged.
            assert direct_port and len(origin_ipv4.packed)==4
            h('837d5c04');j('0f85','regular_route')
            h('837d0404');j('0f85','regular_route')
            h('b8'+origin_ipv4.packed.hex())
            self.a.l('regular_route')
        if n=='ip_work':
            h('837d0416');j('0f84','stream_send')
            h('837d0415');j('0f85','not_waiting')
            h('81bd0809000000180000');j('0f87','ip_done')
            self.a.l('not_waiting')
        if n=='ip_retry':
            h('837d5c04');j('0f84','ip_fail')

def stream(a):
    port=direct_port or proxy()
    class TCP(net39.z.g.Layer):
        def l(self,n):
            self.a.l(n)
            if n=='tcp_start':self.a.h('66c785'+d(DPORT)+port.to_bytes(2,'big').hex())
        def h(self,s):
            s=s.replace('b800020000 ab 31c0','b810000000 ab 31c0').replace('4805'+d(480)+'48894518','4805'+d(6000)+'48894518')
            self.a.h(s)
    a.l('stream_send')
    a.h('c7450415000000 ff4530 41bc18000000 8b5d50');a.r('e9','tcp_send')
    previous.stream(TCP(a))
@contextmanager
def profile():
    access,emit,surface=net39.access,net39.wire39.emit,view44d.surface
    def wire(a,*args):
        emit(Wire(a),*args)
        stream(a)
    def chrome():
        class Tabs(Bytes):
            def l(self,n):
                super().l(n)
                if n.startswith('title_next') and n.endswith('_3'):
                    i=int(n[-3])
                    self.h('41837c24%02x04'%(48+4*i));self.r('0f85','next_tab'+str(i))
                    self.r('488d35','peer_title')
                    self.h('b8'+d(62+136*i)+'ba0a000000 41b8'+d(surface44.INK)+'41b9'+d(surface44.PAPER)+'6a0359')
                    self.r('e8','string')
                if n=='status9':
                    self.h('41837c240c0a');self.r('0f85','count')
                    self.r('488d35','peer_note')
                    self.h('b80d000000 418b5514 81c2'+d(-19)+'41b8'+d(surface44.INK)+'41b9'+d(0xf3f7fa)+'6a0359')
                    self.r('e8','string')
            def finish(self):
                self.l('peer_note')
                self.raw.extend(b'TLS 1.3  /  Direct peer\0' if direct_port else b'TLS 1.3  /  Managed proxy\0')
                self.l('peer_title')
                self.raw.extend(b'HTTPS page\0')
                return super().finish()
        with patch.object(view44d,'Bytes',Tabs):
            buf=surface()
        for k,v in [(b'Local address not found',b'Site or network error'),
                    (b'Type a library name and press Enter',b'Enter HTTPS URL or search words')]:
            assert k in buf
            buf=buf.replace(k,v.ljust(len(k),b'\0'))
        return buf
    with patch.object(net39,'access',lambda a:access(Access(a))),patch.object(net39.wire39,'emit',wire),patch.object(view44d,'surface',chrome),prior.profile():
        yield
