"""Native bounded epoch admission predicate for authenticated, independently
obtained values. Not yet wired into release manager; no TPM emulation.
RCX signed epoch, RDX independently authenticated counter (epoch-relative),
R8D operation (0 admit existing, 1 admit next transition).
Return 0 success, -13 denial. Epochs are strictly limited to 1..3.
"""
def emit(a):
    h,L,r=a.h,a.l,a.r
    def reject(cc):r('0f'+cc,'anchor_denied')
    L('anchor_gate')
    h('4883f901');reject('82')
    h('4883f903');reject('87')
    h('4883fa03');reject('87')
    h('4183f801');reject('87')
    h('4585c0');r('0f85','anchor_transition')
    h('4839d1');reject('85')
    h('31c0 c3')
    L('anchor_transition')
    # Never accept virgin zero as a transition; provisioning is separate.
    h('4885d2');reject('84')
    h('4883fa03');reject('83')
    h('48ffc2 4839d1');reject('85')
    h('31c0 c3')
    L('anchor_denied');h('48c7c0f3ffffff c3')
