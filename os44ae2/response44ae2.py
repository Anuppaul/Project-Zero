"""XHR response conversion after a successful transport. Keep detached trees
in the ordinary node heap, with their own root and input cursor."""
from layout44ae2 import *
DETACHED=TASKS+32
def responses(a,token,eat):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    def br(c,n='failed'):j('0f'+c,n)
    L('set_response_y')
    h('837a600f');br('85')
    h('837a5400');br('85')
    h('833a01');br('87')
    h('52');eat('=');call('js_space');call('fd_scalar_w')
    h('5a 894248 488d9c05'+d(STRINGS))
    for k,s in enumerate([b'',b'text',b'json',b'arraybuffer',b'blob',b'document']):
        miss='bad_type_y'+str(k)
        h('833b%02x'%len(s));br('85',miss)
        for i,ch in enumerate(s):
            h('807b%02x%02x'%(4+i,ch));br('85',miss)
        h('c7423c'+d(k));go('js_end')
        L(miss)
    go('failed')
    L('null_response_y');h('31c0 41b808000000');go('chain_y')
    L('convert_y');h('8b4a3c 8b4208 83f902');br('82','js_ret')
    br('84','json_response_y')
    h('83f903');br('85','not_buffer_y')
    # A mutable buffer never aliases a source Blob or a previous read.
    h('837a6011');br('85','native_buffer_y')
    h('52 488d9405'+d(STRINGS+4)+'8b4afc');call('string_s');h('5a')
    L('native_buffer_y');h('41b812000000');go('keep_response_y')
    L('not_buffer_y');h('83f904');br('85','document_response_y')
    h('52 50');call('descriptor_x');h('59 5a 890b 8b4a40 85c9');br('84','empty_mime_y')
    h('894b08')
    L('empty_mime_y');h('41b80e000000');go('keep_response_y')
    L('json_response_y');h('52');call('decode_r');h('5a');br('83','keep_response_y')
    L('invalid_response_y');h('31c0 41b808000000')
    L('keep_response_y');h('894208 44894244 c3')
    L('document_response_y')
    h('837a4c00');br('84','invalid_response_y')
    h('52 ffb5'+d(DOC)+'ffb5'+d(PARSED)+'ffb5'+d(COMMENTS))
    h('488dbc05'+d(STRINGS)+'8b0f 4883c704 4889bd'+d(DETACHED)+'4801cf')
    h('31c0 488985'+d(COMMENTS)+'488985'+d(DOC)+'8985'+d(PARSED))
    call('parse_m')
    h('8b85'+d(DOC)+'48c785'+d(DETACHED)+d(0)+'8f85'+d(COMMENTS))
    # Restore the original cursor, preserving capacity growth.
    h('59 898d'+d(PARSED)+'8f85'+d(DOC)+'5a 41b809000000');go('keep_response_y')
