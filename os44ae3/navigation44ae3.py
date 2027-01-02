"""Top-level HTTPS GETs share the buffered redirect scanner."""
from layout44ae3 import *
NAV=FOCUS+0xc00
SHADOW=TEMP_S+0x2000
assert NAV+64<SAVE_ALLOC and SHADOW+512<LONG
def navigation(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n='failed'):j('0f'+c,n)
    # The UI clears NAV once at fetch_next. On retry only PATH changes.
    L('navigate_ac');h('448bad'+d(FORMAT)+'4181fd'+d(200));br('84','miss_ab')
    h('83bd'+d(MODE)+'00');br('85')
    h('4c8da5'+d(NAV)+'41837c241000');br('85')
    h('488d9d'+d(SHADOW)+'488d7b41 488db5'+d(PATH)+'31c9')
    L('old_path_ac');h('ffc1 81f93b010000');br('87')
    h('ac aa 84c0');br('85','old_path_ac')
    h('894b1c');j('e8','hop_ab')
    h('488d7341 8b4b1c ffc9 488dbd'+d(PATH)+'f3a4')
    # Commit the canonical destination through the existing link history.
    h('48ba'+q(previous.U+0x41c)+'c70201000000 6a0158 c3')
    # Only a top-level GET redirect may prepend the literal label www.
    # Rebuild the request from NAME and PATH. No API or POST aliasing.
    L('alias_ad');h('488d85'+d(SHADOW)+'4839d8');br('85','alias_return_ad')
    h('488d85'+d(NAV)+'4c39e0');br('85','alias_return_ad')
    h('488d4605 4839d0');br('87','alias_return_ad')
    h('813e7777772e');br('85','alias_return_ad')
    h('488dbd'+d(NAME)+'31c9')
    L('alias_host_ad');h('488d440e04 4839d0');br('83','alias_return_ad')
    h('8a040f 84c0');br('84','alias_end_ad')
    h('3a440e04');br('85','alias_return_ad')
    h('ffc1 83f93a');br('86','alias_host_ad')
    L('alias_return_ad');h('c3')
    L('alias_end_ad');h('807c0e042f');br('85','alias_return_ad')
    h('56 83c104 f3a4 c60700 5e c3')
