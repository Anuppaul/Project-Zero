"""Zero Browser. Direct x86-64 bytes, rel32 fixups and PZAPP006 segment placement."""
from pathlib import Path
import struct
import sys
import re

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'os43u'))
from lab43u import lab
from registry_abi import U, VA, d, q

dist = lab.dist
IDENT = 0x40204401
RO, ROWS = VA + 0x14000, VA + 0x15000
TITLE = b'Zero Browser'
COLUMNS = 20
# Ceil of single-glyph 32 px advances for U+0020..007E in the pinned SDK.
ADVANCES = bytes.fromhex(
    '090d1115131b180b0e0e1413090b090f121212121212121212120a0a13131311'
    '1d15151518121118180b0914111e1919141914121218141e1313130e0f0e130e'
    '0912141014130c1414090912091e141414140e100c14111a1111100d120f13')
BUDGET = 342


def directory(pages):
    # File placement only. HTML goes into the RO segment verbatim.
    if not 1 <= len(pages) <= 8:
        raise ValueError('need 1..8 files')
    ro = bytearray(320)
    struct.pack_into('<I4s12s5I12s', ro, 0, IDENT, b'PZ40', TITLE,
                     106, 38, 424, 434, 0x14283e, TITLE.upper())
    for i, (name, data) in enumerate(pages.items()):
        if not re.fullmatch('[A-Za-z0-9_-]{1,18}[.]html', name):
            raise ValueError(name)
        if not data or len(data) > 4096-len(ro):
            raise ValueError('empty file or RO capacity exceeded')
        struct.pack_into('<24sII', ro, 64+32*i, name.encode(), len(ro), len(data))
        ro.extend(data)
    return bytes(ro).ljust(4096, b'\0')


def book(folder=HERE/'pages'):
    first = folder/'index.html'
    return directory({p.name: p.read_bytes() for p in
                      [first]+sorted(p for p in folder.glob('*.html') if p != first)})


