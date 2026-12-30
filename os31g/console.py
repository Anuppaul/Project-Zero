"""R31-G native bounded COM1/PS2 console; literal x86-64 bytes only."""
import struct
DIAG=0x199000
EVENTS=0x19a000
CAPACITY=256
MAGIC=b'PZCON001'
FLAGS=8
RX=16
TX=24
LSR=32
LAST_RX=40
UART_ERRORS=48
STATUS=56
RAW=64
COUNT=72
DROPS=80
PS2_ERRORS=88
PREFIX=96
CONFIG=104
ACKS=112
OVERFLOW=120
EVENT_SEQ=128
HEAD=136
TAIL=144
RING_DROPS=152
EMPTY=160
DELIVERED=168
MAILBOX=176
RING=0x200

def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(x):return struct.pack('<I',x&0xffffffff).hex()
    def call(name):j('e8',name)
    def bad(cc='85',name='console_init_bad'):j('0f'+cc,name)
    def diag():h('498d9f'+d(DIAG))
    def store(off):h(('488943'+f'{off:02x}') if off<128 else ('488983'+d(off)))
    def inc(off):h(('48ff43'+f'{off:02x}') if off<128 else ('48ff83'+d(off)))
    def setq(off,value):h(('48c743'+f'{off:02x}') if off<128 else ('48c783'+d(off)));h(d(value))
    def orq(off,value):h('48834b'+f'{off:02x}{value:02x}')
    def cmpq(off,value):h('48837b'+f'{off:02x}{value:02x}')
    def out(port,val):
        h('66ba'+struct.pack('<H',port).hex()+' b0'+f'{val:02x}'+' ee')
    def inp(port):
        h('66ba'+struct.pack('<H',port).hex()+' ec')
    def expect(val,name='console_uart_bad'):
        h('3c'+f'{val:02x}');bad(name=name)
    def action(label,byte):
        h('b0'+f'{byte:02x}');call(label);h('4885c0');bad()

    L('console_init')
    h('53 51 52 56 57 4150 4151 fc')
    diag()
    h('4889df 31c0 b900060000 f348ab')
    h('48b8'+MAGIC.hex()+' 488903')
    # Real scratch-register presence test, restore original byte.
    inp(0x3ff);h('440fb6c0')
    h('b055 ee ec');expect(0x55,'console_scratch_bad')
    h('b0aa ee ec');expect(0xaa,'console_scratch_bad')
    h('4489c0 ee ec 4438c0');bad(name='console_scratch_bad')
    orq(FLAGS,1)
    # Interrupts disabled, divisor=1, 115200 8N1, FIFO, DTR and RTS.
    out(0x3fb,3);out(0x3f9,0);out(0x3fb,0x83)
    out(0x3f8,1);out(0x3f9,0)
    inp(0x3f8);expect(1);inp(0x3f9);expect(0)
    out(0x3fb,3);inp(0x3fb);expect(3);inp(0x3f9);expect(0)
    out(0x3fa,7);inp(0x3fa);h('24c0');expect(0xc0)
    out(0x3fc,3);inp(0x3fc);expect(3)
    inp(0x3fd);h('0fb6c0');store(LSR)
    h('a81e');bad(name='console_uart_bad')
    orq(FLAGS,2)
    # Disable both ports, flush at most 32 stale output bytes.
    action('console_cmd',0xad);action('console_cmd',0xa7)
    h('b920000000')
    L('console_flush')
    inp(0x64);h('0fb6c0');store(STATUS)
    h('a801');j('0f84','console_flush_done')
    inp(0x60);h('ffc9');j('0f85','console_flush')
    inp(0x64);h('0fb6c0');store(STATUS)
    h('a801');bad(name='console_ps2_bad')
    L('console_flush_done')
    action('console_cmd',0x20);call('console_owait')
    h('4885c0');bad('88')
    # Preserve system/lock flags, no IRQs, keyboard enabled, AUX
    # disabled, set2-to-set1 translation enabled.
    h('83e00c 83c860 89c6')
    action('console_cmd',0x60);h('89f0');call('console_data')
    h('4885c0');bad()
    action('console_cmd',0xae)
    action('console_cmd',0x20);call('console_owait')
    h('39f0');bad(name='console_ps2_bad')
    store(CONFIG);orq(FLAGS,4)
    for byte in (0xf5,0xf0,2,0xf4):
        action('console_kbd_cmd',byte)
    orq(FLAGS,8)
    h('31c0');j('e9','console_init_done')
    L('console_scratch_bad');h('4489c0 ee')
    L('console_uart_bad');inc(UART_ERRORS);j('e9','console_init_bad')
    L('console_ps2_bad');inc(PS2_ERRORS)
    L('console_init_bad');h('48c7c0fbffffff')
    L('console_init_done');h('4159 4158 5f 5e 5a 59 5b c3')

    # Internal bounded waits: RBX=control. IWAIT gives 0/-5; OWAIT gives
    # actual output byte or -5. No pointer or unbounded polling.
    L('console_iwait')
    h('b900000100')
    L('console_iwait_loop')
    inp(0x64);h('0fb6c0');store(STATUS)
    h('a802');j('0f84','console_iwait_ok')
    h('f390 ffc9');j('0f85','console_iwait_loop')
    j('e9','console_wait_bad')
    L('console_iwait_ok');h('31c0 c3')
    L('console_owait')
    h('b900000100')
    L('console_owait_loop')
    inp(0x64);h('0fb6c0');store(STATUS)
    h('a801');j('0f85','console_owait_ready')
    h('f390 ffc9');j('0f85','console_owait_loop')
    j('e9','console_wait_bad')
    L('console_owait_ready')
    h('a8e0');bad(name='console_wait_bad')
    inp(0x60);h('0fb6c0 c3')
    L('console_wait_bad');inc(PS2_ERRORS);h('48c7c0fbffffff c3')
    for name,port in (('console_cmd',0x64),('console_data',0x60)):
        L(name);h('50');call('console_iwait')
        h('4885c0');j('0f85',name+'_bad')
        h('58 66ba'+struct.pack('<H',port).hex()+' ee 31c0 c3')
        L(name+'_bad');h('4883c408 c3')
    L('console_kbd_cmd')
    h('440fb6c0 41b903000000')
    L('console_kbd_retry')
    h('4489c0');call('console_data');h('4885c0');bad(name='console_kbd_done')
    call('console_owait')
    h('4885c0');bad('88','console_kbd_done')
    h('3cfa');j('0f84','console_kbd_ack')
    h('3cfe');bad(name='console_wait_bad')
    h('41ffc9');j('0f85','console_kbd_retry')
    j('e9','console_wait_bad')
    L('console_kbd_ack');inc(ACKS);h('31c0')
    L('console_kbd_done');h('c3')

    # Native transmit: RSI trusted data, R8d length <= 65536. Preserve
    # inputs and all GPRs other than result RAX. Bounded THRE wait per byte.
    L('console_tx')
    h('53 51 52 57 4151');diag()
    cmpq(FLAGS,15);bad(name='console_tx_bad')
    h('4181f800000100');bad('87','console_tx_bad')
    h('4585c0');j('0f84','console_tx_ok')
    h('4885f6');bad('84','console_tx_bad')
    h('4889f7 4589c1')
    L('console_tx_byte')
    h('b900001000')
    L('console_tx_wait')
    inp(0x3fd);h('0fb6c0');store(LSR)
    h('a81e');bad(name='console_tx_bad')
    h('a820');j('0f85','console_tx_ready')
    h('f390 ffc9');j('0f85','console_tx_wait')
    j('e9','console_tx_bad')
    L('console_tx_ready')
    h('66baf803 8a07 ee 48ffc7');inc(TX)
    h('41ffc9');j('0f85','console_tx_byte')
    L('console_tx_ok');h('31c0');j('e9','console_tx_done')
    L('console_tx_bad');inc(UART_ERRORS);h('48c7c0fbffffff')
    L('console_tx_done');h('4159 5f 5a 59 5b c3')

    # RX accounting is invoked immediately after the resident read from
    # COM1. R12d contains actual accepted byte, not an external pointer.
    L('console_rx')
    h('53 52');diag()
    cmpq(FLAGS,15);bad(name='console_rx_bad')
    h('4181fcff000000');bad('87','console_rx_bad')
    h('4489e0');store(LAST_RX)
    inp(0x3fd);h('0fb6c0');store(LSR)
    h('a81e');bad(name='console_rx_bad')
    inc(RX);h('31c0');j('e9','console_rx_done')
    L('console_rx_bad');inc(UART_ERRORS);h('48c7c0fbffffff')
    L('console_rx_done');h('5a 5b c3')

    # Poll at most 8 output bytes per invocation. Raw set1 decoding:
    # ordinary/E0 make/break; complete E1 Pause sequence is one make.
    L('console_poll')
    h('53 51 52 57 4150 4151 4152 4153');diag()
    cmpq(FLAGS,15);bad(name='console_poll_bad')
    h('41b808000000')
    L('console_poll_byte')
    inp(0x64);h('0fb6c0');store(STATUS)
    h('a801');j('0f84','console_poll_ok')
    h('4189c1')
    inp(0x60);h('0fb6c0')
    h('41f6c120');bad(name='console_key_invalid')  # AUX, not keyboard
    inc(RAW)
    h('41f6c1c0');bad(name='console_key_invalid')  # parity/timeout
    cmpq(PREFIX,2);j('0f83','console_key_e1')
    h('3ce0');j('0f84','console_key_e0_start')
    h('3ce1');j('0f84','console_key_e1_start')
    for value in (0,0xff,0xfa,0xfe):
        h('3c'+f'{value:02x}');j('0f84','console_key_invalid')
    h('89c2 83e27f b901000000 a880')
    j('0f84','console_key_edge')
    h('b902000000')
    L('console_key_edge')
    cmpq(PREFIX,1);j('0f85','console_key_emit')
    h('81ca00010000 83c904')
    setq(PREFIX,0);j('e9','console_key_emit')
    L('console_key_e0_start')
    cmpq(PREFIX,0);bad(name='console_key_invalid')
    setq(PREFIX,1);j('e9','console_poll_next')
    L('console_key_e1_start')
    cmpq(PREFIX,0);bad(name='console_key_invalid')
    setq(PREFIX,2);j('e9','console_poll_next')
    L('console_key_e1')
    for state,value in ((2,0x1d),(3,0x45),(4,0xe1),(5,0x9d),(6,0xc5)):
        next_label='console_e1_stage_'+str(state+1)
        cmpq(PREFIX,state);j('0f85',next_label)
        h('3c'+f'{value:02x}');bad(name='console_key_invalid')
        if state==6:
            setq(PREFIX,0);h('ba45020000 b909000000')
            j('e9','console_key_emit')
        else:
            setq(PREFIX,state+1);j('e9','console_poll_next')
        L(next_label)
    j('e9','console_key_invalid')
    L('console_key_invalid')
    inc(PS2_ERRORS);setq(PREFIX,0);j('e9','console_poll_next')

    # RAX raw, RDX key, RCX flags. Distinct retained audit and live ring.
    # Audit capacity does not limit continued event delivery.
    L('console_key_emit')
    inc(EVENT_SEQ);h('4c8b8b'+d(EVENT_SEQ)+' 4d85c9');bad('84','console_poll_bad')
    h('4c8b5348 4981fa00010000');bad('87','console_poll_bad')
    j('0f84','console_audit_full')
    h('49c1e205 4a8dbc1300100000')
    h('4c890f 48894708 48895710 48894f18');inc(COUNT)
    j('e9','console_enqueue')
    L('console_audit_full')
    inc(DROPS);setq(OVERFLOW,1)
    L('console_enqueue')
    h('4c8b93'+d(TAIL)+' 4c8b9b'+d(HEAD)+' 4d39da')
    bad('82','console_poll_bad')
    h('4d29da 4983fa10');bad('87','console_poll_bad')
    j('0f84','console_ring_full')
    h('4c8b93'+d(TAIL)+' 4183e20f 49c1e205 4a8dbc1300020000')
    h('48833f00');bad(name='console_poll_bad')
    h('4c890f 48894708 48895710 48894f18');inc(TAIL)
    j('e9','console_poll_next')
    L('console_ring_full');inc(RING_DROPS)
    L('console_poll_next')
    h('41ffc8');j('0f85','console_poll_byte')
    L('console_poll_ok');h('31c0');j('e9','console_poll_done')
    L('console_poll_bad');h('48c7c0eaffffff')
    L('console_poll_done');h('415b 415a 4159 4158 5f 5a 59 5b c3')

    # Native trusted consumer. No external pointer: returns a typed record
    # through the fixed mailbox, clears consumed slot. -11 empty leaves
    # mailbox intact, -22 corrupt ring state; all GPRs except RAX preserved.
    L('console_take')
    h('53 51 52 56 57');diag()
    cmpq(FLAGS,15);bad(name='console_take_bad')
    h('488b8b'+d(HEAD)+' 488b93'+d(TAIL)+' 4839ca')
    bad('82','console_take_bad')
    h('4829ca 4883fa10');bad('87','console_take_bad')
    h('4885d2');j('0f84','console_take_empty')
    h('4889cf 83e70f 48c1e705 488db43b00020000')
    # Validate complete typed record before copying or changing cursor.
    h('488b06 4885c0');bad('84','console_take_bad')
    h('483b83'+d(EVENT_SEQ));bad('87','console_take_bad')
    h('48817e08ff000000');bad('87','console_take_bad')
    h('48817e1045020000');bad('87','console_take_bad')
    for flag in (1,2,5,6,9):
        h('48837e18'+f'{flag:02x}');j('0f84','console_take_valid')
    j('e9','console_take_bad')
    L('console_take_valid')
    for off in range(0,32,8):
        h('488b46'+f'{off:02x}');store(MAILBOX+off)
        h('48c746'+f'{off:02x}'+'00000000')
    inc(HEAD);inc(DELIVERED)
    h('31c0');j('e9','console_take_done')
    L('console_take_empty');inc(EMPTY);h('48c7c0f5ffffff');j('e9','console_take_done')
    L('console_take_bad');h('48c7c0eaffffff')
    L('console_take_done');h('5f 5e 5a 59 5b c3')
