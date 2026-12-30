#!/usr/bin/env python3
"""External byte placement only; machine instructions are literal x86-64 bytes."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "r24a"))
from byte_layout import Image

def body():
    a = Image()
    h, L, j = a.h, a.label, a.rel
    def cc(op, label='bad'):
        j('0f'+op, label)
    # SysV callee saves. This leaf makes no stack-aligned calls.
    h('53 55 4154 4155 4156') # push rbx rbp r12 r13 r14
    # Header, exact span, request validity.
    h('4885ff'); cc('84')
    h('4883fe20'); cc('82')
    h('4881fe20080000'); cc('87')
    h('4889f8 4801f0'); cc('82')
    h('48b8 505a415554483031 483907'); cc('85')
    h('837f0801'); cc('85')
    h('8b470c 83f840'); cc('87')
    h('4189c2 48c1e005 4883c020 4839f0'); cc('85')
    h('488b4710 4885c0'); cc('84')
    h('48837f1800'); cc('85')
    h('4885d2'); cc('84')
    h('4885c9'); cc('84')
    h('4d85c0'); cc('84')
    h('4983f83f'); cc('87')
    h('4d85c9'); cc('84')
    # Previous sorted key r12/r13; accumulator r14d. Table generation rbx.
    h('4889c3 4c8d5f20 4531e4 4531ed 4531f6')
    L('loop')
    h('4585d2'); cc('84', 'decision')
    h('498b03 498b7308')
    h('4885c0'); cc('84')
    h('4885f6'); cc('84')
    h('4c39e0'); cc('82')
    cc('87', 'sorted')
    h('4c39ee'); cc('86')
    L('sorted')
    h('4989c4 4989f5')
    h('418b6b10 85ed'); cc('84')
    h('83fd3f'); cc('87')
    h('41837b1400'); cc('85')
    h('49837b1800'); cc('85')
    # Exact subject/resource, no unions across records.
    h('4839d0'); cc('85','next')
    h('4839ce'); cc('85','next')
    h('4189ee')
    L('next')
    h('4983c320 41ffca'); j('e9','loop')
    L('decision')
    # No return until the whole table is validated.
    h('4c39cb'); cc('85','stale')
    h('4521c6 4539c6'); cc('85','deny')
    h('31c0'); j('e9','done')
    L('bad'); h('48c7c0eaffffff'); j('e9','done')
    L('deny'); h('48c7c0f3ffffff'); j('e9','done')
    L('stale'); h('48c7c08cffffff')
    L('done'); h('415e 415d 415c 5d 5b c3')
    return a.finish()

if __name__ == '__main__':
    target = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).with_name('authority.bin')
    target.write_bytes(body())
