"""R31-I bounded fixed-peer Ethernet/ARP/IPv4/UDP echo service.
Literal x86-64 bytes only. No general networking/routing. RX immutable.
"""
import struct
DCTL=0x1a1000;RX=0x1a2000;TX=0x1a3000;CTL=0x1a4000
MAGIC=b'PZNETS01'
FRAMES=8;ARP=16;UDP=24;DENIED=32;MALFORMED=40;UNSUPPORTED=48
CHECKSUM=56;LENGTH=64;DRIVER=72;SENT=80;IDLE=88;RESULT=96;DRIVER_RESULT=104
MAC4=0x31005452;GUEST2=0x0109;PEER2=0x0209
GUEST_IP=0x010200c0;PEER_IP=0x020200c0
PORT=0x4d7a # network bytes 7a 4d, port 31309
PSEUDO=0x18414 # fixed source+destination IP words and protocol17

def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n&0xffffffff).hex()
    def w(n):return struct.pack('<H',n&0xffff).hex()
    def br(cc,label):j('0f'+cc,label)
    def go(label):j('e9',label)
    def call(label):j('e8',label)
    def push():h('53 55 4154 4155 4156')
    def pop():h('415e 415d 415c 5d 5b c3')
    def rx32(off,val):h('41817c24'+f'{off:02x}'+d(val))
    def rx16(off,val):h('6641817c24'+f'{off:02x}'+w(val))
    def rx8(off,val):h('41807c24'+f'{off:02x}{val:02x}')
    def tx32(off,val):h('41c745'+f'{off:02x}'+d(val))
    def tx16(off,val):h('6641c745'+f'{off:02x}'+w(val))
    def tx8(off,val):h('41c645'+f'{off:02x}{val:02x}')
    def mac(off,tail):rx32(off,MAC4);br('85','svc_denied');rx16(off+4,tail);br('85','svc_denied')
    def txmac(off,tail):tx32(off,MAC4);tx16(off+4,tail)
    def eth(type_):txmac(0,PEER2);txmac(6,GUEST2);tx16(12,type_)
    counter_id=[0]
    def inc(off):
        name='svc_sat_'+str(counter_id[0]);counter_id[0]+=1
        h('49837e'+f'{off:02x}'+'ff');br('84',name)
        h('49ff46'+f'{off:02x}');L(name)
    def exact_len(label):
        # Logical L2 length RBP. Permit only minimum-frame pad bytes.
        h('4839eb');br('82','svc_length')
        h('4889e8 4883f83c');br('83',label)
        h('b83c000000');L(label)
        h('4839c3');br('87','svc_length')
    def clear_tx():
        h('4c89ef 31c0 b900020000 fc f348ab')

    L('svc_init')
    push();h('4d8db7'+d(CTL)+' 49833e00');br('85','svc_init_bad')
    h('4c89f7 31c0 b900020000 fc f348ab')
    h('48b8'+MAGIC.hex()+' 498906')
    h('4d8daf'+d(TX));clear_tx()
    h('31c0');pop()
    L('svc_init_bad');h('48c7c0eaffffff');pop()

    L('svc_frame')
    push();h('4889c3 4d8da7'+d(RX)+' 4d8daf'+d(TX)+' 4d8db7'+d(CTL))
    clear_tx()
    h('48b8'+MAGIC.hex()+' 493906');br('85','svc_frame_uninit')
    inc(FRAMES)
    h('4883fb0e');br('82','svc_length')
    h('4881fbea050000');br('87','svc_length') # 1514 max
    # Known Ethernet types first, fixed source identity for admitted types.
    rx16(12,0x0608);br('84','svc_arp_src')
    rx16(12,0x0008);br('84','svc_ip_src')
    go('svc_unsupported')

    L('svc_arp_src')
    mac(6,PEER2)
    rx32(0,MAC4);br('85','svc_arp_broadcast')
    rx16(4,GUEST2);br('85','svc_denied');go('svc_arp_len')
    L('svc_arp_broadcast')
    rx32(0,0xffffffff);br('85','svc_denied')
    rx16(4,0xffff);br('85','svc_denied')
    L('svc_arp_len')
    h('bd2a000000');exact_len('svc_arp_max')
    rx32(14,0x00080100);br('85','svc_malformed')
    rx16(18,0x0406);br('85','svc_malformed')
    rx16(20,0x0100);br('85','svc_unsupported')
    mac(22,PEER2)
    rx32(28,PEER_IP);br('85','svc_denied')
    rx32(38,GUEST_IP);br('85','svc_denied')
    rx32(32,0);br('85','svc_arp_target_mac')
    rx16(36,0);br('85','svc_denied');go('svc_arp_reply')
    L('svc_arp_target_mac');mac(32,GUEST2)
    L('svc_arp_reply')
    eth(0x0608)
    tx32(14,0x00080100);tx16(18,0x0406);tx16(20,0x0200)
    txmac(22,GUEST2);tx32(28,GUEST_IP);txmac(32,PEER2);tx32(38,PEER_IP)
    inc(ARP);h('b83c000000');go('svc_frame_done')

    L('svc_ip_src')
    mac(6,PEER2);mac(0,GUEST2)
    h('4883fb2a');br('82','svc_length')
    rx8(14,0x45);br('85','svc_unsupported')
    rx8(22,0);br('84','svc_malformed')
    rx8(23,17);br('85','svc_unsupported')
    h('6641f7442414bfff');br('85','svc_unsupported') # allow DF only
    rx32(26,PEER_IP);br('85','svc_denied')
    rx32(30,GUEST_IP);br('85','svc_denied')
    h('410fb76c2410 66c1c508 83fd1c');br('82','svc_length')
    h('81fd1c020000');br('87','svc_length') # 540 max IP total
    h('83c50e');exact_len('svc_ip_max')
    # Header checksum includes checksum field. Valid folded sum = FFFF.
    h('498d7c240e b914000000 31c0');call('svc_sum')
    h('3dffff0000');br('85','svc_checksum')
    h('410fb7442426 66c1c008 8d55de 39d0');br('85','svc_length')
    rx16(34,0);br('84','svc_denied')
    rx16(36,PORT);br('85','svc_denied')
    rx16(40,0);br('84','svc_checksum')
    h('8d4dde 8d8114840100 498d7c2422');call('svc_sum')
    h('3dffff0000');br('85','svc_checksum')

    # Emit deterministic response only after all input checks.
    eth(0x0008);tx8(14,0x45)
    h('8d45f2 66c1c008 6641894510') # IP total
    tx16(22,0x1140);tx32(26,GUEST_IP);tx32(30,PEER_IP)
    tx16(34,PORT)
    h('66418b442422 6641894524 66418b442426 6641894526')
    h('498d74242a 498d7d2a 8d4dd6 f3a4')
    h('498d7d0e b914000000 31c0');call('svc_sum')
    h('6635ffff 66c1c008 6641894518')
    h('8d4dde 8d8114840100 498d7d22');call('svc_sum')
    h('6635ffff');br('85','svc_udp_nonzero')
    h('66b8ffff')
    L('svc_udp_nonzero')
    h('66c1c008 6641894528')
    inc(UDP)
    h('4889e8 4883f83c');br('83','svc_frame_done')
    h('b83c000000');go('svc_frame_done')

    for label,off,errno in (('denied',DENIED,-13),('malformed',MALFORMED,-22),
                            ('unsupported',UNSUPPORTED,-95),('checksum',CHECKSUM,-74),('length',LENGTH,-90)):
        L('svc_'+label);inc(off);h('48c7c0'+d(errno));go('svc_frame_done')
    L('svc_frame_done');h('49894660');pop()
    L('svc_frame_uninit');h('48c7c0eaffffff');pop()
    # Network-order one's-complement SUM (not inverted).
    # RDI buffer, RCX length, EAX bounded initial pseudo sum.
    L('svc_sum')
    h('4883f902');br('82','svc_sum_tail')
    L('svc_sum_words')
    h('0fb717 66c1c208 01d0 4883c702 4883e902 4883f902')
    br('83','svc_sum_words')
    L('svc_sum_tail')
    h('4885c9');br('84','svc_sum_fold')
    h('0fb617 c1e208 01d0')
    L('svc_sum_fold')
    h('89c2 c1ea10 25ffff0000 01d0 89c2 c1ea10 25ffff0000 01d0 c3')

    L('svc_step')
    h('4156 4d8db7'+d(CTL)+' 4983bf'+d(DCTL+8)+'01')
    br('85','svc_step_done')
    h('48b8'+MAGIC.hex()+' 493906');br('85','svc_step_done')
    call('net_rx');h('49894668 4883f8f5');br('84','svc_step_idle')
    h('4885c0');br('8e','svc_step_driver')
    call('svc_frame');h('4885c0');br('8e','svc_step_done')
    call('net_tx');h('49894668 4885c0');br('85','svc_step_driver')
    inc(SENT);go('svc_step_done')
    L('svc_step_idle');inc(IDLE);go('svc_step_done')
    L('svc_step_driver');inc(DRIVER)
    L('svc_step_done');h('31c0 415e c3')
