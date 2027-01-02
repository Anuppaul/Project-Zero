"""Native multipart form preparation and file-payload progress accounting."""
from layout44ae4 import *
from attach44ae4 import ARM,BOUND,PROMPT,TOTAL_V,JOB
CONTROL=ARM+128
MULTIPLE=CONTROL+8
TARGET=FORM_S+2560
KEY=CONTROL+80
PRE=KEY+48
POST=PRE+4
SIZE_W=PRE+8
DONE_W=PRE+12
SLICE_W=PRE+16
DIRTY=PRE+20
BEFORE=FORM_S+6144
AFTER=FORM_S+12800
assert AFTER+6400<REQUEST_S and DIRTY+4<FORM_S+384

def inputs(a):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def br(c,n='refuse_w'):j('0f'+c,n)
    def go(n):j('e9',n)
    def literal(b):
        for i in range(len(b)//8):
            h('48b8'+b[8*i:8*i+8].hex()+'48ab')
        for v in b[len(b)//8*8:]:h('b0%02x aa'%v)
    # RBP points at WORK. R8 carries the clicked action or zero for Files.
    # Validate the effective endpoint and snapshot fields before prompting.
    from selection44ae4 import IDENTIFIER
    L('prepare_w');h('c785'+d(IDENTIFIER)+d(0)) ;h('4152 4154 4155 4156 4157 53 4989e7')
    h('488dbd'+d(CONTROL)+'31c0 6a1759 f348ab')
    h('c785'+d(MULTIPLE)+d(1)+'c785'+d(KEY)+b'file'.hex())
    h('488db5'+d(LAST)+'48b8'+b'https://'.hex()+'483906');br('85')
    h('488dbd'+d(TARGET)+'6a0859 f3a4 4989f9')
    L('authority_w');h('488dbd'+d(TARGET+255)+'4939f9');br('83')
    h('ac 3c21');br('82')
    h('418801 49ffc1 3c2f');br('85','authority_w')
    h('4989f2 4d85c0');br('84','copy_path_w')
    h('448bad'+d(ACTION_N-SCAN)+'4183fd30');br('87')
    h('458b6004 4585e4');br('84')
    h('4539ec');br('87')
    h('4489e0 ffc8 c1e006 488d9c05'+d(ACTIONS-SCAN)+'833b04');br('85')
    h('488b7328 4885f6');br('84')
    h('8b06 0d20202020 3d706f7374');br('85')
    h('8a46ff 384604');br('85')
    h('488b7330 4885f6');br('84')
    h('488b4338 4829f0 4883f813');br('85')
    for i,v in enumerate(b'multipart/form-data'):
        h('8a46%02x 0c20 3c%02x'%(i,v));br('85')
    h('488b7308 4885f6');br('84','copy_path_w')
    h('488b5310 4839d6');br('84','copy_path_w')
    h('803e2f');br('85')
    h('48ffc6 4839d6');br('84','target_end_w')
    h('803e2f');br('84')
    go('path_char_w')
    L('copy_path_w');h('4c89d6 488d95'+d(LAST+64))
    L('path_char_w');h('4839d6');br('83','target_end_w')
    h('ac 84c0');br('84','target_end_w')
    h('4939f9');br('83')
    h('3c21');br('82')
    h('3c7e');br('87')
    for c in b'"#<>\\:':h('3c%02x'%c);br('84')
    h('418801 49ffc1');go('path_char_w')
    L('target_end_w');h('41c60100 488dbd'+d(AFTER)+'4d85c0');br('84','trailer_w')
    h('498b7018 4885f6');br('84','ordinary_input_y')
    h('488dbd'+d(IDENTIFIER+4)+'31c9')
    L('id_byte_y');h('ac 3c20');br('86','id_end_y')
    for ch in b'\"\x27>':h('3c%02x'%ch);br('84','id_end_y')
    h('83f91f');br('83','ordinary_input_y')
    h('aa ffc1');go('id_byte_y')
    L('id_end_y');h('898d'+d(IDENTIFIER))
    L('ordinary_input_y');h('418b4028 8985'+d(MULTIPLE)+'488dbd'+d(BEFORE)+'4531f6 488d9d'+d(ACTIONS-SCAN))
    L('control_w');h('4539ee');br('83','controls_end_w')
    h('44396304');br('85','advance_w')
    h('833b05');br('85','field_w')
    h('4c39c3');br('85')
    h('488dbd'+d(KEY));call('field_name_w');h('c60700 488dbd'+d(AFTER));go('advance_w')
    L('field_w');h('833b02');br('84','text_field_w')
    h('833b06');br('85','advance_w')
    L('text_field_w');h('48837b0800');br('84','advance_w')
    h('488db5'+d(BEFORE)+'488d95'+d(PRE)+'4c39c3');br('82','room_w')
    h('488db5'+d(AFTER)+'488d95'+d(POST));literal(b'\r\n')
    L('room_w');h('4889f8 4829f0 483d00180000');br('87')
    h('56 52');literal(b'--');h('488db5'+d(BOUND)+'6a1059 f3a4')
    literal(b'\r\nContent-Disposition: form-data; name="')
    call('field_name_w');literal(b'"\r\n\r\n')
    h('833b06');br('84','hidden_w')
    h('4489f0 c1e006 488db405'+d(VALUES)+'8b0e 4883c604');go('value_w')
    L('hidden_w');h('488b7330 488b4b38 4829f1')
    L('value_w');h('4883f92f');br('87')
    h('f3a4 5a 5e 4c39c3');br('83','count_w')
    literal(b'\r\n')
    L('count_w');h('4889f8 4829f0 8902')
    L('advance_w');h('4883c340 41ffc6');go('control_w')
    L('controls_end_w');h('8b85'+d(PRE)+'0385'+d(POST)+'0185'+d(TOTAL_V))
    L('trailer_w');literal(b'\r\n--');h('488db5'+d(BOUND)+'6a1059 f3a4');literal(b'--\r\n')
    h('8385'+d(POST)+'18 31c0');go('input_done_w')
    L('refuse_w');h('6aff58')
    L('input_done_w');h('4c89fc 5b 415f415e415d415c415a c3')
    L('field_name_w');h('488b7308 4885f6');br('84')
    h('488b4b10 4829f1 488d41ff 4883f827');br('87')
    L('field_char_w');h('ac 3c20');br('82')
    h('3c7e');br('87')
    for ch in b'"\\':h('3c%02x'%ch);br('84')
    h('aa ffc9');br('85','field_char_w')
    h('c3')

    # Charge a slice only after its last TLS record was accepted by the NIC.
    L('progress_w');h('83bd'+d(ARM)+'02');br('85','js_ret')
    h('8b85'+d(ACTIVE)+'3b85'+d(JOB));br('85','js_ret')
    h('83bd'+d(UPLOAD+8)+'00');br('85','js_ret')
    h('31c0 8785'+d(SLICE_W)+'85c0');br('84','js_ret')
    h('0185'+d(DONE_W)+'8b85'+d(DONE_W)+'486bc064 31d2 8b8d'+d(SIZE_W)+'48f7f1')
    h('488dbd'+d(PROMPT+16)+'6a0a59 31d2 f7f1 80c230 885702 31d2 f7f1 80c230 885701 0430 aa')
    h('c785'+d(DIRTY)+d(1)+'c3')
