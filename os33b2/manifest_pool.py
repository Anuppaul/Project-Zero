"""Two independent signed package identities packed into eight PZFS records."""
from pathlib import Path
import sys
from abi import d,pool
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os31n'))
import crypto
REQ=0x1a0000;OUT=REQ+256
def emit(a,modulus):
    assert len(modulus)==256 and modulus[0]&1 and modulus[-1]&128
    h,L,j=a.h,a.l,a.r
    for slot in (2,3):
        P=pool(slot);prefix='psig_'+str(slot)+'_'
        def label(n):L(prefix+n)
        def br(cc,n):j('0f'+cc,prefix+n)
        def go(n):j('e9',prefix+n)
        def bad(cc):br(cc,'reject')
        def call(n):j('e8',n)
        def put(off,n):h('49c787'+d(P+off)+d(n))
        def inc(off):h('498387'+d(P+off)+'01');j('0f82','panic')
        L('signed_admit_'+str(slot))
        h('53 55 56 57 4881ec28020000 fc')
        inc(80);put(104,1)
        h('488d7c2420 498db7'+d(OUT)+'b920000000 f348a5')
        h('488d742420 48b8'+b'PZAPP002'.hex()+'483906');bad('85')
        h('837e0802');bad('85')
        # Match the separately requested identity, not the allocated slot.
        h('8b460c 493b87'+d(P));bad('85')
        h('817e0c01100000');br('84','id_a')
        h('817e0c02100000');bad('85')
        h('837e1803');bad('82');h('f74610feffffff');bad('85');go('common')
        label('id_a');h('837e1802');bad('82');h('f74610faffffff');bad('85')
        label('common');h('837e1c00');bad('85')
        h('8b4614 83f801');bad('82');h('3da0000000');bad('87')
        h('488d7c0620 b9a0000000 29c1 31c0 f3ae');bad('85')
        put(104,2)
        h('817c242c01100000');br('85','name_b')
        h('48b8'+b'appa.sig'.hex());go('name_ready')
        label('name_b');h('48b8'+b'appb.sig'.hex())
        label('name_ready');h('498987'+d(REQ))
        def read(n):
            h('bb01000000 b908000000');call('fs_lookup')
            h('4883f802');bad('8c');h('4883f808');bad('87')
            call('fs_read');h('3d'+d(n));bad('85')
        read(192)
        h('488dbc2420010000 498db7'+d(OUT)+'b918000000 f348a5')
        h('48b8'+b'appt.sig'.hex()+'498987'+d(REQ));read(128)
        h('498db7'+d(OUT)+'817c242c01100000');br('84','tail_ready')
        h('4883c640')
        label('tail_ready');h('488dbc24e0010000 b908000000 f348a5')
        put(104,3)
        h('488d4c2420 bac0000000 4c8d842420010000')
        j('4c8d0d','signed_modulus');call('n_verify');h('4885c0');bad('85')
        h('8b44242c 498987'+d(P+64)+'8b442438 498987'+d(P+72)+'8b442430 498987'+d(P+112))
        inc(88);put(104,0);h('31db');go('restore')
        label('reject');inc(96);h('bb01000000')
        label('restore');h('498dbf'+d(OUT)+'488d742420 b920000000 f348a5')
        h('488d7c2420 31c0 b940000000 f348ab 89d8 4881c428020000 5f5e5d5b c3')
    crypto.emit(a)
    L('signed_modulus');a.raw.extend(modulus)
