"""Native composition buffer with Unicode 15.1 grapheme-safe edits."""
from program import Program,Image,imm,refuse
name='ime-edit'

def compose(parts):
    # r12 state, r13d action, r14 text, r15 length, ebx caret, ebp anchor.
    # Stack has the staged state at 0, boundary map at 0x900 and 3 saved indices at 0x2920.
    a=Image();h,j,L=a.h,a.rel,a.label
    bad=lambda cc:j('0f'+cc,'bad')
    go=lambda tag:j('e9',tag)
    call=lambda tag:j('e8',tag)
    for op,cc in [('4885ff','84'),('488d8714080000 4839f8','82'),('83fe06','87'),
                  ('4881f900040000','87'),('4889d0 4801c8','82')]:
        h(op);j('0f'+cc,'invalid')
    h('4885c9');j('0f84','head');h('4885d2');j('0f84','invalid')
    h('83fe01');j('0f87','invalid')
    L('head');h('53 55 4154 4155 4156 4157 4881ec08300000')
    h('4989fc 4189f5 4989d6 4989cf 4489c3 4489cd')
    h('4c89e6 4889e7 b914080000 f3a4')
    # Validate previous composition and committed state even on cancellation.
    def fmap(ptr,n):
        h(ptr+' '+n);call('map');h('4885c0');bad('8e')
        h('4189c0 4c8d8c2400090000')
    def find(op):
        h(op);call('locate');h('85c0');bad('88')
    fmap('488dbc2414040000','8b74240c')
    find('8b542410')
    fmap('488d7c2414','8b3424')
    find('8b542404');h('89842420290000')
    find('8b542408')
    # Drop prior preedit in staging. The original remains readable for acceptance.
    h('488dbc2414040000 b900010000 31c0 f3ab 48c744240c00000000')
    h('4183fd02');j('0f84','publish')
    h('4183fd03');j('0f84','select')
    h('4183fd01');j('0f86','input')
    h('4183fd06');j('0f85','delete')
    h('4d8db42414040000 458b7c240c 4585ff');bad('84')
    go('replace')
    L('select');find('89da');find('89ea')
    h('895c2404 896c2408');go('publish')
    L('delete')
    h('8b542404 3b542408');j('0f85','replace')
    h('8b842420290000 4183fd04');j('0f85','forward')
    h('85c0');j('0f84','publish');h('ffc8');go('neighbor')
    L('forward');h('ffc0 4439c0');j('0f83','publish')
    L('neighbor');h('418b14c1 89542408');go('replace')
    # Validate the incoming span independently of the existing text.
    L('input');h('4d85ff');j('0f84','valid')
    h('4c89b42430290000 4c89bc2438290000')
    L('scalar');h('488bbc2430290000 488bb42438290000');call('decode')
    h('4885c0');bad('88');h('85c0');bad('84')
    h('48c1e820 4801842430290000 4829842438290000');j('0f85','scalar')
    L('valid');h('4585ed');j('0f85','replace')
    h('44897c240c 895c2410 4c89f6 4489f9 488dbc2414040000 f3a4')
    fmap('488dbc2414040000','8b74240c')
    find('89da');go('publish')
    # Order selection. Read original left side already staged. Move input then suffix.
    L('replace');h('8b5c2404 8b6c2408 39eb');j('0f86','ordered');h('87dd')
    L('ordered');h('8b0424 29e8 4401fb 01d8 3d00040000');bad('87')
    h('890424 895c2404 895c2408 4429fb')
    h('488d7c1c14 4c89f6 4489f9 f3a4 498d742c14 418b0c24 29e9 f3a4')
    h('b900040000 2b0c24 31c0 f3aa')
    # A newly inserted virama may join the following base. Snap forward.
    fmap('488d7c2414','8b3424')
    h('8b542404 31c0')
    L('snap');h('413914c1');j('0f83','aligned');h('ffc0 4439c0');j('0f82','snap');go('bad')
    L('aligned');h('418b14c1 89542404 89542408')
    L('publish');h('4889e6 4c89e7 b914080000 f3a4 8b0424');go('out')
    L('bad');h('48c7c0eaffffff')
    L('out');h('4881c408300000 415f 415e 415d 415c 5d 5b c3')
    L('invalid');h('48c7c0eaffffff c3')
    L('locate');h('31c0')
    L('search');h('413914c1');j('0f84','found');h('ffc0 4439c0');j('0f82','search')
    h('b8ffffffff');L('found');h('c3')
    L('map');h('81fe00040000');j('0f87','invalid')
    h('85f6');j('0f84','invoke')
    h('57 89f1 31c0 f2ae 5f');j('0f84','invalid')
    L('invoke');j('488d15','props')
    h('b9'+imm(len(parts[133]))+' 4c8d842408090000 41b901040000')
    L('breaks');a.b.extend(parts[135])
    L('decode');a.b.extend(parts[231])
    L('props');a.b.extend(parts[133])
    return a.finish()

def records(t):
    return [(287,compose({k:b for k,_,b,_,_ in t}))]

def code():
    # Entire input is staged; no partial record is returned on stream failure.
    a=Program([100,101,287]);h,j,L,e=a.h,a.rel,a.label,a.ext
    h('4881ec10090100 4889e7 b914080000 31c0 f3aa 4531e4')
    L('read');h('31ff 4a8db42400090000 ba01000100 4429e2 b900000100 39ca 0f47d1');e(100);a.guard()
    j('0f84','begin');h('4101c4 4181fc00000100');j('0f87','fail');j('e9','read')
    L('begin');h('4c8dac2400090000')
    L('next');h('4585e4');j('0f84','output')
    h('4183ec10');j('0f82','fail')
    h('458b7504 4539e6');j('0f87','fail')
    h('4889e7 418b7500 498d5510 4489f1 458b4508 458b4d0c');e(287);a.guard()
    h('4f8d6c3510 4529f4');j('e9','next')
    L('output');h('bf01000000 4889e6 ba14080000');e(101);h('3d14080000');j('0f85','fail')
    a.exits();return a.result()
