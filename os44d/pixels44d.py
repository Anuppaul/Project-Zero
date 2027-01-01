"""Hand-authored image pipeline. SysV (ctx, bytes, count, destination, available bytes).
Return output byte count, width and height at ctx+0x2080. Pixels are BGRA."""
from layout44d import *
import importlib.util
src=HERE.parent/'r23ke/layout.py'
packed=importlib.util.spec_from_file_location('pz_deflate',src)
archive=importlib.util.module_from_spec(packed)
packed.loader.exec_module(archive)


def inflate():
    # Reuse only the R23-K-E block decoder and tables. Replace the container,
    # cap and entry/exit. No ELF header, system call or gzip I/O is linked.
    old=archive.Image
    class Block(old):
        enabled=False
        def h(self,s):
            if self.enabled:
                if s in ['4a8d0439 483d'+d(0x400000),'4a8d0c38 4881f9'+d(0x400000),'4981ff'+d(0x400000)]:
                    s=s[:-8]+d(0x100000)
                super().h(s)
        def rel(self,op,label):
            if self.enabled:super().rel(op,label)
        def label(self,n):
            if n=='block':self.enabled=True
            if n=='bits':
                self.enabled=True
                super().label('bad')
                self.h('31c0 498ba42480000000 c3')
            if self.enabled:super().label(n)
            if n=='block.end':self.tail=True
        def finish(self):
            return super().finish()
    class Raw(Block):
        def h(self,s):
            if getattr(self,'tail',False) and s=='4983c507 4983e5f8 4d39f5':
                super().h(s);self.rel('0f85','bad')
                super().h('4489f8 c3')
                self.tail=self.enabled=False
            else:super().h(s)
    with patch.object(archive,'Image',Raw):
        binary=archive.layout()[176:]
    assert binary.startswith(bytes.fromhex('b903000000')) and len(binary)<3300
    return binary


