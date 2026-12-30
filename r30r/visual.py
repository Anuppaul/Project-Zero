"""External placement of the literal x86-64 visual movement transaction, ID 289."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image

def body():
    a=Image()
    h,L,r=a.h,a.label,a.rel
    def bad(cc): r('0f'+cc,'bad')
    # SysV (state, layout, ID 288, move, direction, extend).
    # Save six registers and reserve the outgoing argument, host result pair,
    # extension flag and a private copy of the 2,068-byte editing transaction.
    h('53 55 4154 4155 4156 4157 4881ec38080000')
    h('4885ff');bad('84')
    h('488d8714080000 4839f8');bad('82')
    for check in ['4885f6','4885d2','4885c9']:
        h(check);bad('84')
    h('4183f901');bad('87')
    h('4183f801');r('0f84','valid')
    h('4183f8ff');bad('85')
    L('valid')
    h('837f0c00');bad('85')  # caller must first resolve any pending composition
    h('4889fb 4889f5 4989d4 4989cd 4589c6 44894c2410')
    h('4889de 488d7c2418 b914080000 f3a4')
    # Validate on the copy before consulting host geometry.
    h('488d7c2418 be02000000 31d2 31c9 4531c0 4531c9 41ffd4 4885c0');bad('88')
    h('8b5304 31c9 41bf01040000')
    L('move')
    # void move(layout, strong=1, old_byte, old_trailing, direction, &byte, &trailing)
    h('488d44240c 48890424 48c7442408feffffff')
    h('4889ef be01000000 4589f0 4c8d4c2408 41ffd5')
    h('8b442408 83f8ff');r('0f84','edge')
    h('3dffffff7f');r('0f84','edge')
    h('3b03');bad('87')
    h('8b4c240c 3b0b');bad('87')
    # Validate a scalar start or the end and translate the trailing *scalar*
    # count to a byte position. Never load from the byte after a full buffer.
    h('3b03');r('0f84','step')
    h('8a540314 80e2c0 80fa80');bad('84')
    L('step');h('85c9');r('0f84','point')
    h('3b03');bad('83')
    L('next');h('ffc0 3b03');r('0f83','unit')
    h('8a540314 80e2c0 80fa80');r('0f84','next')
    L('unit');h('ffc9');r('e9','step')
    L('point')
    h('3b4304');r('0f84','retry')
    h('4189c0 4189c1 837c241000');r('0f84','select')
    h('448b4b08')
    L('select')
    h('488d7c2418 be03000000 31d2 31c9 41ffd4 4885c0');r('0f89','publish')
    # A host stop inside a grapheme cannot be published. Retry from the raw
    # pair, limiting the number of calls even for an inconsistent provider.
    L('retry');h('8b542408 8b4c240c 41ffcf');r('0f85','move')
    L('bad');h('48c7c0eaffffff');r('e9','done')
    L('edge');h('31c0');r('e9','done')
    L('publish');h('488b44241c 48894304 b801000000')
    L('done');h('4881c438080000 415f 415e 415d 415c 5d 5b c3')
    return a.finish()

if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r30q'))
    from build import append, records, pinned, sha
    original=pinned(Path(sys.argv[1]),'471e1115500bac5c47ee34be2c2c901d7f7552cd131f078519a809cf6e610358')
    new=append(original,289,body())
    rows=records(new)
    assert len(rows)==170 and rows.pop(289)==(289,1,body(),16,0)
    assert rows==records(original)
    Path(sys.argv[2]).write_bytes(new)
    print('ID 289',len(body()),sha(body()).hex(),'catalog',len(new),sha(new).hex())
