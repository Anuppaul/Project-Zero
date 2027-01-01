"""Native constrained X.509 path and TLS CertificateVerify for RSA-2048."""
from layout44g import *
import json
ANCHORS=json.loads(HERE.joinpath('anchors.json').read_text())
DIRECT,CHAIN_N=0x10e0,0x10e4
CHAIN,RSIG,ISSKEY,LEAFKEY,EM,MASK,COUNTER,DB,VALU=0x5000,0x6000,0x6200,0x6300,0x6400,0x6500,0x6600,0x6640,0x6780

def rsa(a,prefix,big):
    class Slice:
        mode=''
        raw=bytearray()
        def l(self,n):
            if n in ('nc_mod_add','nc_modmul','nc_range','n_verify'):self.mode=n
            if n=='nc_sha_k':self.mode=''
            if self.mode:a.l(prefix+n)
        def h(self,s):
            if not self.mode:return
            if big:
                if self.mode=='nc_mod_add':s=s.replace('41b920000000','41b940000000').replace('41ba1f000000','41ba3f000000')
                if self.mode=='nc_modmul':
                    for x,y in [('28020000','28040000'),('20020000','20040000'),('20010000','20020000'),('b940000000','b980000000'),('b920000000','b940000000'),('83fd20','83fd40')]:s=s.replace(x,y)
                if self.mode=='nc_range':s=s.replace('ff00000080','ff01000080').replace('41ba1f000000','41ba3f000000')
                if self.mode=='n_verify':
                    for x,y in [('68020000','68040000'),('20020000','20040000'),('20010000','20020000'),('b920000000','b940000000'),('b9ca000000','b9ca010000')]:s=s.replace(x,y)
            a.h(s)
        def r(self,op,n):
            if self.mode:a.r(op,n if n=='n_sha256' else prefix+n)
    crypto.emit(Slice())

