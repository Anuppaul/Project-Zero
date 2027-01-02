"""One stale-only, origin-bound Fetch representation per profile.
Wire data is serialized without pointers or document-relative offsets.
The final bank SHA-256 covers this slot along with the previous rows."""
from layout44af1 import *
DISK=SAVED_COOKIES+32+15*512
SIZE=BANK_SIZE-32-(DISK-LOCAL)
STAGE=TEMP_S+0x2400
assert SIZE==448 and STAGE+SIZE<LONG
# magic, zero-padded host[32], path[64], eleven u16 lengths biased
# by one (zero means absent), two reserved bytes, packed payload.
DATA=124
MAGIC=b'ZC01'.hex()
def durable(a):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def br(c,n='js_ret'):j('0f'+c,n)
    def go(n):j('e9',n)
    L('drop_ac');h('81bd'+d(DISK)+MAGIC);br('85')
    h('50 51 57 488dbd'+d(DISK)+'31c0 6a3859 f348ab');call('flush_t')
    h('5f5958 c3')
    # No XHR, streaming or credentials. Read eligibility is already
    # established by start_ab. Require a loaded profile and bounded key.
    L('key_ac');h('31c0 80bd'+d(CACHE_FLAGS)+'01');br('85')
    h('83bb7c01000000');br('85')
    h('41837a143f');br('87')
    h('4c8d8d'+d(STAGE)+'4c89cf 6a3859 f348ab 41c701'+MAGIC)
    h('498d7904 488db5'+d(NAME)+'6a2059')
    L('host_ac');h('ac aa 84c0');br('84','key_path_ac')
    h('ffc9');br('85','host_ac')
    h('31c0 c3')
    L('key_path_ac');h('418b4a14 488d7341 498d7924 f3a4 6a0158 c3')
    L('compare_ac');call('key_ac');h('85c0');br('84')
    h('4c89ce 488dbd'+d(DISK)+'6a6459 f3a6 0f94c0 c3')
    L('retire_ac');call('compare_ac');h('85c0');br('84');go('drop_ac')
    L('save_ac');h('41837c242400');br('8e')
    call('key_ac');h('85c0');br('84')
    h('498d797c 4531c0')
    L('write_ac');h('4183f80a');br('84','body_ac')
    h('438b448404 85c0');br('88');br('84','skip_ac')
    h('488db405'+d(STRINGS));go('piece_ac')
    L('body_ac');h('498d74242c')
    L('piece_ac');h('ad 89c1 488d140f 4c29ca 81fa'+d(SIZE));br('87')
    h('ffc0 664389444164 f3a4')
    L('skip_ac');h('41ffc0 4183f80b');br('82','write_ac')
    h('4c89ce 488dbd'+d(DISK)+'6a3859 f348a5');go('flush_t')
    # Check all lengths before reserving a new immutable representation.
    L('restore_ac');call('compare_ac');h('85c0');br('84','miss_ab')
    h('4c8d8d'+d(DISK)+'664183797402');br('82','miss_ab')
    h('664183797800');br('84','miss_ab')
    h('31d2 31c9')
    L('sizes_ac');h('410fb7444964 85c0');br('84','next_size_ac')
    h('ffc8 01c2')
    L('next_size_ac');h('ffc1 83f90b');br('82','sizes_ac')
    h('81fa'+d(SIZE-DATA));br('87','miss_ab')
    h('8d4258 8b8d'+d(HIGH)+'01c1 81f9'+d(LONG_END-LONG));br('87','miss_ab')
    h('53');call('reserve_x')
    # RBX is the start of a zeroed region. Store the ten string
    # records first, followed by the 44-byte descriptor and body.
    h('4889df 498d717c 4531c0 4989db 4901d3 410fb74178 ffc8 4929c3 4983c328 41c703c8000000')
    h('4c89d8 4829e8 2d'+d(STRINGS-44)+'41894208')
    L('read_ac');h('430fb74c4164 85c9');br('84','skip_read_ac')
    h('4889f8 4829e8 2d'+d(STRINGS)+'4389448304 ffc9 89c8 ab f3a4')
    L('skip_read_ac');h('41ffc0 4183f80a');br('82','read_ac')
    h('410fb74978 ffc9 498d7b2c 89c8 ab f3a4 5b');go('miss_ab')
