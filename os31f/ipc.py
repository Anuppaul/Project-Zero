"""R31-F literal x86-64 IPC; R15 report, RBX scheduler, R14 record.
Claimed RSI is logged but never authorized; each transaction reserves audit
space first. Queue slots are cleared on dequeue and epoch revoke.
"""
import struct
CTL=0x18c000; POLICY=0x18d000; QUEUE=0x18e000; AUDIT=0x18f000
MAGIC=b'PZIPC001'

def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(x):return struct.pack('<I',x&0xffffffff).hex()
    def go(name):j('e9',name)
    def br(cc,name):j('0f'+cc,name)
    def fatal(cc='85'):br(cc,'ipc_fatal')
    def cmp_mem(base,off,val):
        h({'r13':'49837d','rbp':'48837d','rdx':'48837a'}[base]+f'{off:02x}{val&255:02x}')
    L('ipc_init')
    h('498d97'+d(CTL)+' 48833a00');fatal()
    h('4889d7 31c0 b9000c0000 fc f348ab')
    h('48b8'+MAGIC.hex()+' 488902')
    for endpoint,rights in ((0,(6,1)),(1,(2,1))):
        for off,value in ((0,1),(8,rights[0]),(16,rights[1])):
            h('49c787'+d(POLICY+endpoint*0x80+off)+d(value))
        h('49c787'+d(QUEUE+endpoint*0x100+16)+d(1))
    h('31c0 c3')
    L('ipc_dispatch')
    h('55 4154 4155')
    # Re-derive authenticated subject and current task record.
    h('498d87'+d(0x14a000)+' 4839d8');fatal()
    h('48b8'+b'PZSCH001'.hex()+' 483903');fatal()
    h('48837b0801');fatal()
    h('4c8b6310 4983fc0a');fatal('83')
    h('4c89e1 48c1e108 498d87'+d(0x14b000)+' 4801c8 4c39f0');fatal()
    h('49833e02');fatal()
    h('4969c400600000 498d8407'+d(0x150000)+' 49394608');fatal()
    h('0f20da 4839d0');fatal()
    h('498d97'+d(CTL)+' 48b8'+MAGIC.hex()+' 483902');fatal()
    h('488b4208 483d80000000');br('83','ipc_overflow')
    # Audit ordinal, subject, op, operand, input RDX and claimed RSI.
    h('486bc860 4d8d87'+d(AUDIT)+' 4901c8 48ffc0 498900')
    h('4d896008 4d8b5650 4d895010 4d8b4e58 4d894818')
    h('498b4e68 49894820 498b4e70 49894828')
    h('31c0 49894050 49894058')
    h('4983fa10');br('84','ipc_endpoint')
    h('4983fa11');br('82','ipc_invalid')
    h('4983fa13');br('87','ipc_invalid')
    h('4d89cb 49c1eb20 4589c9 4d85db');br('84','ipc_invalid')
    L('ipc_endpoint')
    h('4983f901');br('87','ipc_invalid')
    h('4c89c8 48c1e007 4d8dac07'+d(POLICY)+' 48d1e0 498dac07'+d(QUEUE))
    h('498b4500 4885c0');fatal('84')
    h('49894050 49894058')
    h('4b8b4ce508') # rights[authenticated subject]
    h('4983fa10');br('85','ipc_handle')
    h('4885c9');br('84','ipc_denied')
    h('48c1e020 4c09c8');go('ipc_finish')
    L('ipc_handle')
    h('4c39d8');br('85','ipc_stale')
    cmp_mem('rbp',0,3);fatal('87')
    cmp_mem('rbp',8,4);fatal('87')
    cmp_mem('rbp',16,0);fatal('84')
    h('4983fa11');br('84','ipc_send')
    h('4983fa12');br('84','ipc_recv')
    go('ipc_revoke')
    L('ipc_send')
    h('f6c101');br('84','ipc_denied')
    cmp_mem('rbp',8,4);br('84','ipc_again')
    h('488b4510 4883f8ff');br('84','ipc_invalid')
    h('488b7d00 48037d08 83e703 48c1e705 488d7c3d40')
    # A free slot must be completely clear before mutation.
    for off in (0,8,16,24):h('48837f'+f'{off:02x}'+'00');fatal()
    h('4c8927 498b5668 48895708 48894710 498b4d00 48894f18')
    for off in (8,16,24):h('48ff45'+f'{off:02x}')
    h('31c0');go('ipc_finish')

    L('ipc_recv')
    h('f6c102');br('84','ipc_denied')
    cmp_mem('rbp',8,0);br('84','ipc_again')
    h('488b7d00 48c1e705 488d7c3d40')
    h('488b4718 493b4500');fatal()
    h('488b07 4883f80a');fatal('83')
    h('488b4f10 4885c9');fatal('84')
    h('488b5708 49895668 49894670 49894e78')
    h('31c0')
    for off in (0,8,16,24):h('488947'+f'{off:02x}')
    h('48ff4500 4883650003 48ff4d08 48ff4520');go('ipc_finish')

    L('ipc_revoke')
    h('f6c104');br('84','ipc_denied')
    h('498b4e68 4883f90a');br('83','ipc_invalid')
    h('4c39e1');br('84','ipc_invalid')
    h('498b54cd08 4885d2');br('84','ipc_denied')
    h('498b4500 baffffffff 4839d0');br('83','ipc_invalid')
    h('49c744cd0800000000 48ffc0 49894500 49894058')
    h('488b4508 48014528 48c7450000000000 48c7450800000000')
    h('488d7d40 31c0 b910000000 f348ab');go('ipc_finish')

    for label,value in (('ipc_invalid',-22),('ipc_denied',-13),('ipc_stale',-116),('ipc_again',-11)):
        L(label);h('48c7c0'+d(value));go('ipc_finish')
    L('ipc_finish')
    h('49894650 49894030')
    for src,dst in ((0x68,0x38),(0x70,0x40),(0x78,0x48)):
        h('498b4e'+f'{src:02x}'+' 498948'+f'{dst:02x}')
    h('49ff87'+d(CTL+8)+' 415d 415c 5d c3')
    L('ipc_overflow')
    h('48c7421001000000 48c7c0e4ffffff 49894650 415d 415c 5d c3')
    L('ipc_fatal');go('panic')
    L('ipc_verify')
    # Native ready gate: exact final rights, epochs, FIFO counters, fully
    # empty queue slots, zero padding and ordered bounded audit ordinals.
    def invalid_if(cc='85'):br(cc,'ipc_verify_bad')
    h('498d97'+d(CTL)+' 48b8'+MAGIC.hex()+' 483902');invalid_if()
    h('488b4208 4885c0');invalid_if('84')
    h('483d80000000');invalid_if('87')
    h('48837a1000');invalid_if()
    for offset,values in ((POLICY,(2,6,0)),(POLICY+0x80,(1,2,1)),
                          (QUEUE,(0,0,5,4,2,2)),(QUEUE+0x100,(2,0,3,2,2,0))):
        size=0x80 if offset<QUEUE else 0x100
        for i in range(size//8):
            val=values[i] if i<len(values) else 0
            h('4983bf'+d(offset+8*i)+f'{val:02x}');invalid_if()
    # Exact zeros outside the two bounded records and control header.
    h('31c0 fc')
    for off,size in ((CTL+24,4096-24),(POLICY+0x100,4096-0x100),(QUEUE+0x200,4096-0x200)):
        h('498dbf'+d(off)+' b9'+d(size//8)+' f348af');invalid_if()
    h('498b8f'+d(CTL+8)+' 498dbf'+d(AUDIT)+' ba01000000')
    L('ipc_verify_audit_loop')
    h('483917');invalid_if()
    h('4883c760 48ffc2 48ffc9');br('85','ipc_verify_audit_loop')
    # Every audit byte following the committed prefix must still be zero.
    h('498d87'+d(AUDIT+0x3000)+' 4829f8 4889c1 48c1e903 31c0')
    h('4885c9');br('84','ipc_verify_pass')
    h('f348af');invalid_if()
    L('ipc_verify_pass');h('31c0 c3')
    L('ipc_verify_bad');h('48c7c0eaffffff c3')
