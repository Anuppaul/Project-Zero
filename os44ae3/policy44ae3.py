"""Document-local HTTP reuse and same-origin redirect policy. Handwritten
x86-64 bytes only. The directory contains offsets, never TLS pointers."""
from layout44ae3 import *
from envelope44ae3 import PREFIX
from attach44ae3 import ARM,JOB
ROOT=TASKS+72
NEXT=ROOT+4
GEN=NEXT+4
AB=API_BODY+0x3f000
assert API_BODY+BODY_MAX+32768+64<=HEADER_T and HEADER_T+8192<=AB
ROW=352
ROWS=8
assert AB+512<=CHANNELS+CHANNEL_BYTES and GEN+4<=TASKS+96
REDIRECTS=(301,302,303,307,308)

def policy(a,token):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    def br(c,n='failed'):j('0f'+c,n)
    def slot():h('8b85'+d(ACTIVE)+'488d5c0500')
    def field(n):h('8b85'+d(LANE)+'69c000000600 4c8d9405'+d(AB+n))
    # R10 points into the tail of the private 384 KiB lane.
    # eligible, generation, cached body, hops, original method, path
    # length, start tick, sent validator, skip storage, Location, length.
    L('lane_ab');field(0);h('c3')
    L('invalidate_ab');h('ff85'+d(GEN));go('drop_ac')
    L('start_ab');call('lane_ab')
    h('4c89d7 31c0 6a0859 f348ab 0fb68380010000 41894210 85c0');br('84','read_ab')
    call('invalidate_ab');go('miss_ab')
    L('read_ab')
    h('837b1001');br('84','miss_ab')
    h('807b412f');br('85','miss_ab')
    h('80bb8301000000');br('85','miss_ab')
    h('8b837c010000 85c0');br('84','cookies_ab')
    h('83bc053c00000001');br('87','miss_ab')
    # Reject reuse if any cookie is present, even for a different host.
    L('cookies_ab');h('488d95'+d(COOKIES+32)+'6a0f59')
    L('cookie_row_ab');h('803a00');br('85','miss_ab')
    h('4881c200020000 ffc9');br('85','cookie_row_ab')
    h('8b4b1c ffc9 81f93a010000');br('87','miss_ab')
    h('41894a14 41c70201000000 8b85'+d(GEN)+'41894204')
    call('now_q');h('49894218')
    call('find_ab');h('4d85c0');br('84','restore_ac')
    h('418b4008 41894208 498b5218 493b5010');br('83','miss_ab')
    # A fresh hit supplies the same immutable representation to the job.
    h('894324 8b8405'+d(STRINGS)+'89431c c743200a000000 6a0158 c3')
    L('miss_ab');h('31c0 c3')
    # Look up an exact path and generation in the current document.
    L('find_ab');h('448b85'+d(ROOT)+'4585c0');br('84','js_ret')
    h('4901e8 41b9'+d(ROWS))
    L('row_ab');h('418b4204 413900');br('85','next_row_ab')
    h('418b4a14 41394804');br('85','next_row_ab')
    h('488d7341 498d7820 f3a6');br('84','js_ret')
    L('next_row_ab');h('4981c0'+d(ROW)+'41ffc9');br('85','row_ab')
    h('4531c0 c3')

    # Called after the cookie pass and before the terminating CRLF.
    L('conditional_ab');h('83bd'+d(KIND)+'04');br('85','js_ret')
    call('lane_ab');h('418b4208 85c0');br('84','js_ret')
    h('4c8d8405'+d(STRINGS-PREFIX))
    for offset,name in [(36,b'If-None-Match: '),(28,b'If-Modified-Since: ')]:
        skip='omit_ab'+str(offset)
        h('418b40%02x 85c0'%offset);br('8e',skip)
        h('488db405'+d(STRINGS+4)+'8b4efc 8d41ff 3dff000000');br('87',skip)
        # Printable ASCII only, with no control bytes in either validator.
        h('89ca')
        L('scan_ab'+str(offset));h('8a4416ff 2c20 3c5e');br('87',skip)
        h('ffca');br('85','scan_ab'+str(offset))
        for c in name:h('b0%02x aa'%c)
        h('f3a4 66b80d0a 66ab 41c7422001000000')
        L(skip)
    h('c3')

    # Inspect only complete, authenticated API messages. Reuse the
    # bounded field scanner. R10 is its CR cursor, R12 the lane record.
    L('decision_ab');call('lane_ab');h('4d89d4')
    h('41837c241000');br('84','response_ab')
    call('invalidate_ab')
    L('response_ab');h('41833c2401');br('85','inspect_status_ac')
    call('retire_ac')
    L('inspect_status_ac')
    h('448bad'+d(FORMAT)+'4531f6')
    for code in REDIRECTS:
        h('4181fd'+d(code));br('84','redirect_ab')
    h('41833c2400');br('84','miss_ab')
    h('418b442404 3b85'+d(GEN));br('84','inspect_ab')
    h('41c7042400000000 41837c242000');br('85')
    go('miss_ab')
    L('redirect_ab')
    h('837b1001');br('84')
    h('83bd'+d(ARM)+'02');br('85','ordinary_ab')
    h('8b85'+d(ACTIVE)+'3b85'+d(JOB));br('84')
    L('ordinary_ab');call('foreign_check_y');br('85')
    h('80bb8301000000');br('85')
    L('hop_ab');h('41ff44240c 41837c240c08');br('87')
    h('41be01000000 41c7042400000000 41c744240800000000 41c744242000000000 49c744242800000000')
    h('83bd'+d(KIND)+'00');br('85','inspect_ab')
    h('488db5'+d(HTTP));go('fields_ac')
    L('inspect_ab')
    h('498db424'+d(API_BODY-AB))
    L('fields_ac');h('448b9d'+d(HEADLEN)+'4901f3')
    call('end_field_aa');L('lines_ab')
    h('498d7202 4c39de');br('83','done_ab')
    call('end_field_aa');token('location:','vary_ab')
    h('4585f6');br('84','lines_ab')
    h('49837c242800');br('85')
    call('ows_y');h('4989742428 4c89d1 4829f1 49894c2430');go('lines_ab')
    L('vary_ab')
    for n,name in enumerate(['vary:','set-cookie:','age:','pragma:','expires:']):
        token(name,'other_ab'+str(n))
        h('41c744242401000000');go('lines_ab')
        L('other_ab'+str(n))
    go('lines_ab')
    L('done_ab');h('4585f6');br('84','miss_ab')
    h('498b742428 498b4c2430 4885f6');br('84')
    h('4885c9');br('84')
    h('488d140e')
    L('trim_ab');h('4839f2');br('86')
    h('807aff20');br('84','short_ab')
    h('807aff09');br('85','target_ab')
    L('short_ab');h('48ffca');go('trim_ab')
    # Support root paths, same-host absolute HTTPS and relative siblings.
    L('target_ab');h('4989d3')
    token('https://','relative_ab');call('alias_ad')
    h('488dbd'+d(NAME))
    L('host_ab');h('803f00');br('84','absolute_ab')
    h('4839d6');br('83')
    h('a6');br('85');go('host_ab')
    L('absolute_ab');h('4839d6');br('83')
    h('803e2f');br('85')
    L('relative_ab');h('488d7b41 803e2f');br('84','path_ab')
    h('803f2f');br('85')
    h('8b4b1c ffc9')
    L('base_ab');h('85c9');br('84')
    h('807c0fff2f');br('84','sibling_ab')
    h('ffc9');go('base_ab')
    L('sibling_ab');h('4801cf');go('copy_ab')
    L('path_ab');h('807e012f');br('84')
    L('copy_ab');h('4889d1 4829f1 488d040f 4829d8 3d7b010000');br('87')
    h('4889f0')
    L('chars_ab');h('4839d0');br('83','replace_ab')
    for ch in (34,39,35,92,58,60,62):
        h('8038%02x'%ch);br('84')
    h('803821');br('82')
    h('80387e');br('87')
    h('48ffc0');go('chars_ab')
    L('replace_ab');h('f3a4 b022 aa c6434022 4829df 83ef41 897b1c')
    h('4181fd'+d(307));br('83','replay_ab')
    h('41c744241000000000')
    L('replay_ab');h('418b442410 888380010000 c7433400000000 c785'+d(NET_WAIT)+d(0)+'6a0158 c3')

    # At pack_aa R13 holds the new descriptor. A conditional 304
    # inherits missing fields, the status line, content length and body.
    # Copy into a new representation so earlier Response objects stay stable.
    L('merge_ab');call('lane_ab')
    h('41817d00'+d(304));br('85','js_ret')
    h('41837a2001');br('85','js_ret')
    h('418b4208 85c0');br('84')
    h('488d9405'+d(STRINGS-PREFIX))
    h('418b7524 85f6');br('84','inherit_ab');br('88')
    h('8b7a24 85ff');br('8e')
    h('488db435'+d(STRINGS+4)+'488dbc3d'+d(STRINGS+4)+'8b4efc 3b4ffc');br('85')
    h('f3a6');br('85')
    L('inherit_ab')
    h('488b02 49894500 8b420c 4189450c b908000000')
    L('inherit_next_ab');h('41837c0d0000');br('85','keep_new_ab')
    h('8b040a 4189440d00')
    L('keep_new_ab');h('83c104 83f92c');br('82','inherit_next_ab')
    h('448b722c 4c8d7a30 c3')

    # Index entries are allocated once, on first reusable response.
    # Offset 0 generation, 4 key length, 8 body offset, 16 expiry tick,
    # 32..345 exact path. Replace matches, otherwise rotate eight slots.
    L('publish_ab');call('lane_ab')
    h('41833a01');br('85','js_ret')
    h('418b4204 3b85'+d(GEN));br('85','js_ret')
    call('find_ab')
    h('4d85c0');br('84','candidate_ab')
    h('41c7400400000000')
    L('candidate_ab');h('41837a2400');br('85','js_ret')
    h('8b4324 4c8da405'+d(STRINGS-PREFIX)+'41813c24'+d(200));br('85','js_ret')
    h('4531ed 418b442410 85c0');br('84','validators_ab');br('88','js_ret')
    h('488db405'+d(STRINGS+4)+'448b5efc 4901f3')
    token('no-cache','age_ab');h('4c39de');br('85','js_ret');go('validators_ab')
    L('age_ab');token('max-age=','js_ret')
    h('4c39de');br('83','js_ret')
    L('age_digit_ab');h('0fb606 83e830 83f809');br('87','js_ret')
    h('456bed0a 4101c5 4181fd'+d(86400));br('87','js_ret')
    h('48ffc6 4c39de');br('82','age_digit_ab')
    h('4585ed');br('84','validators_ab')
    h('456bed64 4d036a18');go('insert_ab')
    L('validators_ab');h('41837c242400');br('8f','insert_ab')
    h('41837c241c00');br('8e','js_ret')
    L('insert_ab');h('4d85c0');br('85','store_ab')
    h('448b85'+d(ROOT)+'4585c0');br('85','choose_ab')
    h('81bd'+d(HIGH)+d(LONG_END-LONG-ROW*ROWS));br('87','js_ret')
    h('53 b8'+d(ROW*ROWS));call('reserve_x');h('5b 8985'+d(ROOT)+'4189c0')
    L('choose_ab');h('8b85'+d(NEXT)+'ff85'+d(NEXT)+'83e007 69c0'+d(ROW)+'4101c0 4901e8')
    L('store_ab');h('418b4204 418900 418b4a14 41894804 8b4324 41894008 4d896810 498d7820 488d7341 f3a4');go('save_ac')
    from durable44ae3 import durable
    durable(a)
