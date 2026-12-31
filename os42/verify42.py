"""Read back the new PE in guest before a successful preview or any write."""
from abi42 import *
def emit(a):
    h,L,j=a.h,a.l,a.r
    def bad(cc='85'):j('0f'+cc,'db_link_bad')
    L('db_verify')
    # Firmware has relocated only the image base in the live header.
    h('4c89f6 4c89ef b916000000 f348a7');bad()
    h('4c3936');bad()
    h('48813f00004000');bad()
    h('4883c608 4883c708 b969000000 f348a7');bad()
    # Independently check logical sizes, RO bytes, link anchor, DIR64 fixup.
    h('418b4c2410 498db40e00100000 498dbc0d00040000 418b4c2414 f3a6');bad()
    h('418b85ec010000 8d8800040000 394d14');bad()
    h('498d7c0500 418b85e4010000 398700020000');bad()
    h('0500004000 48394760');bad()
    h('48b80c00000060a00000 48398704020000');bad()
    h('418b442420 498d3c03 803fb8');bad()
    h('8b4504 394701');bad()
    # Decode each resolved signed displacement. Independently translate both
    # ends using absolute page comparison instead of linker-relative offsets.
    h('418b5c2428 4c01f3 418b4c241c')
    L('db_decode')
    h('8b03 8b5304 f6451801');j('0f84','db_target')
    for reg,flip in [('89c6','35'),('89d6','81f2')]:
        # Compare exactly the two member pages, even on an unaligned pair.
        h(reg+'81e600f0ffff 418b7c2418 39fe')
        yes='db_move_'+flip;done='db_done_'+flip
        j('0f84',yes);h('81c700100000 39fe');j('0f85',done)
        L(yes);h(flip+'00100000')
        L(done)
    L('db_target')
    h('49633403 488d440604 4839d0');bad()
    h('4883c308 ffc9');j('0f85','db_decode')
    h('31c0 c3')
