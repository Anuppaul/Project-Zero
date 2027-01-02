"""Foreground-only PZFS selection, confirmation and multipart continuation bytes."""
from layout44u import *
ARM=FORM_S+32
LEFT=ARM+4
BOUND=ARM+16
PROMPT=ARM+48
BLOCK=FORM_S+4096

def boundary(h):
    h('488db5'+d(BOUND)+'6a1059 f3a4')

def hook_upload(a,n):
    h,j=a.h,a.r
    if n=='event':
        h('83f802');j('0f84','offer_u')
    if n=='publish':
        h('48be'+q(WORK+ARM)+'833e01');j('0f85','no_prompt_u')
        h('4883c630 488dbd40050000 6a0859 f348a5')
        Bytes.l(a,'no_prompt_u')
    if n=='input':
        h('85c0');j('0f88','idle')
        h('48ba'+q(WORK+ARM)+'833a01');j('0f84','confirm_u')
    if n=='failed':
        h('83bd'+d(ARM)+'02');j('0f85','no_drop_u')
        j('e8','release_u')
        Bytes.l(a,'no_drop_u')
    if n in ('from_files','load'):
        h('48b8'+q(WORK+ARM)+'c70000000000')

def attach(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n='cancel_u'):j('0f'+c,n)
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    texts=[]
    def write(s):
        name='part_u'+str(len(texts));texts.append((name,s))
        j('488d35',name);h('b9'+d(len(s))+'f3a4')
    # The UI identity page supplies the ticket, size and filename. No
    # script operation can arm this path. Only Y accepts the visible target.
    L('offer_u')
    h('83bdd003000001');br('85')
    h('83bd2004000000');br('85')
    h('48ba'+q(WORK+PENDING)+'833a00');br('85')
    h('488b8538040000 48ffc8 483d00000040');br('83')
    h('48bf'+q(WORK+PROMPT)+'31c0 6a0859 f348ab 4883ef40')
    write(b'Y send ')
    h('488db540040000 6a1459')
    L('name_u');h('ac 84c0');br('84','host_u')
    for c in b'._-':h('3c%02x'%c);br('84','safe_u')
    h('8d50d0 80fa09');br('86','safe_u')
    h('89c2 80ca20 80ea61 80fa19');br('87')
    L('safe_u');h('aa ffc9');br('85','name_u');go('cancel_u')
    L('host_u');h('83f914');br('84')
    write(b' to ')
    h('48be'+q(WORK+LAST)+'48b8'+b'https://'.hex()+'483906');br('85')
    h('4883c608 48ba'+q(WORK+PROMPT+46))
    L('copy_u');h('4839d7');br('83')
    h('ac aa 84c0');br('85','copy_u')
    h('48ba'+q(WORK+ARM)+'c70201000000 c7852802000000000000');go('refresh_ui')
    L('cancel_u');h('48ba'+q(WORK+ARM)+'c70200000000 6a0258');call('file_call');go('refresh_ui')
    L('confirm_u');h('83f815');br('85')
    h('48c7852804000000000000 55 48bd'+q(WORK))
    # Derive a per-request separator, with a fixed header-safe alphabet.
    h('0f31 48c1e220 4809d0 488dbd'+d(BOUND)+'6a1059')
    L('hex_u');h('89c2 83e20f 80fa0a');br('82','digit_u')
    h('80c207');L('digit_u');h('80c230 8817 48ffc7 48c1c804 ffc9');br('85','hex_u')
    h('488dbd'+d(FORM_S+512))
    write(b'--');boundary(h)
    write(b'\r\nContent-Disposition: form-data; name="file"; filename="')
    h('48be'+q(previous.U+0x440))
    L('filename_u');h('ac 84c0');br('84','type_u')
    h('aa');go('filename_u')
    L('type_u');write(b'"\r\nContent-Type: application/octet-stream\r\n\r\n')
    h('488d95'+d(FORM_S)+'c7828001000001030200 c78288010000'+d(FORM_S+512))
    h('4829d7 81ef00020000 89ba8c010000 48be'+q(previous.U+0x438)+'8b06 894224 8d440718 898284010000')
    h('c78290010000'+d(FORM_S+1024)+'c7829401000018000000 c7422002000000')
    h('488dbd'+d(FORM_S+1024))
    write(b'\r\n--');boundary(h);write(b'--\r\n')
    h('488db5'+d(LAST)+'488dbd'+d(LINKS)+'6a4059 f348a5 5d 31d2');go('link_child')

    # Only after TLS and prefix delivery, request successive 2 KiB file
    # slices through the ordinary authenticated file service. The UI page
    # is reused for NIC I/O, so copy one complete slice before transmitting.
    L('slice_u')
    h('55 48bd'+q(previous.U))
    L('retry_u');h('6a0158');call('file_call');h('83f8f5');br('85','read_u')
    h('6a0158 cd80');go('retry_u')
    L('read_u');h('5d 8d48ff 81f900080000');br('83','failed')
    h('2985'+d(LEFT));br('82','failed')
    h('48be'+q(previous.U+0x800))
    h('018628fcffff 89c1 898d'+d(UPLOAD+8)+'488dbd'+d(BLOCK)+'4889bd'+d(UPLOAD)+'f3a4')
    h('48bf'+q(previous.U+0x800)+'31c0 b900010000 f348ab');go('upload_next_t')
    L('release_u')
    h('c785'+d(ARM)+d(0)+'c785'+d(LEFT)+d(0)+'488dbd'+d(BLOCK)+'31c0 b900010000 f348ab')
    h('55 48bd'+q(previous.U)+'6a0258');call('file_call');h('5d c3')
    for name,s in texts:L(name);a.raw.extend(s)