def image():
    a=Bytes()
    h,L,j=a.h,a.l,a.r
    def br(c,t='bad'):j('0f'+c,t)
    def go(t):j('e9',t)
    def call(t):j('e8',t)
    # r12 metadata. Save the exact unwind point for malformed nested reads.
    h('53 55 4154 4155 4156 4157 fc 4c8da700200000 49892424')
    h('49897c2408 49894c2410 4589442418 4989f5 89d2 4c8d3416')
    h('31c0 498dbc2420000000 b940010000 f348ab')
    h('83fa10');br('82')
    h('813e89504e47');br('85','bmp')
    h('817e040d0a1a0a');br('85')
    h('4983c508 4d89ef')
    # Each chunk has a bounded span and a CRC over type and payload.
    L('chunk');h('498d450c 4c39f0');br('87')
    h('418b5d00 0fcb 4d8d5d08 498d041b 4883c004 4c39f0');br('87')
    h('4989442420 498d7504 8d4b04 b8ffffffff')
    j('4c8d05','crc')
    L('crcbyte');h('3206 0fb6d0 c1e808 41330490 48ffc6 ffc9');br('85','crcbyte')
    h('f7d0 0fc8 3906');br('85')
    h('418b4504 4c89de 3d49484452');br('84','header')
    h('41837c242800');br('84')
    h('3d49444154');br('84','data')
    h('3d49454e44');br('84','iend')
    h('3d504c5445');br('84','palette')
    h('3d74524e53');br('84','alpha')
    h('a820');br('84')
    L('advance');h('4d8b6c2420');go('chunk')
    L('header');h('4d39fd');br('85')
    h('83fb0d');br('85')
    h('8b06 0fc8 8b5604 0fca');call('area')
    h('807e0808');br('85')
    h('66837e0a00');br('85')
    h('807e0c00');br('85')
    h('0fb64609 418944242c')
    for typ,num in [(0,1),(2,3),(3,1),(4,2),(6,4)]:
        h('83f8%02x'%typ);br('85','type'+str(typ))
        h('41c7442428'+d(num));go('advance')
        L('type'+str(typ))
    go('bad')
    L('palette');h('41837c243000');br('85')
    h('41837c243400');br('85')
    h('85db');br('84')
    h('81fb00030000');br('87')
    h('89d8 31d2 6a0359 f7f1 85d2');br('85')
    h('4189442434 89c1 498dbc2400010000')
    L('palentry');h('8b06 0fc8 c1e808 0d000000ff ab 4883c603 ffc9');br('85','palentry');go('advance')
    L('alpha');h('41837c242c03');br('85')
    h('413b5c2434');br('87')
    h('41837c243000');br('85')
    h('498dbc2403010000 89d9 85c9');br('84')
    L('setalpha');h('ac 8807 4883c704 ffc9');br('85','setalpha');go('advance')
    L('data')
    # Compact IDAT spans leftward in the decode buffer. Input is a mutable copy.
    h('418b7c2430 4c01ff 41015c2430 89d9 f3a4');go('advance')
    L('iend');h('85db');br('85')
    h('4d39742420');br('85')
    h('418b4c2430 83f908');br('82')
    h('410fb707 89c2 83e20f 83fa08');br('85')
    h('41803f78');br('87')
    h('f6c420');br('85')
    h('86c4 31d2 6a1f5b f7f3 85d2');br('85')
    h('418b440ffc 0fc8 4189442438')
    h('498d5f02 83e906 4189ce 49c1e603 4531ed 4531ff')
    h('498b6c2408 4881c5'+d(SCAN)+'4154 4981c400100000')
    h('488d5424f8 4989942480000000')
    call('deflate')
    h('415c 85c0');br('84')
    h('418b8c2480000000 410faf4c2428 41894c243c ffc1 410faf8c2484000000 39c8');br('85')
    # Adler-32 over filtered bytes.
    h('4889ee b801000000 31d2')
    L('adler');h('440fb606 4401c0 3df1ff0000');br('82','alo')
    h('2df1ff0000')
    L('alo');h('01c2 81faf1ff0000');br('82','ahi')
    h('81eaf1ff0000')
    L('ahi');h('48ffc6 ffc9');br('85','adler')
    h('c1e210 09d0 413b442438');br('85')
    h('4889ee 498b7c2410 4531ed 458b742428 4531ff')
    # Undo filters in place. EDX=left, EBX=up, R10D=upper left.
    L('pngrow');h('440fb606 48ffc6 4183f805');br('87')
    h('31c9 458b4c243c 49ffc1 49f7d9')
    L('filter');h('31d2 31db 4531d2 4439f1');br('82','noleft')
    h('4889f0 4c29f0 0fb610 4585ed');br('84','noleft')
    h('460fb61408')
    L('noleft');h('4585ed');br('84','noup')
    h('420fb61c0e')
    L('noup');h('4585c0');br('84','filtered')
    h('4489c0 ffc8');br('84','apply')
    h('ffc8');br('84','up')
    h('ffc8');br('85','paeth')
    h('01da d1ea');go('apply')
    L('paeth')
    # pa=abs(up-c), pb=abs(left-c), pc=abs(left+up-2*c).
    h('89d8 4429d0 4189d3 4529d3')
    h('4589da 4101c2')
    h('89c5 f7dd 0f49c5 4489dd f7dd 440f49dd 4489d5 f7dd 440f49d5')
    h('4439d8');br('87','bc')
    h('4439d0');br('86','apply');go('corner')
    L('bc');h('4539d3');br('86','up')
    L('corner');h('31d2 4439f1');br('82','apply')
    h('4585ed');br('84','apply')
    h('4889f0 4c29f0 420fb61408');go('apply')
    L('up');h('89da')
    L('apply');h('0016')
    L('filtered');h('48ffc6 ffc1 413b4c243c');br('82','filter')
    h('418b44243c 4829c6 418b8c2480000000 418b5c242c')
    L('rgb');h('0fb606 83fb03');br('84','index')
    h('83fb02');br('84','truecolor')
    h('83fb06');br('84','truecolor')
    h('69c001010100 83fb04');br('84','grayalpha')
    h('0d000000ff');go('write')
    L('grayalpha');h('0fb65601 c1e218 09d0');go('write')
    L('truecolor');h('8b06 0fc8 c1e808 83fb06');br('85','opaque')
    h('0fb65603 c1e218 09d0');go('write')
    L('opaque');h('0d000000ff');go('write')
    L('index');h('413b442434');br('83')
    h('418b848400010000')
    L('write');h('ab 4c01f6 ffc9');br('85','rgb')
    h('41ffc5 453bac2484000000');br('82','pngrow')
    go('success')

    # Uncompressed BITMAPINFOHEADER, bottom-up and top-down BGR/BGRX.
    L('bmp');h('66813e424d');br('85')
    h('83fa36');br('82')
    h('395602');br('85')
    h('837e0e28');br('85')
    h('66837e1a01');br('85')
    h('837e1e00');br('85')
    h('8b4612 8b5616 418954242c 89d3 f7db 0f49d3');call('area')
    h('0fb64e1c 66837e1c18');br('84','bpp')
    h('66837e1c20');br('85')
    L('bpp')
    h('c1e903 4189cd 0fafc1 83c003 83e0fc 4189c0 0fafc2 8b5e0a 83fb36');br('82')
    h('4801f3 4801d8 4c39f0');br('87')
    h('41837c242c00');br('88','topdown')
    h('4889c3 4c29c3 49f7d8')
    L('topdown');h('498b7c2410')
    L('bmrow');h('4889de 418b8c2480000000')
    L('bmcol');h('0fb706 440fb64e02 41c1e110 4409c8 0d000000ff ab 4c01ee ffc9');br('85','bmcol')
    h('4c01c3 ffca');br('85','bmrow')
    go('success')
    L('area');h('85c0');br('84')
    h('85d2');br('84')
    h('3d00100000');br('87')
    h('81fa00100000');br('87')
    h('4189842480000000 4189942484000000 89c1 0fafca c1e102 413b4c2418');br('87')
    h('81f9'+d(CAP));br('87')
    h('41894c2440 c3')
    L('success');h('418b442440');go('out')
    L('bad');h('31c0')
    L('out');h('498b2424 415f415e415d415c5d5b c3')
    L('deflate');a.raw.extend(inflate());a.labels['crc']=a.labels['deflate']+len(inflate())-1024
    return a.finish()
