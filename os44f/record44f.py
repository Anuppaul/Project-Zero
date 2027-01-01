"""TLS 1.2 AES-128-GCM records and SHA-256 based PRF."""
from layout44f import *
from secure39 import EXP,KEY,SEED,OUT,IPAD,OPAD,A
H=0x1a00
CTR=H+16
TAG=CTR+16
AAD=TAG+16
LENS=AAD+16
SIZE=LENS+16
OPEN=SIZE+4
SEQ=SIZE+8

def primitives(a):
    # Resize only the public exponent path of R31-N for 384-byte RSA.
    class Wide:
        mode=''
        raw=a.raw
        def l(self,n):
            if n in ('nc_mod_add','nc_modmul','nc_range','n_verify','nc_sha_k'):self.mode=n
            a.l(n)
        def h(self,s):
            if self.mode=='nc_mod_add':
                s=s.replace('41b920000000','41b930000000').replace('41ba1f000000','41ba2f000000')
            if self.mode=='nc_modmul':
                for old,new in [('28020000','28030000'),('20010000','a0010000'),('20020000','20030000'),('b920000000','b930000000'),('b940000000','b960000000'),('83fd20','83fd30')]:s=s.replace(old,new)
            if self.mode=='nc_range':
                s=s.replace('ff00000080','7f01000080').replace('41ba1f000000','41ba2f000000')
            if self.mode=='n_verify':
                for old,new in [('68020000','68030000'),('20010000','a0010000'),('20020000','20030000'),('b920000000','b930000000'),('b9ca000000','b94a010000')]:s=s.replace(old,new)
            a.h(s)
        def r(self,op,n):a.r(op,n)
    crypto.emit(Wide())
    # Only the PRF and the expanded-key AES round function are needed.
    class Extract:
        enabled=True
        def l(self,n):
            if n=='tls_ccm':self.enabled=False
            if n=='ccm_aes':self.enabled=True
            if self.enabled:a.l(n)
        def h(self,s):
            if self.enabled:a.h(s)
        def r(self,op,n):
            if self.enabled:a.r(op,n)
    secure39.emit(Extract())

def records(a):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def br(c,n):j('0f'+c,n)
    def go(n):j('e9',n)
    def load(off):h('f30f6f85'+d(off))
    def store(off):h('f30f7f85'+d(off))
    # Caller supplies the record type at RECORD, nonce at RECORD+5 on
    # input, plaintext or ciphertext at RECORD+13, and byte count at SIZE.
    L('protect');h('53 4154 4155 4156 4157 8b85'+d(SIZE)+'3d00400000');br('87','rec_bad')
    h('66c1c008 668985'+d(AAD+11)+'66c785'+d(AAD+13)+'0000 c685'+d(AAD+15)+'00')
    h('488b85'+d(SEQ)+'480fc8 488985'+d(AAD)+'668b85'+d(RECORD)+'668985'+d(AAD+8)+'8a85'+d(RECORD+2)+'8885'+d(AAD+10))
    h('488b85'+d(SEQ)+'480fc8 83bd'+d(OPEN)+'00');br('85','server_key')
    h('488985'+d(RECORD+5)+'488db5'+d(CKEY));go('rounds')
    L('server_key');h('488db5'+d(SKEY))
    L('rounds')
    h('f30f6f06 8b4610 8985'+d(CTR)+'488b85'+d(RECORD+5)+'488985'+d(CTR+4)+'c785'+d(CTR+12)+'00000001')
    store(EXP)
    for i,r in enumerate([1,2,4,8,16,32,64,128,27,54]):
        h('660f3adfc8%02x 660f70c9ff 660f6fd0'%r)
        h('660f73fa04 660fefc2 660f73fa04 660fefc2 660f73fa04 660fefc2 660fefc1')
        store(EXP+16*(i+1))
    h('660fefc0');call('ccm_aes');store(H)
    load(CTR);call('ccm_aes');store(TAG)
    h('8b9d'+d(SIZE)+'488dbc1d'+d(RECORD+13)+'f30f6f07');store(NONCE)
    h('31c0 48ab 48ab 83bd'+d(OPEN)+'00');br('85','authenticate')
    call('ctr_xor')
    h('488dbc1d'+d(RECORD+13)+'31c0 48ab 48ab')
    L('authenticate')
    h('4531c0 4531c9 488db5'+d(AAD));call('ghash')
    h('488db5'+d(RECORD+13)+'4189dd')
    L('auth_next');h('4585ed');br('8e','auth_len')
    call('ghash');h('4883c610 4183ed10');go('auth_next')
    L('auth_len');h('488db5'+d(LENS)+'6a6858 480fc8 488906 8d04dd00000000 480fc8 48894608');call('ghash')
    h('490fc8 490fc9 4c3185'+d(TAG)+'4c318d'+d(TAG+8)+'83bd'+d(OPEN)+'00');br('85','check_tag')
    load(TAG);h('f30f7f841d'+d(RECORD+13));go('rec_ok')
    L('check_tag')
    load(TAG);h('660f7485'+d(NONCE)+'660fd7c0 3dffff0000');br('85','rec_bad')
    call('ctr_xor')
    L('rec_ok');h('48ff85'+d(SEQ)+'31c0');go('rec_return')
    L('rec_bad');h('6aff58')
    L('rec_return');h('415f415e415d415c5b c3')
    L('ctr_xor')
    h('4531e4')
    L('ctr_loop');h('4139dc');br('83','ctr_done')
    h('8b85'+d(CTR+12)+'0fc8 ffc0 0fc8 8985'+d(CTR+12))
    load(CTR);call('ccm_aes')
    h('f3420f6f8c25'+d(RECORD+13)+'660fefc1 f3420f7f8425'+d(RECORD+13)+'4183c410');go('ctr_loop')
    L('ctr_done');h('c3')
    # 128 fixed iterations per block, mask-select the GCM reduction.
    L('ghash')
    h('488b06 480fc8 4c31c0 488b5608 480fca 4c31ca 4531c0 4531c9')
    h('4c8b95'+d(H)+'490fca 4c8b9d'+d(H+8)+'490fcb b980000000 49bf00000000000000e1')
    L('gbit')
    h('4801d2 4811c0 4819ff 4989fe 4c21d7 4d21de 4931f8 4d31f1')
    h('49d1ea 49d1db 4819ff 4c21ff 4931fa ffc9');br('85','gbit')
    h('c3')
