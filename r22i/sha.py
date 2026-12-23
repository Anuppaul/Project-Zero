"""Direct scalar SHA-256 instruction bytes; constant packing and rel32 only."""
import pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22d2'))
from resolver import Image
IV=(0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19)
K=(
0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2)
def imm(n):return struct.pack('<I',n).hex()
def sha256():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
    # hash(data RDI, length RSI, destination RDX), return 0/-1.
    h('4885ff');z('bad');h('4885d2');z('bad');h('4881fe00001000');j('0f87','bad')
    h('4889f8 4801f0');j('0f82','bad');h('4889d0 4883c020');j('0f82','bad')
    # W[64] at 0; hash state at 256; pad at 288; working at 416.
    h('53 55 4154 4155 4156 4157 4881ecc8010000 4889e3 4989fc 4989f5 4989d6 4989f7')
    j('488d35','iv');h('488dbb00010000 b908000000 fc f3a5')
    L('blocks');h('4983fd40');j('0f82','pad')
    h('4c89e7');call('compress');h('4983c440 4983ed40');j('e9','blocks')
    L('pad');h('488dbb20010000 31c0 b910000000 fc f348ab')
    h('488dbb20010000 4c89e6 4c89e9 f3a4 c60780')
    h('4c89f8 48c1e003 480fc8 4983fd38');j('0f83','two')
    h('48898358010000 488dbb20010000');call('compress');j('e9','output')
    L('two');h('48898398010000 488dbb20010000');call('compress')
    h('488dbb60010000');call('compress')
    L('output');h('31c9')
    L('out.loop');h('8b848b00010000 0fc8 4189048e ffc1 83f908');j('0f82','out.loop')
    h('31c0 4881c4c8010000 415f 415e 415d 415c 5d 5b c3')
    L('bad');h('b8ffffffff c3')
    # Compress one block at RDI, workspace RBX. All other callee-saved preserved.
    L('compress');h('31c9')
    L('load');h('8b048f 0fc8 89048b ffc1 83f910');j('0f82','load')
    L('expand')
    # s0=ror7(W[t-15]) xor ror18 xor shr3
    h('8b448bc4 89c2 89c6 c1c807 c1ca12 c1ee03 31d0 31f0')
    # s1=ror17(W[t-2]) xor ror19 xor shr10
    h('8b548bf8 89d7 4189d0 c1ca11 c1cf13 41c1e80a 31fa 4431c2 01d0')
    h('03448bc0 03448be4 89048b ffc1 83f940');j('0f82','expand')
    h('488db300010000 488dbba0010000 b908000000 fc f3a5 31c9');j('488d15','constants')
    L('round')
    # T1: Sigma1(E), Ch(E,F,G), H, K[t], W[t].
    h('8b83b0010000 89c6 89c7 c1c806 c1ce0b c1cf19 31f0 31f8')
    h('8bb3b0010000 89f7 23b3b4010000 f7d7 23bb b8010000 31fe 01f0'.replace(' ',''))
    h('0383bc010000 03048a 03048b 4189c0')
    # T2: Sigma0(A), Maj(A,B,C).
    h('8b83a0010000 89c6 89c7 c1c802 c1ce0d c1cf16 31f0 31f8')
    h('8bb3a0010000 89f7 23b3a4010000 33bba4010000 23bba8010000 31fe 01f0')
    # Shift working variables; E = D+T1; A=T1+T2.
    for dst,src in ((444,440),(440,436),(436,432)):
        h('8bb3'+imm(src)+' 89b3'+imm(dst))
    h('8bb3ac010000 4401c6 89b3b0010000')
    for dst,src in ((428,424),(424,420),(420,416)):
        h('8bb3'+imm(src)+' 89b3'+imm(dst))
    h('4401c0 8983a0010000 ffc1 83f940');j('0f82','round')
    h('31c9')
    L('accum');h('8b848ba0010000 01848b00010000 ffc1 83f908');j('0f82','accum')
    h('c3')
    L('iv');a.b.extend(struct.pack('<8I',*IV))
    L('constants');a.b.extend(struct.pack('<64I',*K))
    return a.finish()
if __name__=='__main__':
    p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'sha256.bin';p.write_bytes(sha256());print(len(sha256()))
