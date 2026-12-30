"""Compose native IM state, Bengali/Latin rasterization and BMP output."""
from program import Program,imm
name='ime-card'
def code():
    a=Program([100,101,215,268,287,133,177,178]);h,j,L,e=a.h,a.rel,a.label,a.ext
    # 384 by 128 surface. Original and validation copies at 0 and 4096.
    h('4881ec00800600 4531e4')
    L('read');h('31ff 4a8d3424 ba15080000 4429e2');e(100);a.guard();j('0f84','state')
    h('4101c4 4181fc14080000');j('0f86','read');j('e9','fail')
    L('state');h('4181fc14080000');j('0f85','fail')
    h('4889e6 4889e7 4881c700100000 b914080000 f3a4')
    h('488dbc2400100000 be02000000 31d2 31c9 4531c0 4531c9');e(287);a.guard()
    def word(off,n):h('c78424'+imm(off)+imm(n))
    for i,off,size in [(177,0x2000,387272),(133,0x2010,15656),(178,0x2058,427212)]:
        e(i,'488d05');h('48898424'+imm(off));word(off+8,size);word(off+12,0)
    h('488dbc2400400000 b8f1f7fb00 b900c00000 f3ab')
    for off,start,y,ink in [(0,20,46,0x232f3e),(12,1044,100,0x196957)]:
        h('448b8424'+imm(off)+' 4585c0');j('0f84',str(y))
        for k,v in enumerate((384,128,24,y,ink,256)):word(0x2040+4*k,v)
        h('488dbc2400400000 be00c00000 488d942440200000 488d8c24'+imm(start)+' 4c8d8c2400200000')
        e(215);a.guard();L(str(y))
    h('488dbc2400400300 be36000300 488d942400400000 b900000300 4531c0 41b980018000')
    e(268);h('3d36000300');j('0f85','fail')
    for delta,n in [(0,65536),(65536,65536),(131072,65536),(196608,54)]:
        h('bf01000000 488db424'+imm(0x34000+delta)+' ba'+imm(n));e(101)
        h('3d'+imm(n));j('0f85','fail')
    a.exits();return a.result()
