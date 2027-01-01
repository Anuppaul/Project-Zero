"""R44-E resident stream for one granted read on the R39 configured peer."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os44d'))
import native44d as prior
from native44d import *
import net39
from wire39 import TX,RX,CFG,DEST,HW,SPORT,DPORT,TICK,FLIGHT

class Access(net39.z.g.Layer):
    def l(self,n):
        self.a.l(n)
        if n!='link_recv':return
        h,j=self.a.h,self.a.r
        h('837d5c04');j('0f85','link_datagram')
        h('8b4d54 85c9');j('0f8e','link_datagram')
        # Read-only 512-byte windows on a completed 8 KiB stream.
        h('b800020000 39c1 0f47c8 294d54 8b950c090000 018d0c090000')
        h('488db41500100000 48bf'+q(net39.U+0xc00)+'890f 4883c704 89c8 f3a4 837d5400')
        j('0f85','pool_return')
        h('48bf'+q(net39.U+0xc00)+'810f00000080 50 488dbd00100000 31c0 b900040000 f348ab 58');j('e9','pool_return')
        self.a.l('link_datagram')
    def h(self,s):
        h,j=self.a.h,self.a.r
        if s=='49817e5803390000':
            h('49817e5804390000');j('0f85','dtls_api')
            h('4489e0 c1e005 4181bc07'+d(net39.C+88)+d(base.IDENT));j('0f85','link_denied')
            # Do not reuse a DTLS channel for a cleartext read.
            h('837d0408');j('0f85','link_check_size')
            h('c7450400000000');j('e9','link_check_size')
            self.a.l('dtls_api')
        if s.startswith('498b4658 83e003 89455c'):s=s.replace('83e003','83e007')
        h(s)

class Wire(net39.z.g.Layer):
    def l(self,n):
        self.a.l(n)
        if n=='ip_hello':
            self.a.h('837d5c04');self.a.r('0f84','tcp_start')
    def h(self,s):
        h,j=self.a.h,self.a.r
        if s=='41807d1711':
            h('837d0414');j('0f82','udp_proto')
            h('41807d1706');j('0f85','ip_drop')
            j('e9','ip_addresses')
            self.a.l('udp_proto')
        if s=='418b451a 3b85'+d(DEST):self.a.l('ip_addresses')
        if s.startswith('83eb14 410fb74526'):
            h('837d0414');j('0f83','tcp_packet')
        h(s)

def stream(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n='ip_drop'):j('0f'+c,n)
    def go(n):j('e9',n)
    def call(n):j('e8',n)
    # Relative to NET. snd.nxt, rcv.nxt and cumulative response bytes.
    L('tcp_start')
    h('8b85'+d(FLIGHT+15)+'898500090000 31c0 48898504090000 89850c090000 c7450414000000')
    h('41bc02000000 31db');go('tcp_send')
    L('tcp_packet')
    h('83eb14 83fb14');br('82')
    call('tcp_sum');h('3dffff0000');br('85')
    h('410fb6452e c1e802 83e03c 83f814');br('82')
    h('29c3');br('82')
    h('498d740522 418b452a 0fc8 3b8500090000');br('85')
    h('410fb6452f a810');br('84')
    h('a804');br('85','ip_fail')
    h('418b5526 0fca 837d0414');br('85','tcp_read')
    h('3c12');br('85')
    h('85db');br('85')
    h('ffc2 899504090000 c7450415000000 ff4530 41bc18000000 8b5d50');go('tcp_send')
    L('tcp_read')
    h('a8e6');br('85')
    h('3b9504090000');br('85')
    h('8b8d08090000 8d1419 81fa00200000');br('87','ip_fail')
    h('899508090000 488dbc0d00100000 89d9 f3a4 019d04090000')
    h('41bc10000000 a801');br('85','tcp_finish')
    h('85db');br('84','ip_done')
    h('31db');go('tcp_send')
    L('tcp_finish')
    h('85d2');br('84','ip_fail')
    h('ff8504090000 41ffc4 31db 895554 ff4534 c7455000000000 c7450400000000')
    h('488dbd80000000 31c0 b940000000 f348ab')
    L('tcp_send')
    h('4d8daf'+d(TX)+'4c89ef 31c0 6a0859 f348ab 488db5'+d(HW)+'4c89ef 6a0659 f3a4')
    j('488d35','ip_template');h('6a1459 f3a4 41c6451706')
    for off in (CFG,DEST,SPORT):h('8b85'+d(off)+'ab')
    h('8b8500090000 0fc8 ab 8b8504090000 0fc8 ab b050 aa 4489e0 aa b800020000 ab 31c0 66ab')
    h('488db580000000 89d9 f3a4 019d00090000 41f6c403');br('84','tcp_len')
    h('ff8500090000')
    L('tcp_len');h('83c314 8d4314 66c1c008 6641894510 498d7d0e 6a1459 31c0');call('svc_sum')
    h('f7d0 66c1c008 6641894518');call('tcp_sum')
    h('f7d0 66c1c008 6641894532 498b87'+d(TICK)+'4805'+d(480)+'48894518')
    h('8d4322 6a3c59 39c8 0f42c1');go('ip_emit')
    L('tcp_sum');h('8d4306 498d7d1a 6a0859');call('svc_sum')
    h('498d7d22 89d9');go('svc_sum')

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
                self.raw.extend(b'HTTP / peer.test / Unencrypted\0')
                self.l('peer_title')
                self.raw.extend(b'peer.test\0')
                return super().finish()
        with patch.object(view44d,'Bytes',Tabs):
            buf=surface()
        for k,v in [(b'Local address not found',b'Check address or grant'),
                    (b'Type a library name and press Enter',b'Enter URL or search peer.test')]:
            assert k in buf
            buf=buf.replace(k,v.ljust(len(k),b'\0'))
        return buf
    with patch.object(net39,'access',lambda a:access(Access(a))),patch.object(net39.wire39,'emit',wire),patch.object(view44d,'surface',chrome),prior.profile():
        yield
