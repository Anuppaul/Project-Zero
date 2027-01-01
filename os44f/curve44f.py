"""P-256 arithmetic for TLS 1.2 client key agreement and ECDSA verification."""
from layout44f import *
P=0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
N=0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
GX=0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296
GY=0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5
B=0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
X,Y,Z,QX,QY,D,AX,AY,AZ=range(0,288,32)
T,U,V,W,J,K,H,I,M,O,F,G,C=range(288,704,32)
SCALAR,POINT,ANSWER,R,S,HASH,PUB=0x400,0x420,0x460,0x4a0,0x4c0,0x4e0,0x500
def curve(a):
    h,L,j=a.h,a.l,a.r
    def go(n):j('e9',n)
    def call(n):j('e8',n)
    def br(c,n='curve_bad'):j('0f'+c,n)
    def ptr(op,x):h(op+d(x))
    def op(n,dst,x,y):
        ptr('488dbd',dst);ptr('488db5',x);ptr('488d95',y);call(n)
    def mul(o,x,y):op('fmul',o,x,y)
    def add(o,x,y):op('fadd',o,x,y)
    def sub(o,x,y):op('fsub',o,x,y)
    def sq(o,x):mul(o,x,x)
    def cp(src,dst,count=4):h('488db5'+d(src)+'488dbd'+d(dst)+'6a%02x59 f348a5'%count)
    def put(n,dst,count=4):j('488d35',n);h('488dbd'+d(dst)+'6a%02x59 f348a5'%count)
    def test(x):h('488b85'+d(x)+'480b85'+d(x+8)+'480b85'+d(x+16)+'480b85'+d(x+24))
    def field(n):
        j('4c8d3d',n)
        h('498d7728 488dbd'+d(F)+'6a0c59 f348a5')
    # Montgomery product on four little-endian limbs. R15 points to the
    # modulus and the reduction constant. Products allow aliased outputs.
    L('fmul');h('53 4883ec30 4989d0 4531c9 31c0')
    for k in range(6):h('48894424%02x'%(8*k))
    L('fm_outer');h('4f8b14c8')
    for phase in range(2):
        if phase:h('4c8b1424 4d0faf5720')
        h('31db')
        for i in range(4):
            off='%02x'%(i*8)
            h('4c89d0 '+('49f767' if phase else '48f766')+off+'48034424'+off+'4883d200 4801d8 4883d200 4889d3')
            if not phase or i:h('48894424%02x'%(8*(i-phase)))
        h('48035c2420 488b442428 4883d000')
        if phase:h('48895c2418 4889442420 48c744242800000000')
        else:h('48895c2420 4889442428')
    h('41ffc1 4183f904');br('82','fm_outer');go('freduce')
    L('fadd');h('53 4883ec30 31c0')
    for i in range(4):
        s='%02x'%(8*i)
        h('488b5e'+s+'48135a'+s+'48895c24'+s)
    h('4883d000 4889442420')
    L('freduce');h('488b442420 f8')
    for i in range(4):
        s='%02x'%(8*i)
        h('488b5c24'+s+'491b5f'+s+'48895f'+s)
    h('4883d800')
    for i in range(4):
        s='%02x'%(8*i)
        h('488b47'+s+'480f424424'+s+'488947'+s)
    h('4883c430 5b c3')
    L('fsub');h('f8')
    for i in range(4):
        s='%02x'%(8*i);h('488b46'+s+'481b42'+s+'488947'+s)
    h('4819c0 31c9 4989c2')
    for i in range(4):
        s='%02x'%(8*i)
        h('498b47'+s+'4c21d0 4801c8 0f92c1 480147'+s+'4883d100')
    h('c3')
    # Inverse by the fixed public exponent m-2. F, G and C contain
    # R-squared, Montgomery one and the public exponent respectively.
    L('inverse');cp(G,M);h('41beff000000')
    L('exponent');sq(M,M)
    h('4c0fa3b5'+d(C));br('83','exp_next')
    mul(M,M,O)
    L('exp_next');h('41ffce');br('89','exponent');h('c3')
    L('normal');put('unit',O);h('c3')
    L('affine');test(Z);br('84')
    cp(Z,O);call('inverse');sq(T,M);mul(X,X,T);mul(T,T,M);mul(Y,Y,T);cp(G,Z);h('c3')
    L('check_xy')
    for x in [QX,QY]:
        ptr('488db5',x);call('range');br('83')
        mul(x,x,F)
    sq(T,QX);mul(T,T,QX);add(U,QX,QX);add(U,U,QX);sub(T,T,U)
    put('curve_b',U);add(T,T,U);sq(U,QY);sub(T,T,U);test(T);br('85')
    h('c3')
    L('range')
    h('f8')
    for i in range(4):
        s='%02x'%(8*i);h('488b46'+s+'491b47'+s)
    h('c3')
    L('double')
    # Jacobian doubling for a = -3.
    sq(T,Z);sq(U,Y);mul(V,X,U);sub(W,X,T);add(J,X,T);mul(K,W,J)
    add(W,K,K);add(W,W,K);add(J,Y,Z);sq(Z,J);sub(Z,Z,T);sub(Z,Z,U)
    sq(X,W);add(V,V,V);add(V,V,V);sub(X,X,V);sub(X,X,V)
    sub(V,V,X);mul(Y,W,V);sq(U,U);add(U,U,U);add(U,U,U);add(U,U,U);sub(Y,Y,U)
    h('c3')
    L('mixed')
    sq(T,Z);mul(U,QX,T);mul(V,T,Z);mul(V,V,QY)
    sub(H,U,X);sub(I,V,Y);sq(T,H);mul(J,H,T);mul(K,X,T)
    sq(AX,I);sub(AX,AX,J);sub(AX,AX,K);sub(AX,AX,K)
    sub(U,K,AX);mul(AY,U,I);mul(V,Y,J);sub(AY,AY,V);mul(AZ,Z,H)
    # Select the affine input when the accumulator is infinity.
    test(Z)
    for src,dst in [(QX,AX),(QY,AY),(G,AZ)]:
        for i in range(0,32,8):
            h('488b85'+d(dst+i)+'480f4485'+d(src+i)+'488985'+d(dst+i))
    h('c3')
    L('scalar')
    h('4889ef 31c0 6a0c59 f348ab 41beff000000')
    L('ladder');call('double');call('mixed')
    h('4c0fa3b5'+d(D))
    for i in range(0,96,8):h('488b85'+d(i)+'480f4285'+d(AX+i)+'488985'+d(i))
    h('41ffce');br('89','ladder');h('c3')
    L('curve_mul')
    h('4989e4');field('order');cp(SCALAR,D);test(D);br('84')
    ptr('488db5',D);call('range');br('83')
    field('prime');cp(POINT,QX,8);call('check_xy');call('scalar');call('affine')
    call('normal');mul(ANSWER,X,O);mul(ANSWER+32,Y,O);h('31c0 c3')
    L('curve_verify')
    h('4989e4');field('order')
    for pos in (R,S):
        test(pos);br('84')
        ptr('488db5',pos);call('range');br('83')
    mul(O,S,F);call('inverse');mul(0x560,HASH,M);mul(0x580,R,M)
    field('prime');cp(PUB,QX,8);call('check_xy')
    cp(0x580,D);call('scalar');call('affine');cp(X,0x5a0,8)
    put('generator',QX,8);cp(0x560,D);call('scalar')
    cp(0x5a0,QX,8);call('mixed');test(H);br('85','use_sum')
    test(I);br('85');call('double');go('sum_ok')
    L('use_sum');cp(AX,X,12)
    L('sum_ok');call('affine');call('normal');mul(T,X,O)
    field('order');sub(U,T,R);test(U);br('85')
    h('31c0 c3')
    L('curve_bad');h('4c89e4 6aff58 c3')
    def number(x):a.raw.extend(x.to_bytes(32,'little'))
    for label,m in [('prime',P),('order',N)]:
        L(label);number(m);h(q(-pow(m,-1,1<<64)%(1<<64)))
        for v in ((1<<512)%m,(1<<256)%m,m-2):number(v)
    L('unit');number(1)
    L('curve_b');number((B<<256)%P)
    L('generator');number((GX<<256)%P);number((GY<<256)%P)