def parser():
    # SysV (4096-byte row page, input, uint32 length, 4096-byte book).
    # rbx row cursor, r12d complete rows, r13d style/target/link ordinal,
    # r14 directory, r15 input end. r8d line columns, r9d/r10d pending bytes/columns.
    a = dist.f.k.Bytes()
    h, L, j = a.h, a.l, a.r
    def call(label): j('e8', label)
    def go(label): j('e9', label)
    def br(cc, label): j('0f'+cc, label)
    literals = {}
    def match(s, label):
        name = 'lit'+str(len(literals))
        literals[name] = s.encode()+b'\0'
        j('488d15', name)
        call('accept')
        br('84', label)

    h('53 55 4154 4155 4156 4157 fc 4881ec80000000 4889e5')
    h('4989ce 89d2 4c8d3c16 4889fb 31c0 b900020000 f348ab')
    h('4531e4 4531ed 4531c0 4531c9 4531d2 894550 48894558')
    h('81fa00100000'); br('87','full')
    L('scan')
    h('4c39fe'); br('83','end')
    h('8a06 3c3c'); br('84','tag')
    h('3c26'); br('84','entity')
    for c in ('20','09','0d','0a'):
        h('3c'+c); br('84','space')
    h('3c20'); br('82','encoding')
    h('3c7f'); br('82','plain')
    # Bengali UTF-8 only in addition to printable ASCII.
    h('3ce0'); br('85','encoding')
    h('488d4603 4c39f8'); br('87','encoding')
    h('8a4601 24fe 3ca6'); br('85','encoding')
    h('8a4602 24c0 3c80'); br('85','encoding')
    h('4183fa%02x'%COLUMNS); br('83','full')
    h('83455820 817d58'+d(BUDGET)); br('87','full')
    h('0fb706 664289440d00 8a4602 4183c102 4883c603'); go('store')
    L('space'); h('48ffc6'); call('word'); go('scan')
    L('entity')
    for s, value in [('amp',38),('lt',60),('gt',62),('quot',34),('apos',39),('nbsp',32)]:
        match('&'+s+';', 'char'+str(value))
    go('invalid')
    for c in (38,60,62,34,39,32):
        L('char'+str(c)); h('b0%02x'%c); go('ascii')
    L('plain'); h('48ffc6')
    L('ascii')
    j('4c8d1d', 'widths')
    h('0fb6d0 83ea20 410fb61413 035558 81fa'+d(BUDGET)); br('87','split')
    h('4183fa%02x'%COLUMNS); br('83','split')
    h('895558'); go('store')
    L('split')
    # Split only long all-ASCII runs. Never split a Bengali word.
    h('4539ca'); br('85','full')
    h('50'); call('word'); call('line'); h('58'); go('ascii')
    L('store'); h('4288440d00 41ffc1 41ffc2'); go('scan')

    L('tag')
    for tag in ('html','body','strong','b','em','i','span'):
        match('<'+tag+'>','scan')
        match('</'+tag+'>','scan')
    match('<!doctype html>', 'scan')
    call('word'); call('line')
    match('</a>', 'endlink')
    match('</h1>', 'endhead')
    match('</h2>', 'endhead2')
    h('4585ed'); br('85','invalid')
    for tag in ('p','/p','br','br/','br /','ul','/ul','li','/li','div','/div'):
        match('<'+tag+'>','scan')
    match('<h1>', 'headline')
    match('<h2>', 'headline2')
    match('<a href="', 'link')
    go('invalid')
    L('headline2'); h('41bd03000000'); go('scan')
    L('headline'); h('41bd01000000'); go('scan')
    L('endhead')
    h('4183fd01'); br('84','clear')
    go('invalid')
    L('endhead2'); h('4183fd03'); br('85','invalid'); go('clear')
    L('endlink')
    h('4180fd02'); br('85','invalid')
    h('443b6554'); br('84','invalid')
    L('clear'); h('4531ed'); go('scan')

    # Local href resolution is an exact, case-sensitive lookup. No paths,
    # I/O, decoding, or external handler for unknown destinations.
    L('link'); h('44896554 4989f3')
    L('quote'); h('4c39fe'); br('83','invalid')
    h('8a06 3c22'); br('84','quoted')
    h('3c21'); br('82','invalid')
    h('3c7e'); br('87','invalid')
    h('3c3c'); br('84','invalid')
    h('3c3e'); br('84','invalid')
    h('48ffc6'); go('quote')
    L('quoted')
    h('4889f2 4c29da'); br('84','invalid')
    h('48ffc6 4c39fe'); br('83','invalid')
    h('803e3e'); br('85','invalid')
    h('48ffc6 ff4550 817d50ff000000'); br('87','full')
    h('448b6d50 41c1e510 4181cd02ff0000 83fa17'); br('87','scan')
    h('56 498d7e40 31c0')
    L('lookup'); h('ffc0 4c89de 89d1 57 f3a6 5f'); br('85','nextname')
    h('803c1700'); br('84','resolved')
    L('nextname'); h('4883c720 83f808'); br('82','lookup')
    h('5e'); go('scan')
    L('resolved'); h('5e 4181e5ff00ffff c1e008 4109c5'); go('scan')

    # Consume only a complete literal. Fold uppercase ASCII in markup.
    L('accept'); h('4889f1')
    L('compare'); h('803a00'); br('84','acceptok')
    h('4c39f9'); br('83','miss')
    h('8a01 3c41'); br('82','cmpbyte')
    h('3c5a'); br('87','cmpbyte')
    h('0c20')
    L('cmpbyte'); h('3a02'); br('85','miss')
    h('48ffc1 48ffc2'); go('compare')
    L('miss'); h('31c0 ffc0 c3')
    L('acceptok'); h('4889ce c3')

    L('word')
    h('4585c9'); br('84','return')
    h('8b4558 03455c 83c009 3d'+d(BUDGET)); br('87','wrap')
    h('438d440201 83f8%02x'%COLUMNS); br('86','room')
    L('wrap')
    call('line')
    L('room')
    h('4183fc30'); br('83','full')
    h('6644896b01 4489e8 c1e810 884303 0fb603 488d7c0304 4585c0'); br('84','copy')
    h('c60720 48ffc7 41ffc0 fe03 83455c09')
    L('copy')
    h('56 4889ee 4489c9 f3a4 5e 44000b 8b4558 01455c c7455800000000 4501d0 4531c9 4531d2 c3')
    L('line')
    h('4585c0'); br('84','return')
    h('41ffc4 4883c350 4531c0 c7455c00000000')
    L('return'); h('c3')
    L('end')
    h('4585ed'); br('85','invalid')
    call('word'); call('line')
    h('4489e0 85c0'); br('84','invalid'); go('exit')
    for label, errno in [('invalid',22),('full',28),('encoding',84)]:
        L(label); h('b8'+d(2**32-errno)); go('exit')
    L('exit')
    h('4889ec 4881c480000000 415f 415e 415d 415c 5d 5b c3')
    L('widths'); a.raw.extend(ADVANCES)
    for label, value in literals.items():
        L(label); a.raw.extend(value)
    return a.finish()


