"""Pinned CPL3 compositor. XRGB8888 fills clipped to the dirty rectangle."""
from records import SDK,WORK,STACK
from scene36 import VIEW,PIX
from registry_abi import U,d,q
# 5x7 capital glyphs, row masks. Bit 4 is the left edge.
FONT=[
'0e11111f111111','1e11111e11111e','0f10101010100f','1e11111111111e',
'1f10101e10101f','1f10101e101010','0f10101311110f','1111111f111111',
'0e04040404040e','0702020212120c','11121418141211','1010101010101f',
'111b1515111111','11191513111111','0e11111111110e','1e11111e101010',
'0e11111115120d','1e11111e141211','0f10100e01011e','1f040404040404',
'1111111111110e','11111111110a04','1111111515150a','11110a040a1111',
'11110a04040404','1f01020408101f']
def worker(Bytes,fault=False):
    a=Bytes();h,L,j=a.h,a.l,a.r
    def br(cc,n):j('0f'+cc,n)
    def call(n):j('e8',n)
    def jump(n):j('e9',n)
    # R15 immutable scene, R14 output, R13 current window, R12 z cursor.
    # EAX,EDX,ECX,ESI = x,y,width,height. R8D=color.
    def rect(x,y,w,t,color):
        h('b8'+d(x)+'ba'+d(y)+'b9'+d(w)+'be'+d(t)+'41b8'+d(color));call('fill')
    def local(x,y,w,t,color):
        h('418b4508 05'+d(x)+'418b550c 81c2'+d(y))
        if w<=0:h('418b4d10 81c1'+d(w))
        else:h('b9'+d(w))
        if t<=0:h('418b7514 81c6'+d(t))
        else:h('be'+d(t))
        if color is not None:h('41b8'+d(color))
        call('fill')
    # Scrub all private staging pages on entry and restart.
    for address,size in ((STACK-0x200000,0x200000),(WORK,0xb0000)):
        h('48bf'+q(address)+'31c0 b9'+d(size//8)+'f3 48ab')
    h('49bf'+q(VIEW)+'49be'+q(PIX))
    L('again');h('48bf'+q(U)+'48ff4740 31c9 6a015a 6a3058cd80 4885c0');br('8e','again')
    h('41837f040e');br('87','bad')
    for off,hi in [(24,640),(28,480)]:
        h('418b47'+f'{off:02x}'+'3d'+d(hi));br('87','bad')
        h('413b47'+f'{off-8:02x}');br('86','bad')
    rect(0,0,640,480,0x102138)
    h('41837f3000');br('84','draw')
    h('0f0b' if fault else '6a0258cd80 0f0b')
    L('draw')
    rect(0,0,640,30,0x192f47);rect(0,29,640,1,0x305069)
    rect(14,9,12,12,0x62dbc0);rect(17,12,6,6,0x192f47)
    j('488d3d','brand');h('b822000000 ba0b000000');call('label')
    j('488d3d','desk');h('b802020000 ba0b000000');call('label')
    h('4531e4')
    L('next');h('453b6704');br('83','present')
    h('430fb6442720 83f802');br('82','bad')
    h('83f810');br('83','bad')
    h('41ffc4 c1e008 4d8d2c07 49837d0000');br('84','bad')
    local(6,6,0,0,0x091524)
    local(0,0,0,0,0x526981)
    h('41b844394e00 418b451c 413b07');br('85','title')
    h('41b866593000')
    L('title');local(1,1,-2,26,None)
    local(9,10,7,7,0x70dfc3)
    h('498d7d20 418b4508 83c018 418b550c 83c20a');call('label')
    h('458b4518');local(1,27,-2,-28,None)
    h('31db')
    L('paint')
    h('486bfb18 498d7c3d30 837f1400');br('84','ordinary')
    h('4989e3 48bc'+q(STACK)+'4153 4153 48b8'+q(SDK)+'ffd0 5c');jump('skip')
    L('ordinary');h('8b07 8b5704 8b4f08 8b770c 448b4710')
    h('458b4d10 4183e908 4129c1');br('86','skip')
    h('4439c9 410f47c9 458b4d14 4183e920 4129d1');br('86','skip')
    h('4439ce 410f47f1 41034508 83c004 4103550c 83c21c');call('fill')
    L('skip');h('ffc3 83fb08');br('82','paint');jump('next')
    L('present');h('498b5f08 31c9 6a015a 6a3158cd80 4885c0');br('84','again')
    h('4883f8f5');br('84','again')
    L('bad');h('0f0b')
    # Unsigned half-open intersection with the trusted frame damage.
    L('fill');h('01c1 01d6 413b4710 410f424710 413b5714 410f425714')
    h('413b4f18 410f474f18 413b771c 410f47771c 29c1');br('86','done')
    h('29d6');br('86','done')
    h('69d280020000 01d0 498d3c86 4489c0 41b980020000 4129c9 41c1e102')
    L('row');h('51 f3ab 59 4c01cf ffce');br('85','row')
    L('done');h('c3')
    # Fixed maximum label length. Blank, unsupported and zero bytes are spaces.
    L('label');h('53 55 4154 4155 4889fd 4189c4 4189d5 31db')
    L('letter');h('0fb6441d00 83e841 83f819');br('87','blank')
    h('6bc007');j('4c8d15','font');h('4901c2 4531db')
    L('glyphrow');h('410fb602 50 4152 4153 31ff')
    L('col');h('f744241010000000');br('84','space')
    h('57 418d043c 438d541d00 b901000000 be01000000 41b8f7f3ea00');call('fill');h('5f')
    L('space');h('d1642410 ffc7 83ff05');br('82','col')
    h('415b 415a 58 49ffc2 41ffc3 4183fb07');br('82','glyphrow')
    L('blank');h('4183c407 ffc3 83fb0c');br('82','letter')
    h('415d415c5d5bc3')
    L('brand');a.raw.extend(b'PROJECT ZERO')
    L('desk');a.raw.extend(b'NATIVE DESK ')
    L('font');h(''.join(FONT))
    result=a.finish()
    assert len(result)<=3840
    return result
