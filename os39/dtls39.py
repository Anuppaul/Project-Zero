"""DTLS 1.2 PSK-AES128-CCM full handshake and record layer, RFC 6347/6655/7627."""
from secure39 import *
T=0x1000
FLIGHT=0x900
EXPECTED=0x1600
# An unfragmented full handshake, with empty PSK hint and EMS mandatory.
HELLO=bytes.fromhex('16fefd 0000 000000000000 003e 01000032 0000 000000 000032 fefd')+bytes(32)+bytes.fromhex('00 00 0004 c0a4 00ff 0100 0004 00170000')
EXCHANGE=bytes.fromhex('16fefd 0000 000000000001 0012 10000006 0001 000000 000006 0004')+b'zero'
SWITCH=bytes.fromhex('14fefd 0000 000000000002 0001 01')
VERIFY=bytes.fromhex('16fefd 0001 000000000000 0030 0001000000000000 1400000c 0002 000000 00000c')+bytes(12+16)
LAST=EXCHANGE+SWITCH+VERIFY
SERVER=bytes.fromhex('16fefd 0000 000000000000 005d 02000051 0000 000000 000051 fefd')
OPTIONS=bytes.fromhex('c0a4 00 0009 ff01000100 00170000')
DONE=bytes.fromhex('16fefd 0000 000000000001 000c 0e000000 0001 000000 000000')
HEADER=bytes.fromhex('17fefd 0001')
assert (len(HELLO),len(LAST),len(SERVER),len(DONE))==(75,106,27,25)

def emit(a,key):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def cp(src,dst,n):h('488db5'+d(src)+'488dbd'+d(dst)+'b9'+d(n)+'f3a4')
    def literal(s,off,n):
        j('488d35','dtls_'+s);h('488dbd'+d(off)+'b9'+d(n)+'f3a4')
    def seed(label,transcript=0):
        size=len(label)
        literal(label,SEED,size)
        if transcript:
            h('488d8d'+d(T)+'ba'+d(transcript)+'4c8d85'+d(SEED+size));call('n_sha256')
        else:
            cp(T+62+14,SEED+size,32)
            cp(T+14,SEED+size+32,32)
        h('ba'+d(size+(32 if transcript else 64)));call('tls_prf')
    L('tls_begin');literal('hello',FLIGHT,75)
    # Four independent 64-bit random words. Never fall back to time or a constant.
    h('488dbd'+d(FLIGHT+27)+'ba04000000')
    L('tls_word');h('b90a000000')
    L('tls_rng');h('480fc7f0');j('0f82','tls_random')
    h('ffc9');j('0f85','tls_rng')
    h('b8ffffffff c3')
    L('tls_random');h('48ab ffca');j('0f85','tls_word')
    cp(FLIGHT+13,T,62);h('31c0 c3')
    # The parser has validated ServerHello and ServerHelloDone and appended
    # their complete DTLS handshake headers and bodies to the transcript.
    L('tls_keys')
    literal('last',FLIGHT,len(LAST))
    cp(FLIGHT+13,T+167,18)
    literal('psk',KEY,64)
    seed('extended master secret',185)
    cp(OUT,KEY,48)
    seed('key expansion')
    cp(OUT,BLOCK,40)
    seed('client finished',185)
    cp(OUT,FLIGHT+78,12)
    cp(FLIGHT+66,T+185,24)
    seed('server finished',209)
    cp(OUT,EXPECTED,12)
    h('488db5'+d(FLIGHT+45)+'6a1859 31d2');call('tls_ccm')
    # The master secret, pads, seed, premaster and intermediate hashes expire here.
    h('488dbd'+d(KEY)+'b980000000 31c0 f348ab c3')
    L('tls_confirm')
    h('488db5'+d(FLIGHT)+'6a1859 6a015a');call('tls_ccm')
    h('85c0');j('0f85','tls_bad')
    # The handshake header is public. Compare all twelve verify_data bytes.
    h('488dbd'+d(FLIGHT+21));j('488d35','dtls_finished')
    h('6a0c59 f3a6');j('0f85','tls_bad')
    h('488b07 483385'+d(EXPECTED)+'8b5708 3395'+d(EXPECTED+8)+'4809d0')
    j('0f85','tls_bad')
    h('31c0 c3')
    L('tls_bad');h('b8ffffffff c3')
    # The outgoing counter includes the epoch in the top sixteen bits.
    L('tls_send')
    h('488b4560 4889c2 48c1ea30 83fa01');j('0f85','tls_bad')
    h('48ffc0 48894560 48ffc8 480fc8 488985'+d(FLIGHT+3)+'488985'+d(FLIGHT+13))
    h('c785'+d(FLIGHT)+'17fefd00 8b4d50 8d4118 66c1c008 668985'+d(FLIGHT+11))
    h('488db580000000 488dbd'+d(FLIGHT+21)+'f3a4')
    h('488db5'+d(FLIGHT)+'8b4d50 31d2');j('e9','tls_ccm')
    for name,b in [('hello',HELLO),('last',LAST),('finished',VERIFY[21:33]),
                   ('psk',b'\0\x10'+bytes(16)+b'\0\x10'+key+bytes(28))]:
        L('dtls_'+name);a.raw.extend(b)
    for name in ['extended master secret','key expansion','client finished','server finished']:
        L('dtls_'+name);a.raw.extend(name.encode('ascii'))
