"""External literal x86-64 placement for the native editing display stream."""
from program import Program,imm

def display():
    a=Program([100,101,288,290,293,133,177])
    h,L,j,e=a.h,a.label,a.rel,a.ext
    # State [0,2068), descriptor [0x900,0x920), shape descriptor next,
    # and 32-byte header plus 6,144 records at 0x1000.
    h('4881ec00200300 4531e4')
    L('read');h('31ff 4a8d3424 ba15080000 4429e2');e(100);a.guard();j('0f84','ready')
    h('4101c4 4181fc14080000');j('0f86','read');j('e9','fail')
    L('ready');h('4181fc14080000');j('0f85','fail')
    def word(off,val):h('c78424'+imm(off)+imm(val))
    def address(i,off):
        e(i,'488d05');h('48898424'+imm(off))
    address(288,0x900);address(290,0x908)
    h('488d842420090000 4889842410090000')
    word(0x918,32);word(0x91c,0)
    for i,off,n in [(177,0x920,387272),(133,0x930,15656)]:
        address(i,off);word(off+8,n);word(off+12,0)
    h('4889e7 be14080000 488d942400090000 b920000000 4c8d842400100000 41b920000300')
    e(293);a.guard()
    h('4c8da42400100000 4189c5')
    L('write');h('4585ed');j('0f84','ok')
    h('41be00000100 4539f5 450f42f5 bf01000000 4c89e6 4489f2')
    e(101);h('4439f0');j('0f85','fail')
    h('4901c4 4129c5');j('e9','write')
    L('ok');a.exits()
    return a.result()
