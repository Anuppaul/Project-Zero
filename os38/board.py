"""Pinned device service. Physical offsets are relative to the resident data base."""
from registry_abi import d,q,U,VA
from scene36 import LIVE,STATE
D=0x427000
LIMIT=D+0x18000
END38=LIMIT+0x2b0000
MM=0x110000000
# 0 signature, 8 polls, 10 UHCI, 14 mixer, 18 AC97 bus master,
# 20 NVMe BAR, 28/2c/30 BDFs, 34 reset count. 40 USB, 80 audio, c0 storage.
# Pages 1..3 UHCI, 4 private PT, 5..b NVMe, c..16 AC97.
import storage38,usb38,sound38

def emit(a):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def br(cc,n):j('0f'+cc,n)
    def go(n):j('e9',n)
    L('board_poll')
    h('9c fa fc 50 51 52 53 55 56 57 4150 4151 4152 4153 4154 4155 4156 498daf'+d(D))
    h('48ff4508 837d0000');br('85','board_live')
    h('48b8'+b'PZHWR038'.hex()+'48894500')
    # Reuse the complete bus-zero inventory. Reject duplicate matches, bridges,
    # missing decode, non-IO ports and unexpected BAR types before access.
    h('4981bf'+d(0x192028)+d(256));br('85','board_exit')
    for kind,ident,cls,off,mask in [('usb',0x70208086,0xc0300,0x28,5),('audio',0x24158086,0x40100,0x2c,5),('nv',0x00101b36,0x10802,0x30,6)]:
        end='dev_no_'+kind;skip='dev_next_'+kind
        h('498db7'+d(0x192100)+'418b8f'+d(0x192008)+'31ff 85c9');br('84',end)
        h('81f900010000');br('87',end)
        L('dev_find_'+kind);h('817e04'+d(ident));br('85',skip)
        h('4885ff');br('85',end)
        h('4889f7')
        L(skip);h('4883c62c ffc9');br('85','dev_find_'+kind)
        h('4885ff');br('84',end)
        h('8b4708 c1e808 3d'+d(cls));br('85',end)
        h('f7471000007f00');br('85',end)
        h('8b470c 83e0%02x 83f8%02x'%(mask,mask));br('85',end)
        if kind=='nv':
            # The QEMU profile uses a 64-bit, non-prefetchable, high memory BAR.
            h('488b4714 89c2 81e2ff3f0000 83fa04');br('85',end)
            h('4889c2 48c1ea20 85d2');br('84',end)
            h('81fa00010000');br('83',end)
            h('4883e0f0 48894520')
        else:
            for src,dest,alignment in ([(36,16,32)] if kind=='usb' else [(20,20,256),(24,24,64)]):
                h('8b47%02x 89c2 81e2'%src+d(0xffff0000+alignment-1)+'83fa01');br('85',end)
                h('3d00100000');br('82',end)
                h('ffc8 8945%02x'%dest)
        h('8b07 8945%02x'%off)
        L(end)
    call('board_reset')
    L('board_live')
    call('usb_poll');call('pcm_poll')
    L('board_exit');h('415e 415d 415c 415b 415a 4159 4158 5f 5e 5d 5b 5a 59 58 9d c3')
    L('board_reset');h('ff4534')
    for k,n in [(0x28,'usb_init'),(0x2c,'pcm_init'),(0x30,'nv_init')]:
        h('837d%02x00'%k);br('84',n+'_absent');call(n);L(n+'_absent')
    h('c3')
    # Called after authentication and the AP join, before normal PZFS dispatch.
    L('peripheral_action')
    h('53 55 4154 4155 4156 498daf'+d(D)+'49be'+q(U)+'418b86d8000000')
    for op,n in [(1,'nv_export'),(2,'nv_import'),(3,'pcm_play'),(4,'board_reinit'),(5,'pcm_cancel'),(6,'pcm_record')]:
        h('83f8%02x'%op);br('85','next_'+n)
        if op in (1,2):
            h('4183be8000000009');br('85','hw_invalid')
        if op==4:call('board_reset');h('31c0')
        else:call(n)
        go('hardware_return')
        L('next_'+n)
    L('hw_invalid');h('48c7c0eaffffff')
    L('hardware_return');h('415e 415d 415c 5d 5b');go('pool_return')
    storage38.emit(a,MM)
    sound38.emit(a)
    usb38.emit(a)
