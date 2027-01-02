"""Browser idle task bridge and same-origin GET. Reuse the signed TLS client."""
from layout44q import *
from js44q import JS_N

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
    h('83bd'+d(NET_WAIT)+'00');br('85','resume_fetch_q')
    h('488d7341 448b731c 4901f6 6a0458');call('subget')
    go('fetch_body_q')
    L('resume_fetch_q');call('resume_socket_q')
    h('83bd'+d(CLIPPED)+'00');br('85','fetch_error_q')
    h('8b85'+d(HEADLEN)+'4c8d8405'+d(RAW)+'448b8d'+d(USED)+'4129c1');br('86','fetch_error_q')
    L('fetch_body_q');h('4181f9bf010000');br('87','fetch_error_q')
    # Do not pass markup delimiters into the bounded text projector.
    h('4489c9 4c89c7 b03c f2ae');br('84','fetch_error_q')
    h('4489c9 4c89c7 b026 f2ae');br('84','fetch_error_q')
    h('4489c9 4c89c7 31c0 f2ae');br('84','fetch_error_q')
    slot();h('44894b1c c743200a000000 488d7b40 4c89c6 4489c9 f3a4');go('fetch_settle_q')
    L('fetch_error_q');h('488ba5'+d(FETCH_SP))
    h('bb06390000 49ba'+q(previous.U)+'498b4a10 498b12 6a3f58cd80')
    slot();h('c7431801000000 c7432006000000 c7431c09000000')
    h('48b8'+b'TypeErro'.hex()+'48894340 c6434872')
    L('fetch_settle_q');h('c70301000000 48c785'+d(FETCH_SP)+d(0))
    h('c785'+d(NET_WAIT)+d(0));call('erase_tls')
    h('c785'+d(KIND)+d(0)+'c785'+d(ERROR)+d(0)+'488bbd'+d(FETCH_END))
    L('task_run_q');h('48c7c6feffffff');call('js_entry')
    h('c785'+d(ACTIVE)+d(0));go('ran_j')

    L('resume_socket_q');h('83bd'+d(NET_WAIT)+'01');br('84','proxy_reply')
    go('process_record')
    L('pause_q')
    h('488ba5'+d(SP)+'8b85'+d(NET_STEP)+'8985'+d(NET_WAIT))
    h('31c0 488985'+d(FETCH_SP)+'8985'+d(ACTIVE)+'8985'+d(HANDLING))
    h('5d');go('event')
