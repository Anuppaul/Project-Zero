"""Native click and input propagation. Freeze the path before any callback."""
from layout44ae6 import *

def propagation(a,token,eat):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    def br(c,n='failed'):j('0f'+c,n)
    L('event_control_p')
    token('event.stopImmediatePropagation','ordinary_stop_p');h('6a0258');go('stop_p')
    L('ordinary_stop_p');token('event.stopPropagation','js_assign');h('6a0158')
    L('stop_p');h('83bd'+d(HANDLING)+'01');br('85')
    h('3985'+d(STOP));br('83','stopped_p')
    h('8985'+d(STOP))
    L('stopped_p');eat('(');eat(')');go('js_end')

    # Action +40 contains a source offset recorded during the layout pass.
    # Walk the connected tree so detached nodes cannot shadow the target.
    L('dispatch_p');h('83bd'+d(HANDLING)+'01');br('85')
    h('48899d'+d(ACTION)+'48c785'+d(PHASE)+d(0))
    call('parse_m')
    h('488b9d'+d(ACTION)+'488b4b28 488d8c0d'+d(DEST)+'8b85'+d(DOC))
    L('seek_p');call('resolve_m');h('48394a18');br('84','path_p')
    h('8b4204 85c0');br('85','seek_p')
    L('ascend_p');h('8b4210 85c0');br('85','seek_p')
    h('8b02 85c0');br('84')
    call('resolve_m');go('ascend_p')

    L('path_p');h('4531e4')
    L('save_path_p');h('4181fc'+d(CELLS));br('83')
    h('428984a5'+d(EVENT_PATH)+'8b02 85c0');br('84','capture_p')
    h('41ffc4');call('resolve_m');go('save_path_p')
    L('capture_p');h('4589e5 c785'+d(PHASE)+d(1))
    L('capture_loop_p');h('4585e4');br('84','target_p')
    h('41be01000000');call('invoke_p')
    h('83bd'+d(STOP)+'00');br('85','js_ret')
    h('41ffcc');go('capture_loop_p')

    L('target_p');h('c785'+d(PHASE)+d(2)+'41be01000000');call('invoke_p')
    h('83bd'+d(STOP)+'00');br('85','js_ret')
    h('488b9d'+d(ACTION)+'833b01');br('85','target_list_p')
    h('488b7308 4885f6');br('84','target_list_p')
    h('4c8b5b10 4939f3');br('82');call('callback_p')
    L('target_list_p');h('4531f6');call('invoke_p')
    h('c785'+d(PHASE)+d(3))
    L('bubble_p');h('83bd'+d(STOP)+'00');br('85','js_ret')
    h('4539ec');br('83','js_ret')
    h('41ffc4');call('invoke_p');go('bubble_p')

    # R12 path index, R13 outermost slot, R14 capture flag, R15 listener.
    L('invoke_p');h('428b84a5'+d(EVENT_PATH)+'8985'+d(CURRENT)+'4531ff')
    L('slot_p');h('83bd'+d(STOP)+'02');br('84','js_ret')
    h('443bbd'+d(HANDLER_COUNT));br('83','js_ret')
    h('4183ff08');br('83')
    h('4489f8 c1e00a 488d9c05'+d(LISTENERS)+'4439730c');br('85','advance_p')
    h('488b85'+d(ACTION)+'8b00 3903');br('85','advance_p')
    h('8b85'+d(CURRENT)+'3b85'+d(DOC));br('85','owner_p')
    h('31c0')
    L('owner_p');h('3983f8030000');br('85','advance_p')
    h('488d7350 448b5b08 4181fba8030000');br('87')
    h('4901f3 8b83fc030000 8985'+d(ACTIVE_MOD));call('callback_p');h('c785'+d(ACTIVE_MOD)+d(0))
    L('advance_p');h('41ffc7');go('slot_p')
    L('callback_p');h('4154 4155 4156 4157');call('ordinary_script_q')
    h('415f 415e 415d 415c c3')
