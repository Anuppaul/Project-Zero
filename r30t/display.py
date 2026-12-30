"""External byte layout for the native composition display view."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image,imm

def body():
    a=Image()
    h,L,j=a.h,a.label,a.rel
    def bad(cc):j('0f'+cc,'invalid')
    # state/size, callback descriptor/size, output/capacity bytes.
    h('4885ff');bad('84')
    h('4881fe14080000');bad('85')
    h('4889f84801f0');bad('82')
    h('4885d2');bad('84')
    h('4883f920');bad('85')
    h('4989d24901ca');bad('82')
    # Callback descriptor's 4qwords are trusted, stable ABI objects.
    h('48833a00');bad('84')
    h('48837a0800');bad('84')
    h('4c8b52104d85d2');bad('84')
    h('4983c220');bad('82')
    h('48837a1820');bad('85')
    h('4981f920000300');bad('87')
    h('4d85c9');j('0f85','destination')
    h('4d85c0');bad('85')
    j('e9','stage')
    L('destination');h('4d85c0');bad('84')
    h('4d89c24d01ca');bad('82')
    # Reject output aliases with direct input spans. Pointed-to assets must
    # follow the trusted immutable table contract of ID 290.
    for tag,head in [('state','4889f8480514080000'),('descriptor','4889d04883c020'),('shaper','488b42104883c020')]:
        h(head)
        h('4939c0');j('0f83','clear'+tag)
        h({'state':'4939fa','descriptor':'4939d2','shaper':'4c3b5210'}[tag]);bad('87')
        L('clear'+tag)
    L('stage')
    h('53 55 4154 4155 4156 4157 4881ec28420400')
    h('4989fc 4989d5 4d89c6 4d89cf')
    # Private validation copy at +0x40. ID288 authenticates state and
    # grapheme positions by cancellation on copy; source stays unchanged.
    h('fc 488d7c2440 4c89e6 b914080000 f3a4')
    h('488d7c2440 be02000000 31d2 31c9 4531c0 4531c9 41ff5500')
    h('4885c0');j('0f88','done')
    # Retain exact validated source lengths and indices.
    h('418b0424 89442420 418b442404 89442418 418b44240c 8944241c')
    
    # selection min/max from committed offsets, using two originals
    h('418b442408 8b4c2418 89c2 39c8 0f47c1 0f42d1 89442410 89542414')
    # staged output header at 0x12900, fully initialized.
    h('488dbc2400290100 31c0 b908000000 f3ab')
    h('8b442420 0344241c 89842400290100')
    h('8b442418 89842404290100 418b542408 89942408290100')
    h('c784240c290100ffffffff c7842410290100ffffffff 31db')
    h('837c241c00');j('0f85','pending')
    # No preedit: one entire committed run to keep contextual kerning.
    h('4c89e7 4883c714 8b742420 31c0 89442408 8944240c 89442434')
    j('e8','run')
    h('4885c0');j('0f88','done')
    j('e9','publish')
    L('pending')
    # Preedit inserted at the committed caret. Header uses display offsets.
    h('8b442418 8984240c290100 0344241c 89842410290100')
    h('8b442418 4103442410 89842404290100')
    h('418b542408 3b542418');j('0f82','anchor')
    j('0f84','collapse_anchor')
    h('0354241c');j('e9','anchor')
    L('collapse_anchor');h('89c2')
    L('anchor');h('89942408290100')
    # Prefix before preedit (empty admitted).
    h('4c89e7 4883c714 8b742418 31c0 89442408 8944240c 89442434')
    j('e8','run');h('4885c0');j('0f88','done')
    # Pending run, independent styling boundaries.
    h('498dbc2414040000 8b74241c 8b442418 89442408 c744240c01000000 c744243400000000')
    j('e8','run');h('4885c0');j('0f88','done')
    # Committed suffix following preedit.
    h('8b442418 498d7c0414 8b742420 29c6 89442434 0344241c 89442408 c744240c00000000')
    j('e8','run');h('4885c0');j('0f88','done')
    L('publish')
    h('899c2414290100 89d8 c1e005 83c020')
    h('4d85f6');j('0f84','done')
    h('4c39f8');j('0f87','space')
    h('89c1 488db42400290100 4c89f7 f3a4')
    L('done');h('4881c428420400 415f 415e 415d 415c 5d 5b c3')
    L('space');h('48c7c0e4ffffff');j('e9','done')
    L('invalid');h('48c7c0eaffffff c3')
    # Private run: caller frame is 8 bytes above the return address.
    # Call ID290 with raw buffer at +0x900; its 3072*24-byte extent is exact.
    L('run')
    h('4883ec08 498b5510 498b4d18 4c8d842410090000 41b9000c0000 41ff5508')
    h('4883c408 4885c0');j('0f88','return')
    h('483d000c0000');j('0f87','badrun')
    h('89c5 8d0418 3d00180000');j('0f87','badrun')
    h('85ed');j('0f84','return')
    # Raw pointer, destination pointer from glyph count. Scratch flags are
    # translated into output record alongside source range.
    h('488db42408090000 89d8 c1e005 488dbc0408290100 4883c720')
    L('glyph')
    h('f30f6f06 f30f7f07 8b4610 8b5614 8b4c2414 448b442418 85c9')
    j('0f85','offset')
    # Selection determined before display expansion, in committed coordinates.
    h('448b4c243c 4401c8 4401ca 448b54241c 4539d0');j('0f83','restore')
    h('4439d0');j('0f83','restore')
    h('4439c2');j('0f86','restore')
    h('83c902')
    L('restore');h('8b4610 8b5614')
    L('offset');h('448b442410 4401c0 4401c2')
    h('894710 895714 894f18 c7471c00000000')
    h('4883c618 4883c720 ffc3 ffcd');j('0f85','glyph')
    h('31c0')
    L('return');h('c3')
    L('badrun');h('48c7c0eaffffff c3')
    return a.finish()

if __name__=='__main__':
    Path(sys.argv[1]).write_bytes(body())
