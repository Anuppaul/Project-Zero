"""Literal x86-64 TLS 1.2 PRF, AES-128 and CCM. RBP addresses private scratch."""
from struct import pack
def d(i):return pack('<I',i&0xffffffff).hex()
# P_SHA256. PRF key zero-extended to 64 bytes, seed up to 96, output 64.
KEY=0x1200
SEED=0x1260
OUT=0x1300
A=0x1240
IPAD=0x1400
OPAD=0x1500
EXP=0x1800
B0=0x1900
AAD=B0+16
CTR=B0+32
TAG=B0+48
DATA=0x2000
BLOCK=0x1940
CIV=BLOCK+32

def emit(a):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def cp(src,dst,n):h('488db5'+d(src)+'488dbd'+d(dst)+'b9'+d(n)+'f3a4')
    # EDX=seed length. Keep the two SHA-256 pads and the running A(i)
    # separate from the result and the seed. RBX, R12..15 preserved.
    L('tls_prf')
    h('53 4154 4155 4189d4 31db')
    L('tls_pads')
    h('8b841d'+d(KEY)+'3536363636 89841d'+d(IPAD)+'356a6a6a6a 89841d'+d(OPAD))
    h('83c304 83fb40');j('0f82','tls_pads')
    h('488db5'+d(SEED)+'4489e3 4c8dad'+d(A));call('tls_hmac')
    for i in range(2):
        if i:
            h('488db5'+d(A)+'bb20000000 4c8dad'+d(A));call('tls_hmac')
        h('488db5'+d(A)+'418d5c2420 4c8dad'+d(OUT+i*32));call('tls_hmac')
    h('415d 415c 5b c3')
    L('tls_hmac')
    h('488dbd'+d(IPAD+64)+'89d9 f3a4 488d8d'+d(IPAD)+'8d5340 4c8d85'+d(OPAD+64));call('n_sha256')
    h('488d8d'+d(OPAD)+'ba60000000 4d89e8');j('e9','n_sha256')

    # CCM with 12-byte nonce, L=3, 16-byte authentication tag, 13-byte AAD.
    # RSI=DTLS header, ECX=plaintext count (1..512), EDX=1 to open.
    # Caller retains exclusive ownership of the frame until authentication.
    L('tls_ccm')
    h('53 4154 4155 4156 4989f4 4189cd 4189d6')
    h('8d41ff 3dff010000');j('0f87','ccm_invalid')
    h('488dbd'+d(DATA)+'31c0 b940000000 f348ab 498d742415 4489e9 488dbd'+d(DATA)+'f3a4')
    h('4489f0 c1e004 f30f6f8405'+d(BLOCK)+'f30f7f85'+d(EXP))
    for i,r in enumerate([1,2,4,8,16,32,64,128,27,54]):
        h('660f3adfc8%02x 660f70c9ff 660f6fd0'%r)
        h('660f73fa04 660fefc2 660f73fa04 660fefc2 660f73fa04 660fefc2 660fefc1')
        h('f30f7f85'+d(EXP+16*(i+1)))
    h('c685'+d(B0)+'7a 428b84b5'+d(CIV)+'8985'+d(B0+1))
    h('498b44240d 488985'+d(B0+5)+'4489e8 0fc8 c1e808 8985'+d(B0+13))
    cp(B0,CTR,13)
    h('c685'+d(CTR)+'02 c785'+d(CTR+13)+'00000000')
    h('66c785'+d(AAD)+'000d 498b442403 488985'+d(AAD+2))
    h('418b0424 8985'+d(AAD+10)+'4489e8 0fc8 c1e808 8985'+d(AAD+12))
    # length in AAD bytes 13..14, byte 12 is the low DTLS version.
    h('410fb6442402 8885'+d(AAD+12))
    h('4585f6');j('0f84','ccm_mac')
    call('ccm_ctr')
    # Drop the CTR keystream beyond the actual final plaintext byte.
    h('4a8dbc2d'+d(DATA)+'31c0 b910000000 f3aa')
    L('ccm_mac')
    h('f30f6f85'+d(B0));call('ccm_aes')
    h('660fef85'+d(AAD));call('ccm_aes')
    h('31db')
    L('ccm_chain');h('660fef841d'+d(DATA));call('ccm_aes')
    h('83c310 4439eb');j('0f82','ccm_chain')
    h('660f6fc8 c685'+d(CTR+15)+'00 f30f6f85'+d(CTR));call('ccm_aes')
    h('660fefc1 f30f7f85'+d(TAG)+'4585f6');j('0f85','ccm_check')
    h('f3430f7f442c15');call('ccm_ctr');j('e9','ccm_release')
    L('ccm_check')
    h('f3430f6f4c2c15 660f74c1 660fd7c0 3dffff0000');j('0f85','ccm_invalid')
    L('ccm_release')
    h('488db5'+d(DATA)+'498d7c2415 4489e9 f3a4 31c0');j('e9','ccm_end')
    L('ccm_invalid');h('b8ffffffff')
    L('ccm_end');h('415e 415d 415c 5b c3')
    L('ccm_ctr');h('31db')
    L('ccm_part')
    h('fe85'+d(CTR+15)+'f30f6f85'+d(CTR));call('ccm_aes')
    h('660fef841d'+d(DATA)+'f30f7f841d'+d(DATA)+'83c310 4439eb');j('0f82','ccm_part')
    h('c3')
    L('ccm_aes')
    h('660fef85'+d(EXP))
    for i in range(1,10):h('660f38dc85'+d(EXP+16*i))
    h('660f38dd85'+d(EXP+160)+'c3')
