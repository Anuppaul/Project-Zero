"""R31-D x86-64 hardware PIC/PIT timer, literal machine-code bytes.

The host Python only places bytes and rel32 fixups. These entrypoints run at
CPL0 after the caller has installed vectors 0x20..0x2f in a private IDT.
"""
import struct

BASE=0x134100
MAGIC=b'PZTMR001'
DIVISOR=11932
PIT_HZ=1193182
NS_QUOTIENT=10000150
NS_REMAINDER=1022700
TICKS=0x08
CYCLES=0x10
NANOSECONDS=0x18
REMAINDER=0x20
IRQ0_COUNT=0x28
UNEXPECTED=0x30
SPURIOUS7=0x38
SPURIOUS15=0x40
MASTER_EOI=0x48
SLAVE_EOI=0x50
APIC_ORIGINAL=0x58
APIC_AFTER=0x60
FLAGS=0x68
PROBE_START=0x70
PROBE_FINAL=0x78
UNEXPECTED_MASK=0x80

def emit(a,irq0_hook=None):
    h,L,j=a.h,a.l,a.r
    def d(x):return struct.pack('<I',x).hex()
    def bad(label='timer_init_bad',cc='85'):j('0f'+cc,label)
    def diag_rdi():
        j('488d3d','report')
        h('488dbf'+d(BASE))
    def out8(port,val,wait=False):
        h('b0'+f'{val:02x}'+'e6'+f'{port:02x}')
        if wait:h('e680')
    def mask_all():
        h('b0ff e621 e6a1')
    def inc_checked(off):
        h('488387'+d(off)+'01')
        bad('irq_fatal','82')
    def add_checked(off,value):
        h('488187'+d(off)+d(value))
        bad('irq_fatal','82')
    def test_flag(bits):
        h('48f787'+d(FLAGS)+d(bits))
    def or_flag(bits):
        h('48818f'+d(FLAGS)+d(bits))
    def assert_field_zero(off,label):
        h('4883bf'+d(off)+'00')
        bad(label)
    # Init is one-shot, leaves local interrupts disabled. Save CPUID/MSR
    # scratch GPRs; no GPR aside from RAX is returned modified.
    L('timer_init')
    h('53 51 52 57 fa')
    diag_rdi()
    h('48833f00');bad()
    h('31c0 31c9')
    L('timer_zero')
    h('488904cf ffc1 83f920')
    j('0f82','timer_zero')
    h('48b8'+MAGIC.hex()+' 488907')
    mask_all()
    # CPUID feature detection before touching MSRs. Reject x2APIC enable.
    h('31c0 0fa2 83f801');bad(cc='82')
    h('b801000000 0fa2 f7c200020000')
    j('0f84','timer_pic')
    h('f7c220000000');bad(cc='84')
    h('b91b000000 0f32')
    h('8987'+d(APIC_ORIGINAL)+' 8997'+d(APIC_ORIGINAL+4))
    h('a900040000');bad()
    h('a900080000')
    j('0f84','timer_apic_readback')
    h('25fff7ffff 0f30')
    L('timer_apic_readback')
    h('b91b000000 0f32')
    h('8987'+d(APIC_AFTER)+' 8997'+d(APIC_AFTER+4))
    h('a9000c0000');bad()
    or_flag(2)
    # ICW1..4 in 8086 mode, cascaded master-slave; use I/O wait
    # between writes to PIC programming ports. Never unmask other IRQs.
    L('timer_pic')
    for p,v in ((0x20,0x11),(0xa0,0x11),(0x21,0x20),(0xa1,0x28),
                (0x21,0x04),(0xa1,0x02),(0x21,0x01),(0xa1,0x01),
                (0x21,0xff),(0xa1,0xff)):
        out8(p,v,True)
    # PIT channel 0, lobyte/hibyte, rate generator (mode 2), binary.
    out8(0x43,0x34,True)
    out8(0x40,DIVISOR&255,True)
    out8(0x40,DIVISOR>>8,True)
    out8(0x21,0xfe,True)
    or_flag(1)
    h('31c0 5f 5a 59 5b c3')
    L('timer_init_bad')
    mask_all()
    h('48c7c0eaffffff 5f 5a 59 5b c3')

    # Probe exactly eight delivered IRQ0s from current tick count, excluding
    # unplanned concurrent IRQs. STI;HLT is architecturally paired. CLI
    # before comparing prevents additional IRQ0 from racing the checks.
    L('timer_probe')
    h('51 52 57 fa')
    diag_rdi()
    h('48b8'+MAGIC.hex()+' 483907');bad('timer_probe_bad')
    test_flag(1);bad('timer_probe_bad','84')
    test_flag(12);bad('timer_probe_bad')
    h('488b87'+d(TICKS)+' 488987'+d(PROBE_START)+' 4883c008')
    bad('timer_probe_bad','82')
    h('4889c1')
    L('timer_probe_wait')
    h('fb f4 fa 488b87'+d(TICKS)+' 4839c8')
    j('0f82','timer_probe_wait')
    bad('timer_probe_bad')
    h('488987'+d(PROBE_FINAL))
    h('483987'+d(IRQ0_COUNT));bad('timer_probe_bad')
    h('483987'+d(MASTER_EOI));bad('timer_probe_bad')
    for off in (UNEXPECTED,SPURIOUS7,SPURIOUS15,SLAVE_EOI,UNEXPECTED_MASK):
        assert_field_zero(off,'timer_probe_bad')
    # Independently compute exact rational from measured cycles, not ns
    # increments: cycles=ticks*11932; ns/rem=cycles*1e9/1193182.
    h('b9'+d(DIVISOR)+' 48f7e1 4885d2')
    bad('timer_probe_bad')
    h('483987'+d(CYCLES));bad('timer_probe_bad')
    h('b9'+d(1_000_000_000)+' 48f7e1 b9'+d(PIT_HZ)+' 4839ca')
    bad('timer_probe_bad','83')
    h('48f7f1 483987'+d(NANOSECONDS));bad('timer_probe_bad')
    h('483997'+d(REMAINDER));bad('timer_probe_bad')
    or_flag(4)
    h('31c0 5f 5a 59 fb c3')
    L('timer_probe_bad')
    h('48c7c0eaffffff 5f 5a 59 c3')

    # Scalar aligned qword read, single-core; no IF or flag changes.
    L('timer_read')
    L('timer_read_ns')
    j('488d05','report')
    h('488b80'+d(BASE+NANOSECONDS)+' c3')
    L('timer_read_ticks')
    j('488d05','report')
    h('488b80'+d(BASE+TICKS)+' c3')
    # Explicit terminal disable (no resume in v1). Preserves all GPRs
    # except result RAX; IF remains clear.
    L('timer_disable')
    h('fa 57')
    diag_rdi()
    or_flag(8)
    mask_all()
    h('31c0 5f c3')

    # Hardware external interrupt entry, no error code. Private interrupt
    # gates clear IF; these handlers never STI or change interrupted flags.
    for irq in range(16):
        L('irq_'+str(irq))
        h('50 51 52 57 b9'+d(irq))
        j('e9','irq_common')
    L('irq_common')
    diag_rdi()
    h('48b8'+MAGIC.hex()+' 483907');bad('irq_fatal')
    test_flag(1);bad('irq_fatal','84')
    test_flag(8);bad('irq_fatal')
    h('85c9');j('0f84','irq_timer')
    h('83f907');j('0f84','irq_test7')
    h('83f90f');j('0f84','irq_test15')
    j('e9','irq_unexpected')

    L('irq_timer')
    inc_checked(TICKS)
    inc_checked(IRQ0_COUNT)
    add_checked(CYCLES,DIVISOR)
    add_checked(NANOSECONDS,NS_QUOTIENT)
    add_checked(REMAINDER,NS_REMAINDER)
    h('4881bf'+d(REMAINDER)+d(PIT_HZ))
    j('0f82','irq_timer_eoi' if irq0_hook else 'irq_master_eoi')
    h('4881af'+d(REMAINDER)+d(PIT_HZ))
    inc_checked(NANOSECONDS)
    j('e9','irq_timer_eoi' if irq0_hook else 'irq_master_eoi')
    if irq0_hook:
        L('irq_timer_eoi');h('b020 e620');inc_checked(MASTER_EOI)
        h('5f 5a 59 58');j('e9',irq0_hook)

    # Spurious IRQ7: absent ISR bit 7 => no EOI. Spurious IRQ15:
    # absent slave ISR bit 7 => EOI master only for cascade.
    # Restore OCW3 to IRR reads after probing the ISR.
    L('irq_test7')
    h('b00b e620 e420 88c2 b00a e620 f6c280')
    j('0f85','irq_unexpected')
    inc_checked(SPURIOUS7)
    j('e9','irq_exit')
    L('irq_test15')
    h('b00b e6a0 e4a0 88c2 b00a e6a0 f6c280')
    j('0f85','irq_unexpected')
    inc_checked(SPURIOUS15)
    j('e9','irq_master_eoi')

    # Real unexpected line: record it, mask exact IRQ and ACK hardware.
    # Bounded v1 has no device-specific ISR; line remains masked.
    L('irq_unexpected')
    inc_checked(UNEXPECTED)
    h('480fab8f'+d(UNEXPECTED_MASK)+' 83f908')
    j('0f83','irq_unexpected_slave')
    h('e421 b201 d2e2 08d0 e621')
    j('e9','irq_master_eoi')
    L('irq_unexpected_slave')
    h('83e908 e4a1 b201 d2e2 08d0 e6a1 b020 e6a0')
    inc_checked(SLAVE_EOI)
    L('irq_master_eoi')
    h('b020 e620')
    inc_checked(MASTER_EOI)
    L('irq_exit')
    h('5f 5a 59 58 48cf')

    # Overflow or impossible state: mask both PICs and stop with IF clear.
    # No resumable partial counter publication is claimed for fatal events.
    L('irq_fatal')
    or_flag(0x80)
    mask_all()
    h('fa')
    L('irq_fatal_halt')
    h('f4')
    j('e9','irq_fatal_halt')
