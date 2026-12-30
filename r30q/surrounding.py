"""Literal callback transaction. Position independent, followed by the exact ID 288 bytes."""
def append(a, adapter):
    h,L,r=a.h,a.label,a.rel
    def bad(cc): r('0f'+cc,'s_bad')
    def apply(op):
        h('4889e7 be'+op+'000000 31d2 31c9')
        r('e8','adapter')
    # i32 erase(state, signed scalar offset from cursor, scalar count)
    # Staging state at rsp. R12 holds caller state and R13D/R14D hold offset/count.
    L('erase')
    h('53 55 4154 4155 4156 4157 4881ec18080000')
    h('4885ff');bad('84')
    h('488d8714080000 4839f8');bad('82')
    h('8d8600040000 3d00080000');bad('87')
    h('81fa00040000');bad('87')
    h('4989fc 4189f5 4189d6 4889fe 4889e7 b914080000 f3a4')
    # Cancellation on the private copy validates the complete original state.
    apply('02');h('4885c0');bad('88')
    h('8b6c2404 89e8 8b1424 488d7c2414 4489e9')
    r('e8','s_walk');h('89c3 4489f1');r('e8','s_walk')
    h('4189c7 4189d8 4189c1')
    apply('03');h('4885c0');bad('88')
    h('4585f6');r('0f84','s_ok')
    apply('01');h('4885c0');bad('88')
    # Clamp the previous insertion point to the splice, or translate it by
    # the number of removed bytes. Drop any selection after a nonempty edit.
    h('39dd');r('0f86','s_point')
    h('4439fd');r('0f86','s_publish')
    h('4429fd 01dd')
    L('s_point');h('4189e8 4189e9')
    apply('03');h('4885c0');r('0f89','s_publish')
    # A splice can join two clusters. Advance to the next admitted boundary.
    h('ffc5 3b2c24');bad('87');r('e9','s_point')
    L('s_publish')
    # Keep preedit length, caret and bytes in the original. Only publish the
    # committed header and committed text after all validations passed.
    h('4889e6 4c89e7 b90c000000 f3a4 4883c608 4883c708 b900040000 f3a4')
    L('s_ok');h('b801000000');r('e9','s_done')
    L('s_bad');h('31c0')
    L('s_done');h('4881c418080000 415f 415e 415d 415c 5d 5b c3')
    # Starting at byte eax in the validated UTF-8 [rdi, rdi+edx), move ecx
    # signed scalars. A bounds error discards the internal return address.
    L('s_walk');h('85c9');r('0f84','s_ret');r('0f88','s_prev')
    L('s_next');h('39d0');r('0f83','s_oob')
    L('s_forward');h('ffc0 39d0');r('0f83','s_step')
    h('448a1407 4180e2c0 4180fa80');r('0f84','s_forward')
    L('s_step');h('ffc9');r('0f85','s_next')
    L('s_ret');h('c3')
    L('s_prev');h('85c0');r('0f84','s_oob')
    h('ffc8 448a1407 4180e2c0 4180fa80');r('0f84','s_prev')
    h('ffc1');r('0f85','s_prev');h('c3')
    L('s_oob');h('4883c408');r('e9','s_bad')
    while len(a.b)%16:h('00')
    L('adapter');a.b.extend(adapter)
