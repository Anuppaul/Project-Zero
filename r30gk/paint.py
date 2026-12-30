"""4x4 area sampling, box blur, transformed RGBX texture fetch."""
from program import Program,Image,imm,refuse
import struct
name='paint'
def area():
    a=Image();h,j,L=a.h,a.rel,a.label
    # x,y are signed eighths from centre. Half-open annulus.
    for s in ('8d87','8d86'):
        h(s+'00200000'+' 3d00400000');j('0f87','bad')
    h('8d42ff 3dff1f0000');j('0f87','bad')
    h('39d1');j('0f83','bad')
    h('0fafd2 0fafc9 31c0 41b8fdffffff')
    L('y');h('468d0c06 450fafc9 41bafdffffff')
    L('x');h('468d1c17 450fafdb 4501cb 4139cb');j('0f82','skip')
    h('4139d3 83d000')
    L('skip');h('4183c202 4183fa03');j('0f8e','x')
    h('4183c002 4183f803');j('0f8e','y')
    h('c1e004 c3');refuse(a);return a.finish()
def blur():
    # Pointer to 3 rows of u16 coverage, stride in bytes, up to 4096.
    a=Image();h=a.h
    h('4885ff');a.rel('0f84','bad');h('8d46fa 3dfa0f0000');a.rel('0f87','bad')
    h('89f6 488d447706 4839f8');a.rel('0f82','bad');h('31c0 b903000000')
    a.label('row')
    for op in ['0fb717','0fb75702','0fb75704']:
        h(op+' 81fa00010000');a.rel('0f87','bad');h('01d0')
    h('4801f7 ffc9');a.rel('0f85','row')
    h('83c004 31d2 b909000000 f7f1 c3');refuse(a);return a.finish()
def sample():
    # square image, side, x, y, transform (swap axes, flip X, flip Y).
    a=Image();h,j,L=a.h,a.rel,a.label
    h('4885ff');j('0f84','bad')
    for op,cc in [('8d46ff 3dff030000','87'),('39f2','83'),('39f1','83'),('4183f807','87')]:
        h(op);j('0f'+cc,'bad')
    h('41f6c001');j('0f84','x');h('87ca')
    L('x');h('41f6c002');j('0f84','y');h('f7da 01c2')
    L('y');h('41f6c004');j('0f84','pixel');h('f7d9 01c1')
    L('pixel');h('0fafce 01ca 488d0497 4839f8');j('0f82','bad')
    h('8b00 c3');refuse(a);return a.finish()
tile=struct.pack('<64I',*[0x177c70 if (x-2*y)%8<4 else 0x2b9682 for y in range(8) for x in range(8)])
def records(t):return [(227,area()),(228,blur()),(229,sample()),(230,tile)]

def code():
    a=Program([101,115,227,228,229,230]);h,j,L,e=a.h,a.rel,a.label,a.ext
    h('4881ec00000500 4c8da42400800100')
    def loop_start(tag):
        h('4531ed');L(tag);h('4589ee 4181e6ff000000 4589ef 41c1ef08')
    def loop_end(tag):
        h('41ffc5 4181fd00c00000');j('0f82',tag)
    def circle(radius,inner):
        h('4489f7 c1e703 81ef'+imm(1020)+' 4489fe c1e603 81ee'+imm(764)+' ba'+imm(radius)+' b9'+imm(inner));e(227);a.guard()
    loop_start('mask')
    circle(565,394);h('664289046c');loop_end('mask')
    loop_start('rgba')
    h('bbeff6fc00 4183fe05');j('0f82','lit');h('4183ff07');j('0f82','lit')
    h('4a8dbc6c'+imm(-2*(7*256+5))+' be00020000');e(228);a.guard()
    h('89c2 c1ea02 89df be42261300');e(115);h('89c3')
    L('lit');h('6642833c6c00');j('0f84','dot')
    e(230,'488d3d');h('be08000000 4489f2 83e207 4489f9 83e107 41b803000000');e(229);a.guard()
    h('89df 89c6 420fb7146c');e(115);h('89c3')
    L('dot');circle(234,0)
    h('89df be4b97ec00 89c2');e(115)
    h('438904ac');loop_end('rgba')
    for offset in range(0,196608,65536):
        h("bf01000000 498db424"+imm(offset)+" ba00000100");e(101);h("3d00000100");j("0f85","fail")
    a.exits();return a.result()
