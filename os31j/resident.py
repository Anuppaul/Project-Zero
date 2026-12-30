"""R31-I resident record loop derived from R31-B literal native routines.
Console lifecycle is now handled by a checked device driver.
"""
import struct

def emit(a, memory_hook, ready):
    h, L, rel = a.h, a.l, a.r
    def fail(cc='85'):
        rel('0f'+cc,'panic')

    # Never return past this point. Switch from the firmware stack to the
    # image-owned, page-aligned 64 KiB stack. R15 owns the handoff record.
    L('resident')
    h('fa fc 498da700200200 31ed 4989a788000000 9c58 49898790000000')
    h('0f20d8 49898798000000')
    h('31c0 49894710 49894718 49894750 49c747580c000000')
    h('4531e4 4531f6 49c7878000000001000000')
    # PZMEM001 on the final firmware snapshot, using only private stack.
    h('498b7f20 498b7728 498b5738 498d8fc0000000 41b840000000 458b4f40')
    rel('e8','memory')
    h('4885c0'); fail()
    h('418b87cc000000 413b4744'); fail()
    if memory_hook is not None:
        rel('e8',memory_hook)
        h('4885c0'); fail()
    # Workspace: queue at +0, request +0x420, take +0x450, response +0x470.
    h('498d9f00100100 4889df 31c0 b900020000 f348ab')
    h('48b8505a4f5351303031 488903 c7430820000000 48c7431001000000')
    h('48c7832804000001000000 48c7833004000001000000')
    h('48b8'); a.raw.extend(b'PZACK002'); h('48898370040000')
    # COM1 and keyboard initialized by the trusted device session.
    rel('488d35','message')
    h('41b8'); a.raw.extend(struct.pack('<I',len(ready)))
    rel('e8','tx')
    h('49c7878000000002000000')
    # VM diagnostics only: record, former system table, entry address.
    h('48b8'); a.raw.extend(b'PZLIVE02'); rel('e8','trace')
    h('4c89f8'); rel('e8','trace')
    h('4c89e8'); rel('e8','trace')
    h('4531ed'); rel('488d05','entry'); rel('e8','trace')
    L('poll')
    h('49ff87a0000000 f390')
    rel('e8','svc_step'); h('4885c0'); fail()
    rel('e8','console_poll'); h('4885c0'); fail()
    # Deliver one typed event to the native mailbox per turn.
    rel('e8','console_take'); h('4885c0'); rel('0f85','console_non_event')
    rel('e8','gui_input'); h('4885c0'); fail(); rel('e9','console_empty_ok')
    L('console_non_event')
    h('4883f8f5'); fail()
    L('console_empty_ok')
    h('66bafd03 ec a81e')  # only bits 1..4
    fail()
    h('a801'); rel('0f84','poll')
    h('66baf803 ec 440fb6e0')  # r12d = incoming byte
    rel('e8','console_rx'); h('4885c0'); fail()
    # Nonzero byte submits as subject 1. Byte zero exercises subject 2,
    # which lacks signal permission. Check denial before returning an ack.
    h('b801000000 4585e4'); rel('0f85','submit')
    h('ffc0')
    L('submit')
    h('48898320040000 4c89a338040000')
    h('498b87a8000000 48898340040000')
    rel('488d3d','grants')
    h('be60000000 4889da b920040000 4c8d8320040000 41b930000000')
    rel('e8','dispatch')
    h('4585e4'); rel('0f85','take')
    h('4883f8f3'); fail()
    h('49ff87b8000000'); rel('e9','reply')
    L('take')
    h('4885c0'); fail()
    h('4889df be20040000 ba02000000 498b8fa8000000 4531c0 4c8d8b50040000')
    rel('e8','queue')
    h('4885c0'); fail()
    h('4c39a350040000'); fail()
    h('498b87a8000000 48398358040000'); fail()
    h('4883bb6004000000'); fail()
    h('48ffc0 48398368040000'); fail()
    h('498987a8000000 498b97b0000000 4c31e2 48c1c207 4801c2 498997b0000000')
    L('reply')
    h('837b0c00'); fail()
    h('498b87a8000000 48898380040000 48ffc0 48394310'); fail()
    h('4c89a378040000 498b87b0000000 48898388040000')
    h('488db370040000 41b820000000')
    rel('e8','tx')
    rel('e9','poll')
    L('tx')
    rel('e8','console_tx');h('4885c0');fail()
    h('c3')
    L('panic')
    h('48b8'); a.q(0x8000000000000015); h('49894748')
    L('fail_stop')
    h('fa 49c78780000000ffffffff 48b8'); a.raw.extend(b'PZFAIL02')
    rel('e8','trace')
    h('498b4748'); rel('e8','trace')
    h('498b4768'); rel('e8','trace')
    h('4c89f8'); rel('e8','trace')
    L('halt'); h('f4'); rel('e9','halt')
    L('trace')
    h('b908000000')
    L('byte')
    h('e6e9 48c1e808 ffc9'); rel('0f85','byte')
    h('c3')
