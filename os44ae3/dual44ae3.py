"""Demand-driven TCP receive rings under one R39 grant. Direct resident instruction bytes."""
from layout44ae3 import *
from extent44ae3 import NET2
import native44g as g
from contextlib import contextmanager
N=g.net39.NET
S=g.SPORT
rings=[N]+[NET2+0x3000*i for i in range(LANES-1)]
@contextmanager
def profile():
    class Access(g.Access):
        def l(self,n):
            self.a.l(n)
            if n=='link_wipe':
                self.a.h('498dbf'+d(NET2)+'31c0 b9'+d((LANES-1)*0x600)+'f348ab')
        def h(self,s):
            if s=='49817e5801390000':
                # Only the browser stream operations get a lane selector,
                # after link_api checks the task generation and grant.
                h,j=self.a.h,self.a.r
                h('49817e5804390000');j('0f82','primary_api_r')
                h('48b8'+q(SELECTOR)+'8b00 85c0');j('0f84','primary_api_r')
                h('83f810');j('0f83','link_invalid')
                h('69c000300000 498dac07'+d(NET2-0x3000))
                self.a.l('primary_api_r')
                h('49817e5805390000');j('0f85','normal_link_t')
                h('837d0416');j('0f84','link_busy')
                self.a.l('normal_link_t')
            super().h(s)
    class Wire(g.Wire):
        def l(self,n):
            super().l(n)
            if n=='ip_input':
                # net_rx consumes the next NIC packet before we know its port.
                # Every ring must have room for a full frame on this shared NIC.
                for base in rings:
                    self.a.h('4183bf'+d(base+4)+'15')
                    self.a.r('0f85','ready_r'+str(base))
                    self.a.h('4181bf'+d(base+0x908)+d(6144))
                    self.a.r('0f87','ip_done')
                    self.a.l('ready_r'+str(base))
        def r(self,op,n):
            # Poll active state machines. The device and FXSAVE area belong
            # to the primary slab irrespective of the packet destination.
            if n=='ip_work' and op=='e8':
                h,j,L=self.a.h,self.a.r,self.a.l
                for i,base in enumerate(rings):
                    h('4183bf'+d(base+4)+'00');j('0f84','skip_s'+str(i))
                    h('55 498daf'+d(base));j('e8','ip_work');h('5d')
                    L('skip_s'+str(i))
                return
            self.a.r(op,n)
        def h(self,s):
            h,j,L=self.a.h,self.a.r,self.a.l
            if s=='837d0400' and 'ip_ready' in self.a.labels and 'ip_retire' not in self.a.labels:
                for base in rings[1:]:h('4183bf'+d(base+4)+'00');j('0f85','pair_active_r')
                self.pair=True
            if s.startswith('0f20c0 50') and getattr(self,'pair',False):
                L('pair_active_r')
            if s=='4189c4 4d8daf'+d(g.RX):
                super().h(s)
                # A shared NIC may return either lane's packet. Dispatch
                # before applying the ordinary Ethernet/IP/TCP checks.
                h('4183fc2a');j('0f82','ip_drop')
                h('6641837d0c08');j('0f84','port_route_r')
                # ARP replies have no ports. Route to a waiting neighbour.
                for base in rings:
                    h('498daf'+d(base)+'837d0402');j('0f84','routed_r')
                    h('837d0404');j('0f84','routed_r')
                j('e9','ip_drop')
                L('port_route_r');h('66418b4524')
                for base in rings:
                    h('498daf'+d(base)+'663b85'+d(S));j('0f84','routed_r')
                j('e9','ip_drop')
                L('routed_r');return
            if '668985'+d(S) in s and 'ip_online' in self.a.labels:
                super().h(s)
                h('80a5'+d(S)+'87')
                for i,base in enumerate(rings[1:],1):
                    h('498d87'+d(base)+'4839c5');j('0f85','port_s'+str(i))
                    h('808d'+d(S)+'%02x'%(8*i));j('e9','ports_r')
                    L('port_s'+str(i))
                L('ports_r');return
            super().h(s)
    # Several connections can wait behind other full certificate checks
    # under TCG. Keep a finite per-flight deadline for the granted stream.
    stream=g.stream
    class Deadline(g.net39.z.g.Layer):
        def h(self,s):
            self.a.h(s.replace('4805'+d(6000)+'48894518','4805'+d(24000)+'48894518'))
    import access44, access44ae3
    with patch.object(access44,'profile',access44ae3.profile),patch.object(g,'stream',lambda a:stream(Deadline(a))),patch.object(g,'Access',Access),patch.object(g,'Wire',Wire),g.profile():
        yield
