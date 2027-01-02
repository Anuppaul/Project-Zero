"""Direct x86-64 records for block lifetimes and arithmetic string evaluation."""
from layout44af1 import *

def scopes(a,token,eat):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    def br(c,n='failed'):j('0f'+c,n)
    # Stack record with previous link, owner frame, count and six typed cells.
    # Collection is suppressed while DEPTH is nonzero.
    L('enter6');h('ff85'+d(DEPTH)+'83bd'+d(DEPTH)+'08');br('87')
    h('4881eca0000000 31c0 57 488d7c2408 b914000000 f348ab 5f')
    h('ffb5'+d(JS_FRAME)+'ffb5'+d(SCOPE6)+'4889a5'+d(SCOPE6))
    call('js_stmt')
    h('8f85'+d(SCOPE6)+'4881c4a8000000 ff8d'+d(DEPTH)+'5e 415b c3')
    L('block_lookup6');h('488b9d'+d(SCOPE6))
    L('scan6');h('4885db');br('84','ordinary_lookup6')
    h('488b4308 483b85'+d(JS_FRAME));br('85','ordinary_lookup6')
    h('8b4b10 488d5318');call('search_k');br('84','js_ret')
    h('488b1b');go('scan6')
    L('declare6');h('4585ed');br('84','outer_decl6')
    h('83bd'+d(VAR6)+'00');br('85','outer_decl6')
    h('488b9d'+d(SCOPE6)+'4885db');br('84','outer_decl6')
    h('488b4308 483b85'+d(JS_FRAME));br('85','outer_decl6')
    h('8b4b10 488d5318');call('search_k');br('84')
    h('837b1006');br('83')
    h('ff4310');go('declare_slot_k')
    # Numeric result from the existing expression parser, bounded by the
    # string length. Consume the entire argument before returning a value.
    L('eval_number6');h('83bd'+d(CSP)+'00');br('85')
    h('83bd'+d(ACTIVE_MOD)+'00');br('85')
    h('41ffc4 4183fc0c');br('87')
    call('typed_l');h('4183f806');br('85')
    h('50');eat(')');h('58 4153 56 488db405'+d(STRINGS+4)+'448b5efc 4901f3')
    call('js_sum');call('trivia5');h('4c39de');br('85')
    h('5e 415b 41ffcc ff85'+d(EVAL_RUNS));go('int_l')
