"""Native UTF-8, memory, collections, arithmetic and integer wire format."""
from program import Image,Program,refuse
name='text-index'
def decode():
    # Decode a single scalar from a nonempty byte span. length in high dword.
    a=Image();h,j,L=a.h,a.rel,a.label
    h('4885ff');j('0f84','bad');h('4885f6');j('0f84','bad')
    h('4801fe');j('0f82','bad')
    h('0fb607 b901000000 3c80');j('0f82','done')
    h('3cc2');j('0f82','bad')
    for bound,n,mask,low in [(224,2,31,128),(240,3,15,2048),(245,4,7,65536)]:
        h('3c%02x'%bound);j('0f83',str(n));h('83e0%02x b9%02x000000 41b8'%(mask,n)+low.to_bytes(4,'little').hex());j('e9','follow');L(str(n))
    j('e9','bad')
    L('follow');h('41b901000000')
    L('more');h('4a8d140f 4839f2');j('0f83','bad')
    h('0fb612 83c280 83fa3f');j('0f87','bad')
    h('c1e006 09d0 41ffc1 4139c9');j('0f82','more')
    h('4439c0');j('0f82','bad');h('3dffff1000');j('0f87','bad')
    h('8d900028ffff 81faff070000');j('0f86','bad')
    L('done');h('48c1e120 4809c8 c3');refuse(a);return a.finish()

def span(kind):
    a=Image();h,j,L=a.h,a.rel,a.label
    h('4881fe00001000');j('0f87','bad')
    h('31c0 4885f6');j('0f84','end')
    h('4885ff');j('0f84','bad')
    if kind=='sum':
        h('488d0cb7 4839f9');j('0f82','bad')
        L('next');h('8b17 4801d0 4883c704 4839cf');j('0f82','next')
    else:
        h('4889f1 4801f9');j('0f82','bad')
        h('89d0 4889f1 f2ae 4889f0');j('0f85','end');h('4829c8 48ffc8')
    L('end');h('c3');refuse(a);return a.finish()

def move():
    a=Image();h,j,L=a.h,a.rel,a.label
    h('4889d0 4881fa00001000');j('0f87','bad');h('4885d2');j('0f84','done')
    for reg in ('4885ff','4885f6'):
        h(reg);j('0f84','bad')
    h('4889d1 4801fa');j('0f82','bad');h('4889ca 4801f2');j('0f82','bad')
    h('4839f7');j('0f86','copy');h('488d7c0fff 488d72ff fd')
    L('copy');h('f3a4 fc');L('done');h('c3');refuse(a);return a.finish()

def insert():
    # Caller supplies sorted unique u32 vector. Return new length or -ENOSPC.
    a=Image();h,j,L=a.h,a.rel,a.label
    h('4885ff');j('0f84','bad')
    h('81fa00000100');j('0f87','bad');h('39d6');j('0f87','bad')
    h('89d2 488d0497 4839f8');j('0f82','bad')
    h('89f0 4531c0')
    L('scan');h('4139f0');j('0f83','add')
    h('42390c87');j('0f84','end');j('0f87','add');h('41ffc0');j('e9','scan')
    L('add');h('39d6');j('0f84','full');h('4189c1')
    L('shift');h('4539c1');j('0f84','put')
    h('428b548ffc 4289148f 41ffc9');j('e9','shift')
    L('put');h('42890c87 ffc0')
    L('end');h('c3');L('full');h('48c7c0e4ffffff c3');refuse(a);return a.finish()

def varint():
    # encode with five bytes available or decode a canonical u32 value.
    a=Image();h,j,L=a.h,a.rel,a.label
    h('4885ff');j('0f84','bad');h('4889f0 4801f8');j('0f82','bad')
    h('85c9');j('0f85','read')
    h('4883fe05');j('0f82','bad');h('31c0')
    L('byte');h('89d1 83e17f c1ea07');j('0f84','last')
    h('80c980 880c07 ffc0');j('e9','byte')
    L('last');h('880c07 ffc0 c3')
    L('read');h('83f901');j('0f85','bad');h('31c0 31c9 4531c0')
    L('get');h('4939f0');j('0f83','bad')
    h('420fb61407 41ffc0 4183f805');j('0f85','test');h('83fa0f');j('0f87','bad')
    L('test');h('4189d1 4183e17f 41d3e1 4409c8 83c107 f6c280');j('0f85','get')
    h('85d2');j('0f85','done');h('4183f801');j('0f85','bad')
    L('done');h('49c1e020 4c09c0 c3');refuse(a);return a.finish()
def records(t):return list(enumerate([decode(),span('sum'),insert(),move(),varint(),span('find')],231))

def code():
    a=Program([100,101,*range(231,237)]);h,j,L,e=a.h,a.rel,a.label,a.ext
    h('4881ec00400000 4531e4')
    L('read');h('31ff 4a8d3424 ba01040000 4429e2');e(100);a.guard();j('0f84','ready')
    h('4101c4 4181fc00040000');j('0f87','fail');j('e9','read')
    L('ready');h('488dbc2400080000 4889e6 4489e2');e(234);a.guard()
    h('488dbc2400080000 4489e6 ba0a000000');e(236);a.guard();h('89842400200000 4531ed 4531f6')
    L('scalar');h('4585e4');j('0f84','stats')
    h('4a8dbc2c00080000 4489e6');e(231);a.guard()
    h('89c1 48c1e820 4129c4 4101c5 488dbc2400100000 4489f6 ba00040000');e(233);a.guard()
    h('4189c6');j('e9','scalar')
    L('stats');h('488dbc2400100000 4489f6');e(232);a.guard()
    h('4489b42404200000 4889842408200000 4531ed 41bc10000000')
    L('emit');h('4539f5');j('0f83','output')
    h('4a8dbc2400200000 be05000000 428b94ac00100000 31c9');e(235);a.guard()
    h('4101c4 41ffc5');j('e9','emit')
    L('output');h('bf01000000 488db42400200000 4489e2');e(101);h('4439e0');j('0f85','fail')
    a.exits();return a.result()
