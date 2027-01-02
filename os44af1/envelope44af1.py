"""Buffered API replies. Store immutable metadata immediately before the
length-prefixed body so retained Response values survive lane reuse."""
from layout44af1 import *
FIELDS=('content-type','content-length','cache-control','content-language',
        'expires','last-modified','pragma','etag','retry-after')
PREFIX=8+4*len(FIELDS)
assert PREFIX==44

def envelope(a,token,eat):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    def br(c,n='failed'):j('0f'+c,n)
    # R8 body, R9D byte count, RBX slot, R13 temporary descriptor.
    # No channel pointer is retained when returning to the network pump.
    L('envelope_aa')
    h('53 4883ec30 4989e5 4889e7 31c0 6a0659 f348ab 4d89c7 4589ce')
    h('8b85'+d(FORMAT)+'41894500 4531e4')
    call('foreign_check_y');h('410f95c4')
    h('4d89fb 8b85'+d(HEADLEN)+'4c89fe 4829c6 4883c60d')
    call('end_field_aa')
    h('4889f2 4c89d1 4829f1');call('string_s');h('41894504');go('advance_aa')
    L('end_field_aa');h('4989f2')
    L('find_cr_aa');h('4d39da');br('83')
    h('41803a0d');br('84','js_ret')
    h('49ffc2');go('find_cr_aa')
    L('advance_aa');h('498d7202 4c39de');br('83','pack_aa')
    call('end_field_aa')
    for i,field in enumerate(FIELDS):
        if i==7:
            # Only the seven response safelist fields cross origins.
            h('4585e4');br('85','advance_aa')
        miss='miss_field_aa'+str(i)
        token(field+':',miss)
        h('bb'+d(8+i*4));go('keep_field_aa')
        L(miss)
    go('advance_aa')
    L('keep_field_aa');h('41837c1d0000');br('85','ambiguous_aa')
    call('ows_y');h('4c89d1')
    L('trim_field_aa');h('4839f1');br('86','save_field_aa')
    h('8079ff20');br('84','drop_space_aa')
    h('8079ff09');br('85','save_field_aa')
    L('drop_space_aa');h('48ffc9');go('trim_field_aa')
    L('save_field_aa');h('4829f1 4889f2');call('string_s')
    h('4189441d00');go('advance_aa')
    # Never choose between multiple conflicting field values.
    L('ambiguous_aa');h('41c7441d00ffffffff');go('advance_aa')
    L('pack_aa');call('merge_ab');h('418d4630');call('reserve_x')
    h('4889df 4c89ee 6a0b59 f3a5 4489f0 ab 4c89fe 4489f1 f3a4')
    h('4889d8 4829e8 05'+d(PREFIX-STRINGS)+'4883c430 5b 894324 4489731c c743200a000000');go('publish_ab')

    # A response carries the body offset relative to STRINGS.
    L('fetch_fields_aa');h('05'+d(STRINGS-PREFIX))
    # Local tag 21 retains the descriptor after await consumed the body.
    token('.bodyUsed','fetch_reason_aa')
    h('837a1415 0f94c0 0fb6c0');go('boolean_n')
    L('fetch_reason_aa');token('.statusText','response_code_aa');h('8b440504');go('string_prop_x')
    L('response_code_aa');token('.status','response_ok_aa')
    h('8b440500');go('numeric_property_m')
    L('response_ok_aa');token('.ok','fetch_get_aa')
    h('8b440500 2dc8000000 83f863 0f96c0 0fb6c0');go('boolean_n')
    L('fetch_get_aa');token('.headers.get')
    # EAX is the descriptor offset, zero before completion or on error.
    L('get_header_aa');h('50');eat('(');call('js_space');call('scalar_string_s')
    h('50');eat(')');h('58 59 85c9');br('84','null_response_y')
    h('488d5c0d00 488d9405'+d(STRINGS+4)+'8b4afc')
    for i,field in enumerate(FIELDS):
        miss='other_key_aa'+str(i)
        h('83f9%02x'%len(field));br('85',miss)
        for k,c in enumerate(field.encode()):
            h('8a42%02x 0c20 3c%02x'%(k,c));br('85',miss)
        h('8b43%02x 85c0'%(8+i*4));br('8e','null_response_y')
        go('string_prop_x')
        L(miss)
    go('null_response_y')
