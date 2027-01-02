"""Bounded, variable-length Web Storage records in the browser's private pages."""
from layout44ae2 import *

def storage(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n='failed'):j('0f'+c,n)
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    # R9 points at the used-byte counter. Every row stores two dwords
    # (total bytes, key bytes), a 64-byte origin and adjacent key/value spans.
    # Validate the entire extent before any edit, even after an early match.
    L('scan_t');h('418b11 81fa'+d(STORE_LIMIT-36));br('87')
    h('498d5904 4801da')
    L('validate_t');h('4839d3');br('84','scan_begin_t')
    h('488d4348 4839d0');br('87')
    h('8b03 83f848');br('82')
    h('83e848 394304');br('87')
    h('488d5c0348 4839d3');br('87');go('validate_t')
    L('scan_begin_t');h('498d5904 31c0')
    L('scan_row_t');h('4839d3');br('83','not_found_t')
    call('host_s');br('85','skip_t')
    h('83f9fe');br('85','keep_t')
    call('remove_t');h('418b11 498d541104');go('scan_row_t')
    L('keep_t');h('83f9fd');br('85','match_key_t')
    h('4439d0');br('84','js_ret');go('count_t')
    L('match_key_t');h('394b04');br('85','count_t')
    h('56 57 51 4c89d6 488d7b48 85c9 f3a6 59 5f 5e');br('84','js_ret')
    L('count_t');h('ffc0')
    L('skip_t');h('448b03 4c01c3');go('scan_row_t')
    L('not_found_t');h('31db c3')

    # Move the tail down and zero every vacated byte before committing.
    L('remove_t');h('50 51 56 57 448b03 4a8d3403 4889df 418b09 498d4c0904 4829f1 f3a4')
    h('452901 4489c1 31c0 f3aa 5f5e5958 c3')
    # R10/ECX key, RDX/EAX value. Check net space before replacing a row.
    L('append_t');h('448d440848 450301 4885db');br('84','fit_t')
    h('442b03')
    L('fit_t');h('4181f8'+d(STORE_LIMIT-36));br('87')
    h('4885db');br('84','insert_t')
    call('remove_t')
    L('insert_t');h('56 57 458b01 4b8d7c0104 448d440848 450101 448907 894f04 4883c708')
    h('51 50 488db5'+d(NAME)+'31c0 6a0859 f348ab 4883ef40 57 6a4059')
    L('origin_t');h('ac aa 84c0');br('84','key_bytes_t')
    h('ffc9');br('85','origin_t');go('failed')
    L('key_bytes_t');h('5f 4883c740 58 59 4c89d6 f3a4 4889d6 89c1 f3a4 5f 5e c3')
