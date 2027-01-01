"""Bounded X.509 profile for a directly trusted RSA-3072 issuer and P-256 leaf."""
from layout44f import *
from curve44f import PUB
ISSUER=0x3000
ROOT_FROM=ISSUER+128
ROOT_TO=ROOT_FROM+16
def cert(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n='cert_bad'):j('0f'+c,n)
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    def obj(tag):h('b0%02x'%tag);call('der')
    def skip(tag):obj(tag);h('4889de')
    def lit(s):
        data=bytes.fromhex(s)
        label='asn_'+str(len(table))
        table.append((label,data))
        h('488d86'+d(len(data))+'4c39f0');br('87')
        j('488d3d',label);h('b9'+d(len(data))+'f3a6');br('85')
    table=[]
    # Cursor RSI and exclusive end R14. Return body in RSI and end in RBX.
    L('der')
    h('488d5602 4c39f2');br('87')
    h('3806');br('85')
    h('0fb64e01 4889d6 80f980');br('82','short_der')
    h('4c39f6');br('83')
    h('80f981');br('85','two_der')
    h('0fb60e 48ffc6 81f980000000');br('82');go('short_der')
    L('two_der')
    h('80f982');br('85')
    h('488d5602 4c39f2');br('87')
    h('0fb70e 66c1c108 4889d6 81f900010000');br('82')
    L('short_der');h('488d1c0e 4c39f3');br('87');h('c3')
    L('certificate')
    h('4989e4 488db5'+d(PLAIN)+'448b9d'+d(SIZE_SLOT)+'4e8d341e')
    obj(48);h('4c39f3');br('85')
    h('4989f5');obj(48);h('4989df 4889de')
    alg='300d06092a864886f70d01010b0500'
    lit(alg+'0382018100')
    h('488d8680010000'+'4c39f0');br('85')
    # TLS signatures are big endian. R31-N accepts little-endian integers.
    h('488dbd'+d(SIG+383)+'b980010000')
    L('sigrev');h('ac 8807 48ffcf ffc9');br('85','sigrev')
    h('4c89e9 4c89fa 4829ca 4c8d85'+d(SIG)+'4c8d8d'+d(MOD));call('n_verify')
    h('85c0');br('85')
    h('4c89ee 4d89fe');obj(48);lit('a003020102');skip(2);lit(alg)
    h('488dbd'+d(ISSUER)+'0fb64f01 83c102 83f97f');br('87')
    h('488d040e 4c39f0');br('87')
    h('f3a6');br('85')
    lit('301e170d')
    for n,cc in [(ROOT_FROM,'87'),(ROOT_TO,'82')]:
        h('56 488db5'+d(n)+'488dbd'+d(TIME)+'6a0c59 f3a6 5e');br(cc)
    for idx,cc in enumerate(('87','82')):
        h('488d460d 4c39f0');br('87')
        h('488dbd'+d(TIME)+'6a0c59 56 f3a6 5e');br(cc)
        h('4883c60c');lit('5a')
        if not idx:lit('170d')
    skip(48)
    lit('3059301306072a8648ce3d020106082a8648ce3d03010703420004')
    h('488d4640 4c39f0');br('87')
    h('488dbd'+d(PUB));call('reverse32');call('reverse32')
    obj(0xa3);h('4c39f3');br('85')
    obj(48);h('4c39f3');br('85')
    # Critical basic constraints and key usage, then serverAuth.
    lit('300c0603551d130101ff04023000 300e0603551d0f0101ff040403020780 30130603551d25040c300a06082b06010505070301')
    for oid in ('0e','23'):
        obj(48);lit('0603551d'+oid);h('4889de')
    obj(48);h('4c39f3');br('85')
    lit('0603551d11')
    for tag in (4,48,0x82):
        obj(tag);h('4c39f3');br('85')
    h('83f93f');br('87')
    h('85c9');br('84')
    h('488dbd'+d(NAME)+'803c0f00');br('85')
    h('f3a6');br('85')
    h('31c0 c3')
    L('cert_bad');h('4c89e4 6aff58 c3')
    L('reverse32')
    for i in range(4):h('488b46%02x 480fc8 488947%02x'%(8*i,24-8*i))
    h('4883c620 4883c720 c3')
    for n,data in table:L(n);a.raw.extend(data)
SIZE_SLOT=0x10f0
