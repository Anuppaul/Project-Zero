"""Incremental HTTP/1.1 receive state. RSI and ECX point to one authenticated fragment."""
from layout44ae3 import *

def framing(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n='stream_bad'):j('0f'+c,n)
    def go(n):j('e9',n)
    def setv(off,v):h('c785'+d(off)+d(v))
    def phase(n):setv(FRAME,n);go('fragment')
    L('collect');h('4989e4 89c9 48018d'+d(TOTAL));br('82')
    L('fragment');h('85c9');br('84','stream_good')
    h('8b85'+d(FRAME))
    for i,n in enumerate(('headers_in','bounded','digit_in','size_lf','bounded','part_cr','part_lf','end_cr','end_lf')):
        h('83f8%02x'%i);br('84',n)
    go('stream_bad')
    L('headers_in')
    h('8b95'+d(USED)+'81fa00800000');br('83')
    # The raw main source has already been composed when a job runs.
    # Each active window can receive an API reply during another repaint.
    h('488dbd'+d(HTTP)+'83bd'+d(KIND)+'04');br('85','header_dst_q')
    h('488dbd'+d(API_BODY)+'440fb695'+d(LANE)+'4569d200000600 4c01d7')
    L('header_dst_q');h('ac ffc9 880417 ffc2 8995'+d(USED)+'83fa04');br('82','fragment')
    h('817c17fc0d0a0d0a');br('85','fragment')
    h('8995'+d(HEADLEN)+'56 51');j('e8','parse_headers')
    h('59 5e');go('fragment')
    L('digit_in');h('0fb606 48ffc6 ffc9 3c0d');br('84','line_over')
    h('83e830 83f809');br('86','add_hex')
    h('83c820 83e831 83f805');br('87')
    h('83c00a')
    L('add_hex');h('ff85'+d(DIGITS)+'83bd'+d(DIGITS)+'10');br('87')
    h('48c1a5'+d(LEFT)+'04 480185'+d(LEFT));go('fragment')
    L('line_over');h('83bd'+d(DIGITS)+'00');br('84')
    phase(3)
    L('size_lf');h('ac ffc9 3c0a');br('85')
    h('4883bd'+d(LEFT)+'00');br('84','empty_chunk')
    phase(4)
    L('empty_chunk');phase(7)
    L('bounded')
    # Consume min(available, remaining). Copy at most the available document
    # memory, but authenticate, count and check framing through close_notify.
    h('488b95'+d(LEFT)+'4839ca 480f47d1 482995'+d(LEFT)+'480195'+d(DECODED));br('82')
    h('29d1 51 4989f0 4901d0 8b85'+d(USED)+'488dbc05'+d(HTTP))
    h('b9'+d(BUDGET)+'83bd'+d(KIND)+'00');br('84','retained_limit')
    # Do not reuse the current layout buffer during a pending GET.
    # Independent windows allow full 32 KiB headers plus the body budget.
    h('b9'+d(MAXSUB)+'83bd'+d(KIND)+'04');br('85','retained_limit')
    h('488dbc05'+d(API_BODY)+'440fb695'+d(LANE)+'4569d200000600 4c01d7 8b8d'+d(HEADLEN)+'81c1'+d(BODY_MAX))
    L('retained_limit');h('29c1 39d1');br('82','clipped')
    h('89d1');go('retain')
    L('clipped');setv(CLIPPED,1)
    L('retain');h('018d'+d(USED)+'f3a4 4c89c6 59 4883bd'+d(LEFT)+'00');br('85','fragment')
    h('83bd'+d(FRAME)+'01');br('84','finish_stream')
    phase(5)
    for n,b,next_ in [('part_cr',13,6),('part_lf',10,2),('end_cr',13,8),('end_lf',10,9)]:
        L(n);h('ac ffc9 3c%02x'%b);br('85')
        if next_==2:setv(DIGITS,0)
        phase(next_)
    L('finish_stream');phase(9)
    L('stream_good');h('31c0 c3')
    L('stream_bad');h('4c89e4 6aff58 c3')