def authority(a):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def br(c,n='cert_bad'):j('0f'+c,n)
    def go(n):j('e9',n)
    def obj(t):h('b0%02x'%t);call('der')
    def si(x):h('488db5'+d(x))
    def di(x):h('488dbd'+d(x))
    def check(n):call(n);h('85c0');br('85')
    pool=[]
    def data(op,b):
        name='ca_data'+str(len(pool));pool.append((name,b));j(op,name)
    def lit(s):
        b=bytes.fromhex(s)
        h('488d86'+d(len(b))+'4c39f0');br('87')
        data('488d3d',b);h('b9'+d(len(b))+'f3a6');br('85')
    def valid(pair):
        for v,c in zip(pair,['87','82']):
            data('488d35',v.encode());di(TIME);h('6a0c59 f3a6');br(c)
    def reverse(n,dst):
        di(dst+n-1);h('b9'+d(n));call('big_reverse')
    def hashbuf(src,n,dst):
        h('488d8d'+d(src)+'ba'+d(n)+'4c8d85'+d(dst));call('n_sha256')
    L('big_reverse');h('ac 8807 48ffcf ffc9');br('85','big_reverse');h('c3')
    # Chain input is an exact DER issuer selected independently of the peer.
    # Signed policy fixes the complete DER hash, TBS span, SPKI, dates and name.
    L('x1_chain');h('4989e4 8b95'+d(CHAIN_N)+'81fa00100000');br('87')
    h('488d8d'+d(CHAIN)+'4c8d85'+d(DIGEST));call('n_sha256')
    valid(ANCHORS['valid'])
    for i,p in enumerate(ANCHORS['issuers']):
        miss='other_issuer'+str(i)
        h('81bd'+d(CHAIN_N)+d(p['size']));br('85',miss)
        data('488d35',bytes.fromhex(p['digest']));di(DIGEST);h('6a2059 f3a6');br('85',miss)
        valid(p['valid'])
        si(CHAIN+p['signature']);reverse(512,RSIG)
        h('488d8d'+d(CHAIN+p['tbs'])+'ba'+d(p['length'])+'4c8d85'+d(RSIG))
        data('4c8d0d',bytes.fromhex(ANCHORS['modulus']));check('root_n_verify')
        si(CHAIN+p['point']);reverse(256,ISSKEY)
        name=bytes.fromhex(p['subject']);assert len(name)<120
        data('488d35',name);di(ISSUER);h('b9'+d(len(name))+'f3a4 31c0 c3')
        L(miss)
    go('cert_bad')
    L('public_leaf');call('x1_chain');h('85c0');br('85','chain_exit')
    h('4989e4 488db5'+d(PLAIN)+'8b8d'+d(SIZE_SLOT)+'81f900100000');br('87')
    h('4c8d340e');obj(48);h('4c39f3');br('85')
    alg='300d06092a864886f70d01010b0500'
    h('4989f5');obj(48);h('4989df 4889de')
    lit(alg+'0382010100')
    h('488d8600010000 4c39f0');br('85')
    reverse(256,RSIG)
    h('4c89e9 4c89fa 4829ca 4c8d85'+d(RSIG)+'4c8d8d'+d(ISSKEY));check('leaf_n_verify')
    h('4c89ee 4d89fe');obj(48);lit('a003020102');obj(2);h('4889de');lit(alg)
    di(ISSUER);h('0fb64f01 83c102 488d040e 4c39f0');br('87')
    h('f3a6');br('85')
    lit('301e170d')
    for idx,cc in enumerate(('87','82')):
        h('488d460d 4c39f0');br('87')
        di(TIME);h('6a0c59 56 f3a6 5e');br(cc)
        h('4883c60c');lit('5a')
        if idx==0:lit('170d')
    obj(48);h('4889de')
    lit('30820122300d06092a864886f70d01010105000382010f003082010a0282010100')
    h('488d8600010000 4c39f0');br('87')
    reverse(256,LEAFKEY);lit('0203010001')
    obj(0xa3);h('4c39f3');br('85')
    obj(48);h('4c39f3');br('85')
    h('4531c9')
    L('extension_loop');h('4c39f6');br('84','extension_end')
    obj(48);h('4d89f7 4989de');obj(6)
    h('83f903');br('85','extra')
    h('66813e551d');br('85','extra')
    h('8a4602 4889de')
    for tag,label in [(15,'usage'),(19,'constraints'),(37,'extended'),(17,'dns')]:
        h('3c%02x'%tag);br('84',label)
    L('extra');h('4889de');obj(4);h('4889de');go('ext_finish')
    def once(bit):
        h('41f7c1'+d(bit));br('85')
        h('4181c9'+d(bit))
    L('usage');once(1);lit('0101ff04040302')
    h('488d4602 4c39f0');br('85')
    h('66813e05a0');br('84','usage_ok')
    h('66813e0780');br('85')
    L('usage_ok');h('4883c602');go('ext_finish')
    L('constraints');once(2);lit('0101ff04023000');go('ext_finish')
    L('extended');once(4)
    obj(4);h('4c39f3');br('85')
    obj(48);h('4c39f3');br('85')
    lit('06082b06010505070301');h('4c39f6');br('84','ext_finish')
    lit('06082b06010505070302');go('ext_finish')
    L('dns');once(8);obj(4);h('4c39f3');br('85')
    obj(48);h('4c39f3');br('85')
    L('next_san');h('4c39f6');br('84','ext_finish')
    obj(0x82);h('83f93f');br('87','skip_san')
    h('85c9');br('84')
    di(NAME);h('803c0f00');br('85','skip_san')
    h('f3a6');br('85','skip_san')
    h('4183c910')
    L('skip_san');h('4889de');go('next_san')
    L('ext_finish');h('4c39f6');br('85')
    h('4d89fe');go('extension_loop')
    L('extension_end');h('4183f91f');br('85')
    h('31c0')
    L('chain_exit');h('c3')
    # TLS 1.3 rsa_pss_rsae_sha256. RSIG is little-endian and DIGEST is
    # SHA256 of the server CertificateVerify input. Require a 32-byte salt.
    L('pss');h('4989e4 488d8d'+d(RSIG)+'488d95'+d(LEAFKEY));check('leaf_nc_range')
    si(RSIG);di(DB);h('6a2059 f348a5 41bd10000000')
    L('pss_square');h('488d8d'+d(DB)+'4889ca 4989c8 4c8d8d'+d(LEAFKEY));call('leaf_nc_modmul')
    h('41ffcd');br('85','pss_square')
    h('488d8d'+d(DB)+'4889ca 4c8d85'+d(RSIG)+'4c8d8d'+d(LEAFKEY));call('leaf_nc_modmul')
    si(DB);reverse(256,EM)
    h('f685'+d(EM)+'80');br('85')
    h('80bd'+d(EM+255)+'bc');br('85')
    si(EM+223);di(COUNTER);h('6a0459 f348a5 4531ed')
    L('mgf');h('4489e8 0fc8 8985'+d(COUNTER+32)+'488d8d'+d(COUNTER)+'ba24000000 4489e8 c1e005 4c8d8405'+d(MASK));call('n_sha256')
    h('41ffc5 4183fd07');br('82','mgf')
    si(EM);di(MASK);h('6a1c59')
    L('unmask');h('48ad 483107 4883c708 ffc9');br('85','unmask')
    h('80a5'+d(MASK)+'7f');di(MASK);h('31c0 b9be000000 f3ae');br('85')
    h('803f01');br('85')
    di(VALU);h('31c0 48ab');si(DIGEST);h('6a0459 f348a5');si(MASK+191);h('6a0459 f348a5')
    hashbuf(VALU,72,TEMP_CA);si(EM+223);di(TEMP_CA);h('6a2059 f3a6');br('85')
    h('31c0 c3')
    for n,blob in pool:L(n);a.raw.extend(blob)
    rsa(a,'root_',True);rsa(a,'leaf_',False)
TEMP_CA=0x6800
