"""R44-D compositor, local clipped box, text and raster commands only."""
from layout44d import *
import surface44 as old
from surface44 import DESC,FONT,CANVAS


def draw(a):
    h,j,L=a.h,a.r,a.l
    def br(cc,n='nextcmd'):j('0f'+cc,n)
    def go(n):j('e9',n)
    # RBX current, R12 frozen header, R13 window, R14D y, R15D x.
    # Local stack: count, w, h, y first, y end, radius, pixel base, scale.
    L('display')
    h('53 4154 4155 4156 4157 4883ec40 418b44243c 3d00020000');br('87','finishd')
    h('890424 48bb'+q(SNAP))
    L('command');h('833b01');br('82')
    h('833b03');br('87')
    h('448b7b04 4181ff80020000');br('83')
    h('4183c704 418b4510 83e80a 4429f8');br('86')
    h('8b4b0c 85c9');br('84')
    h('81f980020000');br('87')
    h('39c8 0f47c1 89442404 8b4310 85c0');br('84')
    h('3d00002000');br('87')
    h('89442408 448b7308 4181fe00002000');br('87')
    h('418b442418 3dffff0000');br('87')
    h('6bc01e 4129c6 4181fe4a010000');br('8d')
    h('4489f0 31c9 f7d8 0f48c1 8944240c b94a010000 4429f1 3b4c2408 0f474c2408 894c2410 39c8');br('83')
    h('8b4318 833b02');br('84','type_text')
    h('833b03');br('85','radius')
    # Validate the source rectangle and atlas end in 64 bits.
    for off in ['18','1c']:
        h('8b43'+off+'ffc8 3dff0f0000');br('87')
    h('8b4318 0faf431c c1e002 8b5314 4801d0 483d'+d(CAP));br('87')
    h('48b8'+q(SNAP+0x10000)+'4801d0 4889442418 8b4320')
    L('radius');h('8b4b0c 3b4b10 0f474b10 d1e9 39c8 0f47c1 89442414');go('drawrows')
    L('type_text')
    h('83f80b');br('82')
    h('83f820');br('87')
    h('837b1040');br('87')
    h('8b4b1c 85c9');br('84')
    h('83f94c');br('87')
    h('48bf'+q(DESC)+'c74708c0030000 c7470c36000000 c7471406000000')
    h('8b4314 894710 8b4320 894718 8b4308 31d2 6a1e5e f7f6 ffc0')
    h('413b442414');br('84','focus_text')
    h('413b842488000000');br('85','textnormal')
    L('focus_text');h('c74718f3f4e100 c7471046331200')
    L('textnormal');h('894f1c 894f20 894f24 57 4883c728 488d7328 f3a4 5f 48b8'+q(FONT)+'ffd0')
    h('c744241400000000')
    # Q16 subpixel increments. Limit both taps to the glyph canvas.
    h('b800002000 31d2 f77318 89442420')
    L('drawrows');h('448b4c240c')
    L('dy');h('438d0431 83c046 69c080020000 4401f8 4c8d5c8500 4531d2')
    h('833b02');br('84','textrow')
    h('833b03');br('85','shaperow')
    h('4489c8 f7631c f77310 0faf4318 488b742418 488d3486')
    L('shaperow');h('8b4310 ffc8 4429c8 4439c8 410f47c1 89442424')
    L('dx');h('8b430c ffc8 4429d0 4439d0 410f47c2 89c7 8b4c2414 29c1');br('86','inside')
    h('8b542414 2b542424');br('86','inside')
    h('0fafc9 0fafd2 01d1 8b542414 0fafd2 39d1');br('87','nextx')
    L('inside');h('833b03');br('84','bitmap')
    h('8b4314 3b7b1c');br('82','edge')
    h('8b542424 3b531c');br('83','stamp')
    L('edge');h('8b4320');go('stamp')
    L('bitmap');h('4489d0 f76318 f7730c 8b0486 89c2 c1ea18 81faff000000');br('84','stamp')
    h('85d2');br('84','nextx')
    # Per-channel straight alpha with nearest integer division by 255.
    h('660fefed 660f6ec0 660f60c5 f3430f7e0c93 660f60cd')
    h('f20f70d0ff 660fefdb 660f74db 660f71d308 660ff9da')
    h('660fd5c2 660fd5cb 660ffdc1 660f74db 660f71f30f 660f71d308')
    h('660ffdc3 660f6fd0 660f71d208 660ffdc2 660f71d008 660f67c5 660f7ec0')
    L('stamp');h('43890493')
    L('nextx');h('41ffc2 443b542404');br('82','dx');go('nexty')

    L('textrow')
    h('4489c8 0faf442420 c1e810 83c005 83f834');br('87','nexty')
    h('69c0000f0000 48be'+q(CANVAS)+'4801c6')
    L('textpixel');h('4489d0 0faf442420 c1e810 83c009 3dbe030000');br('87','nexty')
    h('488d1486 f30f7e02 f30f7e8a000f0000 660fe0c1 660f6fc8 660f73d120 660fe0c1 660f7ec0')
    # Synthetic one-source-pixel emboldening with the adjacent coverage.
    h('837b2400');br('84','decoration')
    h('660f7ec9 394b20');br('84','decoration')
    h('394320 0f44c1')
    L('decoration');h('837b7c02');br('85','textstore')
    h('4489ca 2b5318 83fa03');br('85','textstore')
    h('443b5378');br('83','textstore')
    h('8b4314')
    L('textstore');h('43890493 41ffc2 443b542404');br('82','textpixel')
    L('nexty');h('41ffc1 443b4c2410');br('82','dy')
    L('nextcmd');h('4881c380000000 ff0c24');br('85','command')
    L('finishd');h('4883c440 415f 415e 415d 415c 5b c3')


chrome=old.surface
def surface():
    class Painter(Bytes):
        def l(self,n):
            super().l(n)
            if n=='paper':
                self.h('41837c243c00')
                self.r('0f84','legacy_doc')
                self.r('e8','display')
                self.r('e9','thumb44d')
                super().l('legacy_doc')
        def h(self,s):
            if 'skiprow' in self.labels and 'thumb44d' not in self.labels and s=='418b4510 05'+d(-7):
                self.l('thumb44d')
            super().h(s)
        def finish(self):
            draw(self)
            return super().finish()
    with patch.object(old,'Bytes',Painter):
        return chrome()
