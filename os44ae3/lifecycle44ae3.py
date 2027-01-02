"""Literal x86-64 records for classic script preparation and document events."""
from layout44ae3 import *

def lifecycle(a,token,eat):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    def br(c,n='failed'):j('0f'+c,n)
    def ws():call('js_space')
    def inc(k):h('ff85'+d(COUNTERS+k*4))
    # The loader has already checked quotes and found the exact end of
    # this start tag. Scan attribute names, never the contents of a value.
    L('attributes_ae3')
    h('4c8b5c2408 49ffcb 498d742407 4531d2')
    L('attr_next_ae3');ws();h('4c39de');br('83','prepared_ae3')
    h('803e2f');br('84','prepared_ae3')
    h('4889f3 4531c9')
    L('attr_name_ae3');h('4c39de');br('83','name_end_ae3')
    for c in (32,61,47):
        h('803e%02x'%c);br('86' if c==32 else '84','name_end_ae3')
    h('48ffc6');go('attr_name_ae3')
    L('name_end_ae3');h('4889f1 4829d9');br('84')
    for key,bit in [('async',1),('defer',2),('type',4),('nonce',8),('integrity',8)]:
        miss='after_'+key+'_ae3'
        h('83f9%02x'%len(key));br('85',miss)
        for i,c in enumerate(key):
            h('8a43%02x 0c20 3c%02x'%(i,ord(c)));br('85',miss)
        if bit==4:h('41ffc1')
        else:h('4183ca%02x'%bit)
        go('attr_value_ae3');L(miss)
    L('attr_value_ae3');ws();h('4c39de');br('83','prepared_ae3')
    h('803e3d');br('85','attr_next_ae3')
    h('48ffc6');ws();h('4c39de');br('83')
    h('ac 88c2 4585c9');br('84','skip_ae3')
    h('3816');br('84','skip_ae3')
    for idx,mime in enumerate(('text/javascript','application/javascript','text/ecmascript','application/ecmascript')):
        token(mime,'mime_miss_ae3_'+str(idx))
        h('3816');br('84','skip_ae3');go('inert_ae3')
        L('mime_miss_ae3_'+str(idx))
    L('inert_ae3');h('4183ca08')
    L('skip_ae3');h('4c39de');br('83')
    h('ac 38d0');br('85','skip_ae3');go('attr_next_ae3')
    L('prepared_ae3')
    h('41f6c208');br('84','check_external_ae3')
    # A data block must cause neither network I/O nor execution.
    h('4531c0');go('flags_ae3')
    L('check_external_ae3');h('4d85c0');br('85','flags_ae3')
    h('4531d2')
    L('flags_ae3');h('448995'+d(SCRIPT_FLAGS)+'c3')
    # Resource bytes are transient. Retain deferred bodies only in the
    # document-owned, bounds-checked long string arena. No executable pages.
    L('schedule_ae3');h('4c89c6 8b85'+d(SCRIPT_FLAGS)+'a808');br('85','ignored_ae3')
    h('a801');br('85','async_ae3')
    h('a802');br('85','enqueue_ae3')
    inc(0);go('script_q')
    L('ignored_ae3');inc(3);h('c3')
    # The existing transport delivers one authenticated resource at a time.
    # A ready async body runs on delivery even when defer was also specified.
    L('async_ae3');inc(1);go('script_q')
    L('enqueue_ae3');h('83bd'+d(DEFER_N)+'10');br('83')
    h('4889f2 4c89d9 4829f1');br('82')
    h('51');call('string_s');h('59 488d8405'+d(STRINGS+4))
    h('8b95'+d(DEFER_N)+'ff85'+d(DEFER_N)+'c1e204 48898415'+d(DEFER_QUEUE))
    h('4801c8 48898415'+d(DEFER_QUEUE+8)+'c3')
    # js_entry drains queued microtasks after each script or callback.
    # The markup write cursor in RDI remains live through every call.
    L('finish_ae3');h('c785'+d(LIFE)+d(1)+'6a065b');call('fire_ae3')
    h('4531e4')
    L('deferred_ae3');h('443ba5'+d(DEFER_N));br('83','dom_ready_ae3')
    h('4489e0 c1e004 488bb405'+d(DEFER_QUEUE)+'4c8b9c05'+d(DEFER_QUEUE+8))
    h('4154');call('js_entry');h('415c 41ffc4');inc(2);go('deferred_ae3')
    L('dom_ready_ae3');h('6a045b');call('fire_ae3')
    h('c785'+d(LIFE)+d(2)+'6a065b');call('fire_ae3')
    h('6a075b')
    L('fire_ae3');h('4c8da5'+d(LISTENERS)+'448bad'+d(HANDLER_COUNT))
    h('4183fd08');br('87')
    L('fire_next_ae3');h('4585ed');br('84','js_ret')
    h('41391c24');br('85','fire_skip_ae3')
    h('498d742450 458b5c2408 4901f3 53 4154 4155')
    call('js_entry');h('415d 415c 5b')
    L('fire_skip_ae3');h('4981c400040000 41ffcd');go('fire_next_ae3')
    L('read_ready_ae3');token('document.readyState','window_ready_ae3');h('c3')
    L('window_ready_ae3');token('window.document.readyState','js_ret');h('c3')
    L('ready_string_ae3')
    for i,v in enumerate((b'loading',b'interactive',b'complete')):
        h('83bd'+d(LIFE)+'%02x'%i);br('85','next_phase_'+str(i))
        j('488d15','phase_'+str(i));h('b9'+d(len(v)));go('string_s')
        L('phase_'+str(i));a.raw.extend(v);L('next_phase_'+str(i))
    go('failed')
    # DOM0 replacement is independent of addEventListener registrations.
    L('property_event_ae3');eat('=');ws()
    h('488d95'+d(LISTENERS)+'8b8d'+d(HANDLER_COUNT)+'83f908');br('87')
    L('old_handler_ae3');h('85c9');br('84','new_handler_ae3')
    h('391a');br('85','handler_next_ae3')
    h('837a0401');br('85','handler_next_ae3')
    h('c70210000000')
    L('handler_next_ae3');h('4881c200040000 ffc9');go('old_handler_ae3')
    L('new_handler_ae3');token('null','property_source_ae3');go('js_end')
    L('property_source_ae3');token('function','property_arrow_ae3')
    call('parameters_j');go('property_body_ae3')
    L('property_arrow_ae3');call('parameters_j');ws();token('=>')
    L('property_body_ae3');call('block_j');h('4531c0 4531c9')
    call('save_j');h('8b85'+d(HANDLER_COUNT)+'ffc8 c1e00a c78405'+d(LISTENERS+4)+d(1)+'498d7201');go('js_end')
