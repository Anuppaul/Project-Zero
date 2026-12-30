"""Literal x86-64 multimedia records. RIFF and bitmap constants are data."""
from program import Program,Image,imm
import struct
name='media-io'

def u(*v):return struct.pack('<'+'I'*len(v),*v)
def chunk(tag,b):return tag+u(len(b))+b
def group(tag,b):return chunk(b'LIST',tag+b)
# Runtime fills each field whose position appears in the fixups below.
BMP=b'BM'+u(0,0,54,40,0,0,0x200001,0,0,0,0,0,0)
WAV=b'RIFF'+u(0)+b'WAVEfmt '+u(16,1,0,0,0x100000)+b'data'+u(0)
def avi_header():
    video=64*48*4;audio=640
    avih=chunk(b'avih',u(40000,25*(video+audio+16),0,0x100,0,0,2,video,64,48,0,0,0,0))
    vh=chunk(b'strh',b'vidsDIB '+u(0,0,0,1,25,0,0,video,0xffffffff,0,0,64+(48<<16)))
    vf=chunk(b'strf',u(40,64,(-48)&0xffffffff,0x200001,0,video,0,0,0,0))
    ah=chunk(b'strh',b'auds'+u(0,0,0,0,1,8000,0,0,audio,0xffffffff,2,0,0))
    af=chunk(b'strf',u(0x10001,8000,16000,0x100002))
    return b'RIFF'+u(0)+b'AVI '+group(b'hdrl',avih+group(b'strl',vh+vf)+group(b'strl',ah+af))+b'LIST'+u(0)+b'movi'
AVI=avi_header()
assert (len(BMP),len(WAV),len(AVI))==(54,44,324)

def begin():
    a=Image();h,j=a.h,a.rel
    h('53 55 4154 4155 4156 4157 4881ec00020000')
    h('4989fc 4989d5 4989ce 4989f7 4489c3 4489cd')
    for op,cc in [('4885ff','84'),('4885d2','84'),('83fb01','87'),
                  ('488d41ff 483d35000001','87'),('4881fe00000002','87'),
                  ('4801fe','82'),('4801d1','82')]:
        h(op);j('0f'+cc,'bad')
    # [dst,dst+cap) and [src,src+len) must be disjoint.
    h('4839d6');j('0f86','clear')
    h('4839f9');j('0f87','bad')
    a.label('clear');return a

def finish(a,template=b''):
    h,j,L=a.h,a.rel,a.label
    h('8b8424e0010000');j('e9','end')
    L('bad');h('48c7c0eaffffff')
    L('end');h('4881c400020000 415f 415e 415d 415c 5d 5b c3')
    L('template');a.b.extend(template);return a.finish()

def size(a):
    # r8 raw bytes, r9 encoded bytes. Null, wrap and format checks precede stores.
    h,j=a.h,a.rel
    h('4489c0 4489ca 85db 410f45c1 410f45d0 4439f0');j('0f85','bad')
    h('4439fa');j('0f87','bad')
    h('899424e0010000')

def rgb():
    a=begin();h,j,L=a.h,a.rel,a.label
    h('85ed');j('0f85','bad')
    h('b904000000 ba03000000 85db 0f45ca 4489f0 31d2 f7f1 85d2');j('0f85','bad')
    h('3d00004000');j('0f87','bad')
    h('89c1 448d048500000000 448d0c40');size(a)
    h('4c89e7 4c89ee 85db');j('0f85','decode')
    L('pack');h('ad 0fc8 c1e808 66ab c1e810 aa ffc9');j('0f85','pack');j('e9','done')
    L('decode');h('0fb706 0fb65602 c1e210 09d0 0fc8 c1e808 ab 4883c603 ffc9');j('0f85','decode')
    L('done');return finish(a)

