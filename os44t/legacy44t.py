"""Read-only import of valid R44-S localStorage when both new banks are blank."""
from layout44t import *

def legacy(a,work,dest):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def br(c,n='vault_fail'):j('0f'+c,n)
    def go(n):j('e9',n)
    h('b8'+d(15360)+'b920000000 498d97'+d(work));call('cat_read');h('4885c0');br('85')
    h('4531e4 4531ed')
    for i in (0,1):
        skip='legacy_skip_t'+str(i)
        h('498d9f'+d(work+8192*i)+'48b8'+b'PZSTORE1'.hex()+'483903');br('85',skip)
        h('4c396308');br('86',skip)
        h('4889d9 ba'+d(8160)+'4d8d87'+d(work+16384));call('n_sha256')
        h('488db3e01f0000 498dbf'+d(work+16384)+'6a0459 f348a7');br('85',skip)
        h('4c8b6308 4989dd');L(skip)
    h('4d85ed');br('85','legacy_rows_t')
    h('498dbf'+d(work)+'31c0 b900080000 f348af');br('85');go('vault_ok')
    # The old format has just 15 rows, each bounded by 512 bytes.
    L('legacy_rows_t');h('498d5d20 498dbf'+d(dest+36)+'41be0f000000')
    L('legacy_row_t');h('0fb60b 85c9');br('84','legacy_next_t')
    h('ffc9 83f93c');br('87')
    h('0fb75302 81fa2c010000');br('87')
    h('807b4700');br('85')
    h('8d440a48 410187'+d(dest+32)+'ab 89c8 ab 488d7308 51 6a0859 f348a5 59')
    h('488db398000000 f3a4 89d1 488db3d4000000 f3a4')
    L('legacy_next_t');h('4881c300020000 41ffce');br('85','legacy_row_t')
    go('vault_ok')
