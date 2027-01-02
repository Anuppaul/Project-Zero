"""Native Files approvals and a document-owned background multipart job."""
from layout44ab import *
ARM=FORM_S+32
LEFT=ARM+4
JOB=ARM+8
TOTAL_V=ARM+12
BOUND=ARM+16
COUNT_V=ARM+32
NEXT_V=ARM+36
CURSOR=ARM+40
STOP_V=ARM+44
PROMPT=ARM+48
PARTS=FORM_S+1024
TAIL_V=FORM_S+2048
BLOCK=FORM_S+4096
FULL=TAIL_V
LENGTH=FULL+400
PAGE=LENGTH+4
MORE=PAGE+4
READ_ONLY=MORE+4

def boundary(h):
    h('488db5'+d(BOUND)+'6a1059 f3a4')

def hook_upload(a,n):
    h,j=a.h,a.r
    if n=='event':
        h('83f802');j('0f84','offer_u')
    if n=='publish':
        h('48be'+q(WORK+ARM)+'833e00');j('0f84','no_prompt_u')
        h('4883c630 488dbd40050000 6a0859 f348a5')
        Bytes.l(a,'no_prompt_u')
    if n=='input':
        h('85c0');j('0f88','idle')
        h('48ba'+q(WORK+ARM)+'833a00');j('0f85','confirm_u')
        Bytes.l(a,'keys_v')
    if n in ('fetch_next','load','from_files','close'):
        h('50 52 56 57 48ba'+q(WORK+ARM)+'833a00');j('0f84','clean_v'+n)
        if n!='from_files':
            h('6a0258');j('e8','file_call')
        h('48bf'+q(WORK+ARM)+'31c0 b9'+d((BLOCK+2048-ARM)//8)+'f348ab')
        Bytes.l(a,'clean_v'+n)
        h('5f5e5a58')

def attach(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n='cancel_u'):j('0f'+c,n)
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    from input44ab import CONTROL,MULTIPLE,TARGET,PRE,POST,BEFORE,AFTER,SLICE_W
    texts=[]
    def write(s):
        name='part_u'+str(len(texts));texts.append((name,s))
        j('488d35',name);h('b9'+d(len(s))+'f3a4')
    def state():h('49ba'+q(WORK+ARM))
    from selection44ab import PICK
    L('offer_u')
    h('83bdd003000001');br('85')
    h('83bd2004000000');br('85')
    h('488b8538040000 48ffc8 483d00000040');br('83')
    state();h('41833a05');br('84','add_v')
    h('4531c0 41833a06');br('85','plain_w')
    h('4d8b82'+d(CONTROL-ARM))
    L('plain_w');h('4c89d7 31c0 6a1059 f348ab 41c7420c18000000')
    h('0f31 48c1e220 4809d0 498d7a10 6a1059')
    L('hex_u');h('89c2 83e20f 80fa0a');br('82','digit_u')
    h('80c207');L('digit_u');h('80c230 8817 48ffc7 48c1c804 ffc9');br('85','hex_u')
    h('55 48bd'+q(WORK)+'48c7c6faffffff');call('js_entry');h('5d 85c0');br('85')
    L('add_v');h('55 48bd'+q(WORK)+'48c7c6f2ffffff');call('js_entry')
    h('5d 85c0');br('85');go('refresh_ui')

    L('confirm_u')
    h('833a02');br('84','busy_v')
    h('833a01');br('84','decision_v')
    h('833a05');br('84','cancel_u')
    h('c70200000000');go('keys_v')
    L('busy_v');h('83f801');br('85','keys_v')
    h('c7422c01000000');go('refresh_ui')
    L('decision_v');h('83f818');br('85','send_v')
    h('83ba'+d(MULTIPLE-ARM)+'00');br('84','refresh_ui')
    h('6a0358');call('file_call');h('85c0');br('85')
    state();h('41c70205000000');go('files')
    L('cancel_u');state();h('41c70200000000 6a0258');call('file_call');go('refresh_ui')
    L('send_v');h('83f801');br('84')
    h('83f831');br('84','turn_z')
    h('83f819');br('85','approve_z')
    L('turn_z');h('4189c0 55 48bd'+q(WORK)+'48c7c6f1ffffff');call('js_entry');h('5d');go('refresh_ui')
    L('approve_z');h('83ba'+d(MORE-ARM)+'00');br('85','refresh_ui')
    h('83f813 0f94c1 0fb6c9 898a'+d(READ_ONLY-ARM));br('84','reserve_z')
    h('83f81f');br('85','ordinary_send_y')
    L('reserve_z')
    h('55 48bd'+q(WORK)+'48c7c6f5ffffff');call('js_entry');h('5d 85c0');br('85')
    go('queued_send_y')
    L('ordinary_send_y');h('83f815');br('85')
    h('c782'+d(PICK-ARM)+d(0))
    L('queued_send_y')
    # Allocate a Fetch task using the same 17-slot queue and scheduler.
    h('48bb'+q(WORK+FIRST)+'6a1159')
    L('slot_v');h('833b00');br('84','job_v')
    h('4881c300080000 ffc9');br('85','slot_v');go('cancel_u')
    L('job_v');state()
    h('4889df 31c0 b900010000 f348ab 48be'+q(WORK+TARGET+8))
    L('skip_host_v');h('ac 3c2f');br('85','skip_host_v')
    h('48ffce 488d7b40 b022 aa 31c9')
    L('path_v');h('ac 84c0');br('84','quote_v')
    h('3c22');br('84')
    h('aa ffc1');go('path_v')
    L('quote_v');h('b022 aa ffc1 894b1c c7838001000001030100 418b420c 898384010000')
    h('488dbb88010000 418b82'+d(PRE-ARM)+'85c0');br('84','suffix_w')
    h('fe8382010000 c707'+d(BEFORE)+'894704 4883c708')
    L('suffix_w');h('c707'+d(AFTER)+'418b82'+d(POST-ARM)+'894704')
    h('48bf'+q(WORK+SERIAL)+'ff07 8b07 894304 ff4708 c70304000000')
    h('4183ba'+d(READ_ONLY-ARM)+'00');br('84','queue_z')
    h('c70302000000')
    L('queue_z');h('48b8'+q(WORK)+'4829c3 41895a08 41c70202000000 41c7422c00000000')
    h('498d7a30 4183ba'+d(READ_ONLY-ARM)+'00');br('84','upload_z')
    write(b'Reading for page / Esc to cancel\0');go('refresh_ui')
    L('upload_z');write(b'Uploading files 000% /  Esc to cancel\0');go('refresh_ui')

    # Start each part with a fresh supervisor-selected file and offset.
    L('next_file_v')
    h('8b85'+d(NEXT_V)+'3b85'+d(COUNT_V));br('83','normal_span_u')
    h('ff85'+d(NEXT_V)+'c1e008 488d9c05'+d(PARTS)+'53 55 48bd'+q(previous.U))
    h('48c7852804000000000000 6a0458');call('file_call')
    h('5d 5b 3b4304');br('85','failed')
    h('8985'+d(LEFT)+'8b03 8985'+d(UPLOAD+8)+'4883c308 48899d'+d(UPLOAD));go('upload_next_t')
    # File reads without a network job use one supervisor slice per turn.
    L('local_read_z');h('4889bd'+d(FETCH_END)+'83bd'+d(STOP_V)+'00');br('85','read_error_z')
    h('83bd'+d(LEFT)+'00');br('85','local_slice_z')
    h('8b85'+d(NEXT_V)+'3b85'+d(COUNT_V));br('83','close_z')
    h('ff85'+d(NEXT_V)+'c1e008 488d9c05'+d(PARTS)+'53 55 48bd'+q(previous.U))
    h('48c7852804000000000000 6a0458');call('file_call')
    h('5d 5b 3b4304');br('85','read_error_z')
    h('8985'+d(LEFT))
    L('local_slice_z');h('55 48bd'+q(previous.U)+'6a0158');call('file_call')
    h('5d 83f8f5');br('84','yield_z')
    h('8d48ff 81f900080000');br('83','read_error_z')
    h('2985'+d(LEFT));br('82','read_error_z')
    h('8985'+d(SLICE_W)+'48be'+q(previous.U+0x800)+'018628fcffff 89c1 488dbd'+d(BLOCK))
    call('take_z')
    L('yield_z');h('488bbd'+d(FETCH_END));go('returned_x')
    L('read_error_z');h('8b85'+d(ACTIVE)+'c744051801000000')
    L('close_z');h('8b85'+d(ACTIVE)+'488d5c0500');go('finish_v')
    L('slice_u')
    h('55 48bd'+q(previous.U)+'6a0158');call('file_call');h('5d 83f8f5');br('85','read_u')
    h('c785'+d(NET_STEP)+d(3));go('pause_q')
    L('read_u');h('8d48ff 81f900080000');br('83','failed')
    h('8985'+d(SLICE_W)+'2985'+d(LEFT));br('82','failed')
    h('48be'+q(previous.U+0x800)+'018628fcffff 89c1 898d'+d(UPLOAD+8)+'488dbd'+d(BLOCK)+'4889bd'+d(UPLOAD))
    call('take_z');go('upload_next_t')
    L('take_z');h('f3a4')
    h('48bf'+q(previous.U+0x800)+'31c0 b900010000 f348ab')
    h('8b85'+d(LANE)+'8947fc 48c7c6f4ffffff');call('js_entry');h('c3')

    L('finish_v');h('48c7c6f3ffffff');call('js_entry')
    h('53 55 48bd'+q(previous.U)+'6a0258');call('file_call');h('5d 5b')
    h('488dbd'+d(BLOCK)+'31c0 b900010000 f348ab 488dbd'+d(PROMPT))
    h('83bd'+d(READ_ONLY)+'00');br('84','sent_z')
    h('c785'+d(ARM)+d(3)+'c70301000000 837b1800');br('85','stopped_z')
    write(b'Files shared with page\0');go('done_z')
    L('stopped_z');write(b'Read stopped\0')
    L('done_z');h('488bbd'+d(FETCH_END));go('ordinary_task_z')
    L('sent_z');h('837b1800');br('85','failure_v')
    h('c785'+d(ARM)+d(3));write(b'Upload complete\0');go('settled_v')
    L('failure_v');h('c785'+d(ARM)+d(4));write(b'Upload stopped\0');go('settled_v')
    for name,s in texts:L(name);a.raw.extend(s)
