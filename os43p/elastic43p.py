"""Native high-water accounting over every live run in the authenticated directory."""
from native43j import d,ENT,END,QUOTA
from runs43p import MORE,MAX
from layout43p import PAGES

def resize(a,maximum):
    h,L,r=a.h,a.l,a.r
    def br(cc,k='j_bad'):r('0f'+cc,k)
    # EDX accumulates the maximum exclusive end. ESI points to a
    # vector of little-endian (start, count) pairs for extension rows.
    h('ba10000000 498d9f'+d(ENT))
    L('o_cap_row');h('833b00');br('84','o_cap_next')
    h('833b03');br('84','o_cap_runs')
    h('8b437c 85c0 0f44430c 034304');br('82')
    h('39c2 0f42d0');r('e9','o_cap_next')
    L('o_cap_runs')
    h('8b4b08 ffc9 83f90c');br('87')
    h('ffc1 488d7318')
    L('o_cap_pair');h('8b06 034604');br('82')
    h('39c2 0f42d0 4883c608 ffc9');br('85','o_cap_pair')
    L('o_cap_next');h('4881c380000000 498d87'+d(END)+'4839c3');br('82','o_cap_row')
    h('498db7'+d(MORE)+'b9'+d(MAX))
    L('o_cap_inline');h('833e00');br('84','o_cap_skip')
    h('8b4604 034608');br('82')
    h('39c2 0f42d0')
    L('o_cap_skip');h('4883c60c ffc9');br('85','o_cap_inline')
    h('413b97'+d(PAGES));br('87')
    h('b810000000')
    L('o_cap_double');h('39d0');br('83','o_cap_done')
    h('01c0');r('e9','o_cap_double')
    L('o_cap_done')
    h('418b8f'+d(PAGES)+'39c8 0f47c1 418987'+d(QUOTA))
