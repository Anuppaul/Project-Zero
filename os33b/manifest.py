"""Native signed manifest admission. Python is external literal byte layout."""
import struct
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os31n'))
import crypto
REQ=0x1a0000
OUT=REQ+256
AUDIT=0x38b700
def d(n):return struct.pack('<I',n&0xffffffff).hex()
def emit(a,modulus):
    assert len(modulus)==256 and modulus[0]&1 and modulus[-1]&128
    h,L,j=a.h,a.l,a.r
    def bad(cc):j('0f'+cc,'signed_reject')
    def call(n):j('e8',n)
    def put(off,n):h('49c787'+d(AUDIT+off)+d(n))
    # Called with kernel CR3, IRQs masked and serialized filesystem access.
    # Private stack: shadow 32, saved 256-byte package, 256-byte signature.
    L('signed_admit')
    h('53 55 56 57 4881ec28020000 fc')
    h('49ff87'+d(AUDIT));put(24,1)
    h('488d7c2420 498db7'+d(OUT)+' b920000000 f348a5')
    # Exact signed domain, format, permitted identity/version/rights and
    # canonical code extent/padding. Identity independent of runtime slot.
    h('488d742420 48b8'+b'PZAPP002'.hex()+'483906');bad('85')
    h('837e0802');bad('85')
    h('817e0c01100000');j('0f84','signed_identity_a')
    h('817e0c02100000');bad('85')
    h('837e1803');bad('82')
    h('f74610feffffff');bad('85') # identity B: UTF-8 only
    j('e9','signed_common')
    L('signed_identity_a')
    h('837e1802');bad('82')
    h('f74610faffffff');bad('85') # identity A: UTF-8 + publish only
    L('signed_common')
    h('837e1c00');bad('85')
    h('8b4614 83f801');bad('82')
    h('3da0000000');bad('87')
    h('488d7c0620 b9a0000000 29c1 31c0 f3ae');bad('85')
    # Read exactly two canonical signature pieces. Full signature covers
    # the entire 192-byte manifest/code record including zero padding.
    put(24,2)
    for i in range(2):
        h('48b8'+f'app2.sg{i}'.encode().hex()+'498987'+d(REQ))
        h('bb01000000 b908000000');call('fs_lookup')
        h('4883f802');bad('8c')
        h('4883f808');bad('87')
        call('fs_read');h('3d80000000');bad('85')
        h('488dbc24'+d(0x120+i*0x80)+'498db7'+d(OUT)+'b910000000 f348a5')
    put(24,3)
    h('488d4c2420 bac0000000 4c8d842420010000')
    j('4c8d0d','signed_modulus');call('n_verify');h('4885c0');bad('85')
    # Successful authentication receipt. Historical, not a live-state grant.
    h('8b44242c 498987'+d(AUDIT+32)+'8b442438 498987'+d(AUDIT+40)+'8b442430 498987'+d(AUDIT+48))
    h('49ff87'+d(AUDIT+8));put(24,0);h('31db');j('e9','signed_restore')
    L('signed_reject')
    h('49ff87'+d(AUDIT+16)+'bb01000000')
    L('signed_restore')
    h('498dbf'+d(OUT)+'488d742420 b920000000 f348a5')
    # Clear the package/signature copy before returning to the loader.
    h('488d7c2420 31c0 b940000000 f348ab 89d8 4881c428020000 5f5e5d5b c3')
    crypto.emit(a)
    L('signed_modulus');a.raw.extend(modulus)