def container(template):
    a=begin();h,j,L=a.h,a.rel,a.label
    j('488d35','template');h('4889e7 b9'+imm(len(template))+' f3a4')
    if template==BMP:
        h('0fb7c5 89ea c1ea10')
        for op in ['8d48ff','8d4aff']:
            h(op+' 81f9ff070000');j('0f87','bad')
        h('89442412 0fafc2 f7da 89542416 c1e002 89442422 4189c0 83c036 89442402 4189c1')
    elif template==WAV:
        h('89e8 25ffffff00 8d90c0e0ffff 81fa'+imm(192000-8000));j('0f87','bad')
        h('89442418 c1ed18 8d55ff 83fa01');j('0f87','bad')
        h('66896c2416 01ed 66896c2420 0fafc5 8944241c')
        h('4489f0 8d50d4 85db 0f45c2 85c0');j('0f8e','bad')
        h('3d00000001');j('0f87','bad')
        h('ffcd 85e8');j('0f85','bad')
        h('89442428 4189c0 83c024 89442404 448d4808')
    else:
        h('85ed');j('0f85','bad')
        h('4489f0 b9'+imm(12928)+' 85db');j('0f84','divide')
        h('2d'+imm(len(AVI)));j('0f86','bad');h('83c110')
        L('divide');h('31d2 f7f1 85d2');j('0f85','bad')
        h('8d50ff 81faff030000');j('0f87','bad')
        h('4189c2 89442430 8984248c000000 69d040010000 89942408010000')
        h('4469c0'+imm(12928)+' 69c0'+imm(12944)+' 83c004 8984243c010000')
        h('05'+imm(len(AVI)-12)+' 89442404 448d4808')
    size(a)
    h('4c89ee 4c89e7 85db');j('0f84','encode')
    h('4889e7 b9'+imm(len(template))+' f3a6');j('0f85','bad')
    if template==AVI:
        # Validate every stream chunk before touching caller-visible output.
        h('4989f3 4489d1')
        L('validate')
        for tag,n in [(b'00db',12288),(b'01wb',640)]:
            h('48b8'+tag.hex()+imm(n)+' 483906');j('0f85','bad');h('4881c6'+imm(n+8))
        h('ffc9');j('0f85','validate')
        h('4c89de 4c89e7')
        L('extract')
        for n in (12288,640):h('4883c608 b9'+imm(n)+' f3a4')
        h('41ffca');j('0f85','extract')
    else:h('4c89e7 4489c1 f3a4')
    j('e9','done')
    L('encode');h('4889e6 b9'+imm(len(template))+' f3a4 4c89ee')
    if template==AVI:
        L('mux')
        for tag,n in [(b'00db',12288),(b'01wb',640)]:
            h('48b8'+tag.hex()+imm(n)+' 48ab b9'+imm(n)+' f3a4')
        h('41ffca');j('0f85','mux')
    else:h('4489c1 f3a4')
    L('done');return finish(a,template)

def records(t):return list(enumerate([rgb(),container(BMP),container(WAV),container(AVI)],267))

def code():
    # stdin u32 record, direction, config, then up to 1 MiB. 64 KiB I/O chunks.
    a=Program([100,101,267,268,269,270]);h,j,L,e=a.h,a.rel,a.label,a.ext
    h('4881ec20003000 4531e4')
    L('read');h('31ff 4a8d3424 ba0d001000 4429e2 b900000100 39ca 0f47d1')
    e(100);a.guard();j('0f84','ready')
    h('4901c4 4181fc0c001000');j('0f87','fail');j('e9','read')
    L('ready');h('4183fc0c');j('0f86','fail')
    h('488dbc2420001000 be00002000 488d54240c 498d4c24f4 448b442404 448b4c2408 8b0424')
    for n in range(267,271):
        h('3d'+imm(n));j('0f85','skip'+str(n));e(n);a.guard();j('e9','output');L('skip'+str(n))
    j('e9','fail')
    L('output');h('4989c4 4c8dac2420001000')
    L('write');h('bf01000000 4c89ee 4489e2 b900000100 39ca 0f47d1');e(101);a.guard();j('0f84','fail')
    h('4901c5 4929c4');j('0f85','write')
    a.exits();return a.result()
