"""Two TCP receive rings under one R39 grant. Direct resident instruction bytes."""
from layout44r import *
from extent44r import NET2
import native44g as g
from contextlib import contextmanager
N=g.net39.NET
S=g.SPORT
@contextmanager
def profile():
    class Access(g.Access):
        def l(self,n):
            self.a.l(n)
            if n=='link_wipe':
                self.a.h('498dbf'+d(NET2)+'31c0 b900060000 f348ab')
        def h(self,s):
            if s=='49817e5801390000':
                # Only the browser stream operations get a lane selector,
                # after link_api checks the task generation and grant.
                h,j=self.a.h,self.a.r
                h('49817e5804390000');j('0f82','primary_api_r')
                h('48b8'+q(SELECTOR)+'833800');j('0f84','primary_api_r')
                h('498daf'+d(NET2))
                self.a.l('primary_api_r')
            super().h(s)
    class Wire(g.Wire):
        def l(self,n):
            super().l(n)
            if n=='ip_input':
                # net_rx consumes the next NIC packet before we know its port.
                # Either ring must have room for a full frame on this shared NIC.
                for base in (N,NET2):
                    self.a.h('4183bf'+d(base+4)+'15')
                    self.a.r('0f85','ready_r'+str(base))
                    self.a.h('4181bf'+d(base+0x908)+d(6144))
                    self.a.r('0f87','ip_done')
                    self.a.l('ready_r'+str(base))
        def r(self,op,n):
            # Poll both state machines. The device and FXSAVE area belong
            # to the primary slab irrespective of the packet destination.
            if n=='ip_work' and op=='e8':
                h,j,L=self.a.h,self.a.r,self.a.l
                h('837d0400');j('0f84','poll_b_r')
                h('55');j('e8','ip_work');h('5d')
                L('poll_b_r');h('4183bf'+d(NET2+4)+'00');j('0f84','poll_done_r')
                h('55 498daf'+d(NET2));j('e8','ip_work');h('5d')
                L('poll_done_r')
                return
            self.a.r(op,n)
        def h(self,s):
            h,j,L=self.a.h,self.a.r,self.a.l
            if s=='837d0400' and 'ip_ready' in self.a.labels and 'ip_retire' not in self.a.labels:
                h('4183bf'+d(NET2+4)+'00');j('0f85','pair_active_r')
                self.pair=True
            if s.startswith('0f20c0 50') and getattr(self,'pair',False):
                L('pair_active_r')
            if s=='4189c4 4d8daf'+d(g.RX):
                super().h(s)
                # A shared NIC may return either lane's packet. Dispatch
                # before applying the ordinary Ethernet/IP/TCP checks.
                h('4183bf'+d(NET2+4)+'00');j('0f84','routed_r')
                h('498daf'+d(N)+'4183fc2a');j('0f82','ip_drop')
                h('6641837d0c08');j('0f84','port_route_r')
                h('837d0402');j('0f84','routed_r')
                h('837d0404');j('0f84','routed_r');j('e9','secondary_r')
                L('port_route_r')
                h('66418b4524 663b85'+d(S));j('0f84','routed_r')
                L('secondary_r');h('498daf'+d(NET2))
                L('routed_r');return
            if '668985'+d(S) in s and 'ip_online' in self.a.labels:
                # Two disjoint ephemeral port ranges, retaining random low bits.
                super().h(s)
                h('498d87'+d(N)+'4839c5');j('0f85','high_r')
                h('80a5'+d(S)+'df');j('e9','ports_r')
                L('high_r');h('808d'+d(S)+'20');L('ports_r');return
            super().h(s)
    with patch.object(g,'Access',Access),patch.object(g,'Wire',Wire),g.profile():
        yield
