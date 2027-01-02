"""Browser idle task bridge and same-origin GET. Reuse the signed TLS client."""
from layout44r import *
from js44r import JS_N

def pump(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n):j('0f'+c,n)
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    def slot():h('8b85'+d(ACTIVE)+'488d5c0500')
    # Process user input before one due task. No re-layout on an empty poll.
    L('wake_q');h('55 48bd'+q(WORK)+'48c7c6ffffffff');call('js_entry')
    h('5d 85c0');br('84','ordinary_idle_q')
    h('31db');go('handler_i')
    L('task_ready_q');slot();h('833b04');br('85','task_run_q')
    # No continuation pointers or suspended stack frames are stored.
    # A transfer resumes at one of two receive states. A private response
    # span keeps partial body bytes independent of intervening repaints.
    h('4889a5'+d(FETCH_SP)+'4889bd'+d(FETCH_END))
    # +52 is the resume state and +56 the connection index.
    h('837b3400');br('85','restore_r')
    h('8b85'+d(BUSY)+'83e001 894338 0fab85'+d(BUSY));call('lane_r')
    h('488d7341 448b731c 4901f6 6a0458');call('subget')
    go('fetch_body_q')
    L('restore_r');call('lane_r')
    h('8b4334 8985'+d(NET_WAIT))
    h('89c2 8b4338 c1e011 488db405'+d(CONTEXT)+'4889ef');call('state_r')
    L('resume_fetch_q');call('resume_socket_q')
    h('83bd'+d(CLIPPED)+'00');br('85','fetch_error_q')
    slot();h('837b1001');br('85','buffer_r')
    h('c7432801000000 c7432000000000 c7432400000000');go('fetch_settle_q')
    L('buffer_r');h('8b85'+d(HEADLEN)+'448b8d'+d(USED)+'4129c1');br('86','fetch_error_q')
    h('8b95'+d(LANE)+'c1e212 01d0 4c8d8405'+d(RAW))
    L('fetch_body_q');h('4181f9'+d(BODY_MAX));br('87','fetch_error_q')
    # Do not pass markup delimiters into the bounded text projector.
    h('4489c9 4c89c7 b03c f2ae');br('84','fetch_error_q')
    h('4489c9 4c89c7 b026 f2ae');br('84','fetch_error_q')
    h('4489c9 4c89c7 31c0 f2ae');br('84','fetch_error_q')
    # A transaction commits the high-water mark with the page metadata.
    slot();h('8b85'+d(HIGH)+'428d540804 81fa'+d(LONG_END-LONG));br('87','fetch_error_q')
    h('8995'+d(HIGH)+'488dbc05'+d(LONG)+'05'+d(LONG-STRINGS)+'894324')
    h('44894b1c c743200a000000 4489c8 ab 4c89c6 4489c9 f3a4');go('fetch_settle_q')
    L('fetch_error_q');h('488ba5'+d(FETCH_SP))
    h('bb06390000 49ba'+q(previous.U)+'498b4a10 498b12 6a3f58cd80')
    slot();h('c7431801000000 c7432006000000 c7431c09000000')
    h('48b8'+b'TypeErro'.hex()+'48894340 c6434872')
    L('fetch_settle_q');h('c70301000000 48c785'+d(FETCH_SP)+d(0))
    h('8b4338 0fb385'+d(BUSY)+'c1e011 488dbc05'+d(CONTEXT)+'31c0 b900400000 f348ab')
    h('48bf'+q(SELECTOR)+'8907 c785'+d(NET_WAIT)+d(0));call('erase_tls')
    h('c785'+d(KIND)+d(0)+'c785'+d(ERROR)+d(0)+'488bbd'+d(FETCH_END))
    L('task_run_q');h('48c7c6feffffff');call('js_entry')
    h('c785'+d(ACTIVE)+d(0));go('ran_j')

    L('resume_socket_q');h('83bd'+d(NET_WAIT)+'01');br('84','proxy_reply')
    go('process_record')
    # Incremental writes run after TLS authentication and HTTP framing.
    # Reset the retained prefix after each write, preserving wire totals.
    L('record_ready_r')
    h('83bd'+d(KIND)+'04');br('85','process_record')
    slot();h('837b1001');br('85','process_record')
    h('8b85'+d(HEADLEN)+'85c0');br('84','process_record')
    h('8b95'+d(USED)+'29c2');br('86','process_record')
    h('83bd'+d(CLIPPED)+'00');br('85','fetch_error_q')
    h('8985'+d(USED)+'895314 8b95'+d(LANE)+'c1e212 8d8410'+d(RAW)+'894324 c743200c000000')
    h('488ba5'+d(SP));call('save_lane_r')
    h('488bbd'+d(FETCH_END)+'48c785'+d(FETCH_SP)+d(0)+'48c7c6fdffffff');call('js_entry')
    h('c785'+d(ACTIVE)+d(0));go('ran_j')
    L('pause_q')
    h('488ba5'+d(SP));slot();call('save_lane_r')
    h('31c0 488985'+d(FETCH_SP)+'8985'+d(ACTIVE)+'8985'+d(HANDLING)+'5d');go('event')
    L('save_lane_r')
    h('8b85'+d(NET_STEP)+'894334 ff85'+d(SERIAL)+'8b85'+d(SERIAL)+'894304')
    h('8b4338 c1e011 488dbc05'+d(CONTEXT)+'4889ee');call('state_r')
    h('48bf'+q(SELECTOR)+'31c0 8907 c3')
    L('lane_r');h('8b4338 8985'+d(LANE)+'48ba'+q(SELECTOR)+'8902 c3')
    # Keep document cursor, error handler and accounting out of the TLS copies.
    L('state_r');h('b9'+d(0x10b8//8)+'f348a5 4883c648 4883c748 b9'+d((0x20000-0x1100)//8)+'f348a5 c3')
    L('drop_lanes_r')
    h('48bf'+q(SELECTOR)+'c70701000000')
    h('bb06390000 49ba'+q(previous.U)+'498b4a10 498b12 6a3f58cd80')
    h('48bf'+q(SELECTOR)+'31c0 8907 48bf'+q(WORK+CONTEXT)+'b9'+d((LONG_END-CONTEXT)//8)+'f348ab c3')
