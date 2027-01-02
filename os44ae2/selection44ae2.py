"""Live FileList for an explicitly shared form input. R reads locally, S submits
and shares, Y only submits. No script receives a disk handle."""
from layout44ae2 import *
from attach44ae2 import COUNT_V,NEXT_V,PARTS,BLOCK
from input44ae2 import SIZE_W,SLICE_W
PICK=TASKS+40
APPROVED=TASKS+44
IDENTIFIER=FORM_S+800
assert IDENTIFIER+40<PARTS
def selection(a,token,eat):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    def br(c,n='failed'):j('0f'+c,n)
    L('share_y')
    h('83bd'+d(IDENTIFIER)+'00');br('84','decline_y')
    h('8b85'+d(SIZE_W)+'3d00000500');br('87','decline_y')
    h('0500080000 89c1 0385'+d(HIGH)+'3d'+d(LONG_END-LONG));br('87','decline_y')
    h('89c8');call('reserve_x')
    # Header, input ID, four file references, shared binary MIME string.
    h('8985'+d(PICK)+'4989d9 488db5'+d(IDENTIFIER)+'488d7b20 6a0559 f348a5')
    h('488d7b50 b818000000 ab')
    for part in (b'applicat',b'ion/octe',b't-stream'):h('48b8'+part.hex()+'48ab')
    h('448b85'+d(COUNT_V)+'458901 4c8d9d'+d(PARTS)+'4d8d9100010000 31c9')
    L('share_file_y')
    h('4c89d0 4829e8 4189448904 2d'+d(STRINGS)+'8d9010010000 418912')
    h('8d90e0000000 41895204 498d4150 4829e8 2d'+d(STRINGS)+'41894208')
    h('498db3e0000000 498dbae4000000 31d2')
    L('shared_name_y');h('ac 84c0');br('84','shared_end_y')
    h('aa ffc2');go('shared_name_y')
    L('shared_end_y');h('418992e0000000 418b4304 41898210010000 4d8d9214010000')
    # Advance over the payload size, independently of the name length.
    h('4901c2 4981c300010000 ffc1 4439c1');br('82','share_file_y')
    h('31c0 c3')
    L('decline_y');h('6aff58 c3')
    L('capture_y');h('8b85'+d(PICK)+'85c0');br('84','js_ret')
    h('8b8d'+d(NEXT_V)+'488d5c0500 8b048b 488d5c0500')
    h('8b03 488dbc05'+d(STRINGS+4)+'8b4310 8b8d'+d(SLICE_W)+'8d1408 3b57fc');br('87')
    h('895310 4801c7 488db5'+d(BLOCK)+'f3a4 c3')
    L('publish_y');h('31c0 8785'+d(PICK)+'85c0');br('84','js_ret')
    h('837b1800');br('85','js_ret')
    h('8985'+d(APPROVED)+'c785'+d(TASKS+48)+d(1)+'c3')
    L('files_y');h('48b8'+b'input\0\0\0'.hex()+'48394350');br('85')
    # Retain the input node. Resolve its current selection on every access.
    h('89d8 29e8 41b814000000');go('chain_y')
    L('list_prop_y');h('8b4210 8b8d'+d(APPROVED)+'85c9');br('84','empty_list_y')
    h('39440d18');br('85','empty_list_y')
    call('resolve_m')
    h('6a0658');call('attribute_n')
    h('8b85'+d(APPROVED)+'85c0');br('84','file_list_y')
    h('85c9');br('84','empty_list_y')
    h('488d5c0520 3b0b');br('85','empty_list_y')
    h('56 57 488d7b04 4c89c6 f3a6 5f 5e');br('84','file_list_y')
    L('empty_list_y');h('31c0')
    L('file_list_y');h('85c0');br('85','list_ready_y')
    h('b8'+d(TASKS+52))
    L('list_ready_y');h('488d5c0500')
    token('.length','list_item_y');h('8b03');go('numeric_property_m')
    L('list_item_y');token('.item','list_index_y')
    h('53');eat('(');call('js_sum');h('50');eat(')');go('list_get_y')
    L('list_index_y');h('53');eat('[');call('js_sum');h('50');eat(']')
    L('list_get_y');h('58 5b 3b03');br('83','null_response_y')
    h('8b448304 41b80e000000');go('chain_y')

    # Find the connected input and freeze its propagation path. Kind 5
    # leaves named functions (3) and DOMContentLoaded (4) independent.
    L('change_z');call('parse_m');h('8b85'+d(DOC))
    L('visit_z');call('resolve_m');h('48b9'+b'input\0\0\0'.hex()+'48394b50');br('85','descend_z')
    h('50 52 6a0658');call('attribute_n')
    h('8b85'+d(APPROVED)+'488d5c0520 3b0b');br('85','unmatched_z')
    h('57 488d7b04 4c89c6 f3a6 5f');br('85','unmatched_z')
    h('5a 58 8943f8 6a05 4889a5'+d(ACTION)+'48c785'+d(PHASE)+d(0))
    call('path_p');h('59 48c785'+d(ACTION)+d(0)+'c3')
    L('unmatched_z');h('5a 58')
    L('descend_z');h('8b4204 85c0');br('85','visit_z')
    L('ascend_z');h('8b4210 85c0');br('85','visit_z')
    h('8b02 85c0');br('84','js_ret')
    call('resolve_m');go('ascend_z')