def program():
    # Private U+0x200 dwords: page (1 based), top (0 based), focus (1 based),
    # rows, history depth, status, completed renders. 16 entries plus one staging record at +0x300.
    a = dist.f.k.Bytes()
    h, L, j = a.h, a.l, a.r
    def call(label): j('e8', label)
    def go(label): j('e9', label)
    def br(cc, label): j('0f'+cc, label)
    def op(n): h('6a%02x58 cd80'%n)
    def check(): h('4885c0'); br('85','fatal')
    def field(off,n): h('c785'+d(off)+d(n))
    h('48bd'+q(U)+'fc 48be'+q(RO+20)+'488dbd00010000 6a0459 f348a5')
    h('48c7454808000000')
    call('who'); op(0x32); check()
    h('488dbd00020000 31c0 6a2059 f348ab')
    field(0x200,1)
    L('load')
    h('48b9'+q(RO)+'8b8500020000 ffc8 83f807'); br('87','fatal')
    h('c1e005 488d440140 8b7018 8b501c 81fe40010000'); br('82','fatal')
    h('81fe00100000'); br('83','fatal')
    h('b800100000 29f0 39c2'); br('87','fatal')
    h('4801ce 48bf'+q(ROWS)); call('parse')
    h('85c0'); br('89','parsed')
    field(0x214,2)
    h('83bd1002000000'); br('85','pop')
    h('31c0')
    L('parsed'); h('89850c020000')
    # Commit a history eviction only after successful parsing. If the new
    # document is unreadable, the pop above restores even a full stack.
    h('83bd1002000010'); br('86','paint')
    h('488dbd00030000 488d770c 6a3059 f3a5 ff8d10020000'); go('paint')

    L('event'); h('48ff4540'); op(1); call('who'); op(0x36)
    for code, target in [(1,'close'),(49,'next'),(28,'enter'),(14,'back'),
                         (0x148,'up'),(0x150,'down'),(0x149,'pageup'),(0x151,'pagedown'),
                         (0x147,'home'),(0x14f,'end')]:
        h('3d'+d(code)); br('84',target)
    go('event')
    L('next')
    h('8b8508020000 8b8d0c020000 85c9'); br('84','event')
    h('31d2 85c0'); br('85','active')
    h('8b8504020000'); go('seek')
    L('active')
    call('row'); h('8a5603')
    L('seek'); h('ffc0 3b850c020000'); br('86','testrow')
    h('b801000000 31d2')
    L('testrow'); call('row')
    h('807e0102'); br('85','skip')
    h('385603'); br('85','select')
    L('skip'); h('ffc9'); br('85','seek'); go('event')
    L('select')
    h('898508020000 ffc8 3b8504020000'); br('82','move')
    h('83e805 3b8504020000'); br('8f','move'); go('ok')
    L('enter')
    h('8b8508020000 85c0'); br('84','next')
    call('row')
    h('0fb65602 83fa08'); br('87','blocked')
    h('85d2'); br('84','blocked')
    h('8b8510020000')
    h('6bf80c 488dbc3d00030000 488db500020000 6a0359 f3a5')
    h('ffc0 898510020000 899500020000 48c7850402000000000000')
    field(0x214,0); go('load')
    L('blocked'); field(0x214,1); go('paint')
    L('back')
    h('83bd1002000000'); br('84','event')
    field(0x214,0)
    L('pop')
    h('ff8d10020000 6bb5100200000c 488db43500030000 488dbd00020000 6a0359 f3a5')
    go('load')
    L('home'); h('31c0'); go('scroll')
    L('end'); h('8b850c020000'); go('scroll')
    for name,delta in [('up',-1),('down',1),('pageup',-6),('pagedown',6)]:
        L(name); h('8b8504020000 83c0%02x'%(delta&255)); go('scroll')
    L('scroll')
    # Never leave a hidden link active.
    field(0x208,0)
    L('move')
    h('8b8d0c020000 83e906 39c8 0f4fc1 31d2 85c0 0f48c2 898504020000')
    L('ok')
    h('83bd0c02000000'); br('84','event')
    field(0x214,0)
    L('paint')
    h('31db')
    L('view')
    h('488dbd00010000 31c0 6a1059 f348ab 488dbd00010000')
    h('c70708000000 6bc339 83c001 894704 c7470890010000 c7470c38000000')
    h('c74710cadcec00 c7471406000000 83fb06'); br('84','bar')
    h('8b8504020000 8d441801 3b850c020000'); br('87','pad')
    call('row')
    h('807e0100'); br('84','text')
    h('807e0102'); br('84','anchor')
    h('c747107adbf900 c7471408000000 c7471801000000'); go('text')
    L('anchor')
    h('c747106be5a500 c7471408000000 3b8508020000'); br('85','text')
    h('c74710fffbce00 c7471801000000'); go('text')
    L('pad'); j('488d35','blank'); go('text')
    L('bar')
    h('c74710bea99400 83bd1402000001'); br('84','refuse')
    h('83bd1402000002'); br('84','error')
    j('488d35','hint'); go('text')
    L('refuse'); j('488d35','offline'); go('warn')
    L('error'); j('488d35','invalid')
    L('warn'); h('c747108d95ff00')
    L('text')
    h('0fb60e 89ca 488d4728 807e0102'); br('85','caption')
    h('66c7003e20 4883c002 83c202')
    L('caption')
    h('89571c 895720 895724 4883c604 4889c7 f3a4')
    h('53'); call('who'); op(0x38); h('5b'); check()
    h('ffc3 83fb07'); br('82','view')
    h('48c7457801000000 ff8518020000'); go('event')
    L('who'); h('488b4d10 488b5500 c3')
    L('row'); h('6bf050 49bb'+q(ROWS-80)+'4c01de c3')
    L('close'); call('who'); op(0x35); op(2)
    L('fatal'); h('0f0b')
    for label,text in [('hint',b'N Link  Enter  Bksp'),('offline',b'Local links only'),
                       ('invalid',b'Cannot read page'),('blank',b' ')]:
        L(label); a.raw.extend(struct.pack('<I',len(text))+text)
    L('parse'); a.raw.extend(parser())
    return a.finish()


def message(ro=None):
    return dist.message(IDENT, 1, 8, 2, program(), book() if ro is None else ro, bytes(4096))
