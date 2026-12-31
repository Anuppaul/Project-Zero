"""Extend the Ring 3 CPU renderer with a damage-clipped desktop plane."""
import paint36
from records import VIEW2
from controls import DIGITS
from registry_abi import q,d

LOWER=[
'00000e010f110f','10101e1111111e','00000f1010100f','01010f1111110f',
'00000e111f100e','0609081c080808','00000f110f010e','10101e11111111',
'04000c0404040e','0200060202120c','10101214181412','0c04040404040e',
'00001a15151515','00001e11111111','00000e1111110e','00001e111e1010',
'00000f110f0101','00001619101010','00000f100e011e','08081c08080906',
'0000111111110f','00001111110a04','0000111115150a','0000110a040a11',
'000011110f010e','00001f0204081f']
GLYPHS={**dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ',paint36.FONT)),**dict(zip('abcdefghijklmnopqrstuvwxyz',LOWER)),
        **dict(zip('0123456789',DIGITS)),'.':'00000000000606','-':'0000001f000000','/':'01010204081010',
        ':':'00040400040400','_':'0000000000001f','+':'0004041f040400','>':'00100804081000',
        '<':'00010204020100','?':'0e110102040004','!':'04040404040004',' ':'00000000000000',
        '|':'04040404040404',',':'00000000000408','=':'00001f001f0000'}
GLYPHS.update({
    '"':'0a0a0a00000000','#':'0a0a1f0a1f0a0a','$':'040f140e051e04','%':'18190204081303',
    '&':'0c12140815120d',"'":'04040800000000','(':'02040808080402',')':'08040202020408',
    '*':'0004150e150400',';':'00040400040408','@':'0e11171517100e','[':'0e08080808080e',
    '\\':'10100804020101',']':'0e02020202020e','^':'040a1100000000','`':'08040200000000',
    '{':'02040408040402','}':'08040402040408','~':'00000815020000'})
assert set(GLYPHS)==set(map(chr,range(32,127))) and all(len(x)==14 for x in GLYPHS.values())
def worker(Bytes,fault=False):
    class Extended(Bytes):
        def l(self,n):
            super().l(n)
            if n=='present':self.r('e8','overlay')
        def finish(self):
            overlay(self)
            return super().finish()
    return paint36.worker(Extended,fault)
def overlay(a):
    h,j,L=a.h,a.r,a.l
    def br(c,n):j('0f'+c,n)
    def go(n):j('e9',n)
    # 32 immutable 64-byte rows. R12 = current row. R13D = string offset.
    L('overlay');h('49bc'+q(VIEW2))
    L('item');h('410fb7442400 410fb7542402 410fb74c2404 410fb7742406 458b442408')
    h('85c9');br('84','next_item')
    j('e8','fill')
    h('4531ed 410fb75c2400 83c308 410fb76c2406 41bb01000000 41807c240f00');br('84','scale')
    h('41ffc3')
    L('scale');h('416bc307 29c5');br('82','next_item')
    h('d1ed 410fb7442402 01c5')
    L('char');h('430fb6442c10 85c0');br('84','gap')
    h('83e820 83f85e');br('86','glyph')
    h('b81f000000')
    L('glyph');h('6bc007');j('4c8d15','ascii');h('4901c2 55')
    h('6a07')
    L('scan');h('410fb602 50 53 6a05')
    L('dot');h('f744241010000000');br('84','blankdot')
    h('89d8 89ea 4489d9 4489de 458b44240c 4181e0ffffff00');j('e8','fill')
    L('blankdot');h('4401db d1642410 48ff0c24');br('85','dot')
    h('4883c408 5b 58 4401dd 49ffc2 48ff0c24');br('85','scan')
    h('4883c408 5d');L('gap');h('416bc307 01c3 41ffc5 4183fd30');br('82','char')
    L('next_item');h('4983c440 48b8'+q(VIEW2+2048)+'4939c4');br('82','item')
    h('c3')
    L('ascii');h(''.join(GLYPHS.get(chr(i),GLYPHS['?']) for i in range(32,127)))
