"""Literal entry bodies for two standalone Linux x86-64 consumers."""
from program import Program,imm

def client(bitmap):
    ids=[100,101,290]+([292,268] if bitmap else [])+[133,177]+([291] if bitmap else [])
    a=Program(ids)
    h,L,j,e=a.h,a.label,a.rel,a.ext
    def field(off,v):
        h('c78424'+imm(off)+imm(v))
    def asset(i,off,n):
        e(i,'488d05')
        h('48898424'+imm(off))
        field(off+8,n)
        field(off+12,0)
    h('4881ec'+imm(0xca000 if bitmap else 0x14000)+' 4531e4')
    L('read');h('31ff 4a8d3424 ba01040000 4429e2');e(100);a.guard();j('0f84','ready')
    h('4101c4 4181fc00040000');j('0f86','read');j('e9','fail')
    L('ready')
    asset(177,0x500,387272)
    asset(133,0x510,15656)
    h('4889e7 4489e6 488d942400050000 b920000000 4c8d842400100000 41b9000c0000')
    e(290);a.guard()
    if bitmap:
        # Single line, cream canvas. BMP stores B,G,R,0 in top-down order.
        h('4989c4 488dbc2400400100 b8edf6fb00 b900680100 f3ab 4d85e4');j('0f84','bmp')
        for n,v in enumerate((960,96,32,60,0x1d3b42,256)):
            field(0x540+4*n,v)
        asset(291,0x558,447073)
        field(0x568,0);field(0x56c,0)
        h('488dbc2400400100 be00680100 488d942440050000 b930000000 4c8d842400100000 4d89e1')
        e(292);a.guard()
        L('bmp')
        h('488dbc2400e00600 be36a00500 488d942400400100 b900a00500 4531c0 41b9c0036000')
        e(268);h('3d36a00500');j('0f85','fail')
        h('4c8da42400e00600 4189c5')
    else:
        h('4c8da42400100000 446be818')
    L('write');h('4585ed');j('0f84','ok')
    h('41be00000100 4539f5 450f42f5 bf01000000 4c89e6 4489f2')
    e(101);h('4439f0');j('0f85','fail')
    h('4901c4 4129c5');j('e9','write')
    L('ok');a.exits()
    return a.result()

def shape():return client(False)
def ink():return client(True)
