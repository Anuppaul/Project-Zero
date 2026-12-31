"""Native selector for two *already authenticated* policy-sector epochs.

Microsoft x64 ABI: RCX=A epoch, RDX=B epoch, R8=trusted relative
monotonic counter. Zero epoch represents a verified empty sector; an
invalid sector must be passed as a nonzero out-of-range value.
Return exact selected epoch (1..3), or -13. No implicit provisioning,
counter reads, or storage writes. A staged successor is never selected
until the independently authenticated counter has advanced.
"""

def emit(a):
    h,L,r=a.h,a.l,a.r
    def br(cc,dst):r('0f'+cc,dst)
    L('anchor_select')
    h('4983f801');br('82','as_deny')
    h('4983f803');br('87','as_deny')
    h('4883f901');br('85','as_a3')
    h('4885d2');br('84','as_a1_only')
    h('4883fa02');br('85','as_deny')
    r('e9','as_match')
    L('as_a1_only')
    h('4983f801');br('85','as_deny')
    r('e9','as_accept')
    L('as_a3')
    h('4883f903');br('85','as_deny')
    h('4883fa02');br('85','as_deny')
    L('as_match')
    h('4c39c1');br('84','as_accept')
    h('4c39c2');br('85','as_deny')
    L('as_accept');h('4c89c0 c3')
    L('as_deny');h('48c7c0f3ffffff c3')
