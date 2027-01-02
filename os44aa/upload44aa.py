"""Hand-encoded continuation for client application records on an open TLS stream."""
from layout44aa import *
from record44g import OPEN as ENCRYPT_MODE, SIZE as PLAIN_SIZE, SEQ as RECORD_NO

def upload(a):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def br(c,n='failed'):j('0f'+c,n)
    def go(n):j('e9',n)
    # Client Finished and the request prefix were accepted by the driver.
    # TLS write sequence zero belongs to that prefix. The server application
    # read sequence starts independently at zero after the last body record.
    L('upload_begin_t');h('48c785'+d(RECORD_NO)+d(1))
    L('upload_resume_t');h('c785'+d(UPLOAD+24)+d(16))
    L('upload_next_t');h('8b8d'+d(UPLOAD+8)+'85c9');br('85','upload_chunk_t')
    from attach44aa import ARM,LEFT,JOB
    h('83bd'+d(ARM)+'02');br('85','normal_span_u')
    h('8b85'+d(ACTIVE)+'3b85'+d(JOB));br('85','normal_span_u')
    h('83bd'+d(UPLOAD+12)+'01');br('85','normal_span_u')
    h('83bd'+d(LEFT)+'00');br('85','slice_u')
    go('next_file_v')
    L('normal_span_u')
    h('83bd'+d(UPLOAD+12)+'00');br('84','upload_end_t')
    h('ff8d'+d(UPLOAD+12)+'488b85'+d(UPLOAD+16)+'488385'+d(UPLOAD+16)+'08')
    h('8b10 4801ea 488995'+d(UPLOAD)+'8b4804 898d'+d(UPLOAD+8));go('upload_next_t')
    L('upload_chunk_t')
    # Fit each complete record in the inherited 512-byte transmit slot.
    h('b8ea010000 39c1 0f47c8 298d'+d(UPLOAD+8)+'488bb5'+d(UPLOAD))
    h('488dbd'+d(RECORD)+'b817030300 ab 48ffc7 8d4111 66c1c008 668947fe')
    h('8d4101 8985'+d(PLAIN_SIZE)+'8d4116 8985'+d(UPLOAD+28)+'f3a4 b017 aa 4889b5'+d(UPLOAD))
    h('c785'+d(ENCRYPT_MODE)+d(0));call('protect');h('85c0');br('85')
    h('488db5'+d(RECORD)+'8b8d'+d(UPLOAD+28));call('ship')
    h('c785'+d(UPLOAD+32)+d(8192))
    L('submit_t')
    h('bb05390000 49ba'+q(previous.U)+'498b4a10 498b12 6a3f58cd80')
    h('83f8f5');br('85','submitted_t')
    h('ff8d'+d(UPLOAD+32));br('84')
    h('6a0158 cd80');go('submit_t')
    L('submitted_t');h('85c0');br('85')
    h('48c7c6f9ffffff');call('js_entry')
    h('ff8d'+d(UPLOAD+24));br('85','upload_next_t')
    h('4883bd'+d(FETCH_SP)+'00');br('84','upload_resume_t')
    h('c785'+d(NET_STEP)+d(3));go('pause_q')
    L('upload_end_t');h('48c785'+d(RECORD_NO)+d(0));go('process_record')
