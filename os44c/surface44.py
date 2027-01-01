"""Pinned native browser surface. The compositor only sees frozen display records."""
from core44c import (Bytes, EXT, VIEW2, STACK, SURFACE, WORK, CANVAS,
                     controls, d, q)
import struct

DESC=WORK+0x8a000
FONT=EXT+0x8000
# Reuse the R36 shaper, fallback projection, line layout and rasterizer.
# Give this entry its own palette and leave the result in the private canvas.
def glyphs():
    class Face(Bytes):
        def __init__(self):
            super().__init__()
            self.h('53 55 4154 4155 4156 4157 4883ec08 4889fd 49bc'+q(WORK))
            self.r('e9','text')
        def l(self,n):
            super().l(n)
            if n=='nocaret':
                self.h('8b4510 41898424100b0000 8b4518 41898424140b0000 41898424200b0000')
            if n=='blit':self.r('e9','exit')
    return controls.body(Face)


# 12x12 monochrome glyphs, each row stored left to right, high bit first.
ICONS={
 'back':[0,0x040,0x080,0x100,0x200,0x7fe,0x200,0x100,0x080,0x040,0,0],
 'forward':[0,0x020,0x010,8,4,0x7fe,4,8,0x010,0x020,0,0],
 'reload':[0,0x1e2,0x212,0x40a,0x47e,0x400,0x400,0x402,0x204,0x108,0xf0,0],
 'home':[0,0x060,0x090,0x108,0x204,0x402,0x204,0x264,0x264,0x264,0x3fc,0],
 'plus':[0,0,0x060,0x060,0x060,0x3fc,0x3fc,0x060,0x060,0x060,0,0],
 'close':[0,0,0x204,0x108,0x090,0x060,0x060,0x090,0x108,0x204,0,0],
 'restore':[0,0x1fe,0x102,0x7fa,0x40a,0x40a,0x40e,0x408,0x408,0x7f8,0,0],
 'square':[0,0x7fe,0x402,0x402,0x402,0x402,0x402,0x402,0x402,0x402,0x7fe,0],
 'min':[0]*8+[0x7fe,0,0,0],
 'menu':[0,0,0x7fe,0,0,0x7fe,0,0,0x7fe,0,0,0],
 'file':[0,0x3f0,0x218,0x214,0x21c,0x204,0x2f4,0x204,0x2f4,0x204,0x3fc,0],
 'folder':[0,0,0x780,0x47e,0x402,0x7fe,0x402,0x402,0x402,0x7fe,0,0],
 'go':[0,0,0x080,0x040,0x020,0x7f0,0x020,0x040,0x080,0,0,0],
 'z':[0,0,0x7fe,0x7fe,0x01c,0x038,0x070,0x0e0,0x7fe,0x7fe,0,0],
 'wave':[0,0,0,0x383,0x44c,0x030,0,0x383,0x44c,0x030,0,0],
}
INK=0x233447
MUTED=0x526579
FAINT=0xa1afbf
PAPER=0xffffff
ACCENT=0x006f70
BAND=0xdee7f1
RULE=0xd3dde7
FIELD=0xeff3f8
# Frozen metadata followed by 11 rows of 80 bytes.
def surface():
    a=Bytes()
    h,L,j=a.h,a.l,a.r
    def call(t):j('e8',t)
    def br(cc,t):j('0f'+cc,t)
    def go(t):j('e9',t)
    # r15 snapshot, r14 output, r13 window, r12 record, rbp surface
    # width and height are checked again before touching the private surface.
    h('53 55 4154 4155 4156 4157 4883ec08 fc')
    for off,lo,hi in [(16,554,628),(20,422,440)]:
        h('418b45%02x'%off+'3d'+d(lo));br('82','done')
        h('3d'+d(hi));br('87','done')
    h('418b451c c1e00a 49bc'+q(VIEW2)+'4901c4 48bd'+q(SURFACE))
    strings={}
    def X(x):
        if x<0:h('418b4510 05'+d(x))
        else:h('b8'+d(x))
    def Y(y):
        if y<0:h('418b5514 81c2'+d(y))
        else:h('ba'+d(y))
    def W(w):
        if w<=0:h('418b4d10 81c1'+d(w))
        else:h('b9'+d(w))
    def rect(x,y,w,t,color):
        X(x);Y(y);W(w)
        h('be'+d(t)+'41b8'+d(color));call('fill')
    def pill(x,y,w,t,color,corners):
        for i,n in enumerate(corners):
            rect(x+n,y+i,w-2*n,1,color)
            rect(x+n,y+t-1-i,w-2*n,1,color)
        rect(x,y+len(corners),w,t-2*len(corners),color)
    def icon(x,y,kind,ink=INK):
        X(x);Y(y)
        j('488d35','icon_'+kind)
        if ink is not None:h('41b8'+d(ink))
        call('icon')
    def fixed(x,y,s,ink=INK,bg=PAPER,scale=3):
        if isinstance(s,str):
            name='s'+str(len(strings));strings[name]=s.encode()
            j('488d35',name)
        else:
            h('498db424'+d(s))
        X(x);Y(y)
        h('41b8'+d(ink)+'41b9'+d(bg)+'b9'+d(scale));call('string')
    def compare(off,n):h('41837c24%02x%02x'%(off,n))
    def intro():
        # Browser frame, tab strip and three tab slots.
        rect(0,0,0,440,PAPER)
        rect(0,0,0,31,BAND)
        pill(9,6,20,20,ACCENT,[4,2,1,1])
        icon(13,10,'z',PAPER)
        for i in range(3):
            x=36+136*i
            compare(4,i);br('86','add'+str(i))
            compare(0,i);br('85','passive'+str(i))
            for r,n in enumerate((5,3,2,1,1)):rect(x+n,4+r,132-n*2,1,PAPER)
            rect(x,9,132,22,PAPER)
            go('tab'+str(i))
            L('passive'+str(i));rect(x,6,132,23,0xeaf0f6)
            L('tab'+str(i))
            pill(x+9,12,12,12,ACCENT,[3,1])
            icon(x+9,12,'wave',PAPER)
            icon(x+112,12,'close',MUTED)
            labels=['Local file','River journal','Bengali','Reading list']
            for n,label in enumerate(labels):
                compare(48+i*4,n);br('85','title_next%d_%d'%(i,n))
                compare(0,i);br('85','inactive%d_%d'%(i,n))
                fixed(x+26,10,label);go('next_tab'+str(i))
                L('inactive%d_%d'%(i,n));fixed(x+26,10,label,MUTED,0xeaf0f6)
                go('next_tab'+str(i))
                L('title_next%d_%d'%(i,n))
            L('next_tab'+str(i))
        go('tools')
        for i in range(3):
            L('add'+str(i));icon(43+136*i,11,'plus');go('tools')
        L('tools')
        icon(-80,9,'min')
        h('41817d1074020000');br('85','smaller')
        icon(-52,9,'restore');go('exit_button')
        L('smaller');icon(-52,9,'square')
        L('exit_button');icon(-24,9,'close')
        # History availability, a reload, a home, and a local address field.
        # Use the immutable pointer position only while our slot has focus.
        h('41837f4800');br('84','nav_icons')
        h('418b451c 413b07');br('85','nav_icons')
        h('418b4744 412b450c 83e823 83f81a');br('83','nav_icons')
        for i,x in enumerate((18,44,70,96,-49,-19)):
            X(x-11)
            h('418b4f40 412b4d08 29c1 83f916');br('83','no_hover'+str(i))
            pill(x-11,37,22,22,BAND,[5,3,2,1,1])
            L('no_hover'+str(i))
        L('nav_icons')
        for i,off,key in [(0,40,'back'),(1,44,'forward')]:
            h('41b8'+d(FAINT)+'b9'+d(INK))
            compare(off,0);h('440f45c1')
            icon(12+26*i,42,key,None)
        icon(64,42,'reload');icon(90,42,'home')
        compare(16,2);br('85','passive_address')
        pill(111,34,-181,28,ACCENT,[9,6,4,3,2,2,1,1,1])
        L('passive_address')
        pill(113,36,-185,24,FIELD,[8,6,4,3,2,1,1,1])
        icon(123,42,'file',ACCENT)
        fixed(142,40,64,INK,FIELD)
        icon(-91,42,'go',ACCENT)
        icon(-55,42,'folder')
        icon(-25,42,'menu')
        rect(0,64,0,1,RULE)
        compare(32,0);br('84','paper')
        h('418b4d10 418b442424 83f864');br('87','paper')
        h('0fafc1 31d2 6a6459 f7f1 89c1 31c0 6a405a 6a025e 41b8'+d(ACCENT));call('fill')
    intro()
    L('paper')
    # Left margin follows the window width. One line is 30 logical pixels.
    h('31db')
    L('docrow')
    h('6bf350 498db43490000000 0fb60e 83f94c');br('87','skiprow')
    h('0fb67e01 83ff04');br('83','illustration')
    h('85c9');br('84','skiprow')
    h('418b4510 d1e8 2dd2000000 6bd31e 83c246 4883c604 41b8'+d(INK)+'41b9'+d(PAPER)+'41ba02000000')
    h('418b7c2418 01df ffc7 4139bc2488000000');br('84','highlight')
    h('0fb67efd 83ff01');br('85','minor')
    h('83ea03 41b8'+d(0x152f42)+'41ba04000000')
    L('minor');h('83ff03');br('85','anchor')
    h('41b8'+d(ACCENT))
    L('anchor');h('83ff02');br('85','typeset')
    h('41b8'+d(0x0468b9)+'418b7c2418 01df ffc7 41397c2414');br('85','typeset')
    L('highlight')
    h('50 52 51 56 4150 4151 4152 83e806 83ea02 b9c0010000 be1c000000 41b8'+d(0xe1f4f3));call('fill')
    h('415a 4159 4158 5e 59 5a 58 41b9'+d(0xe1f4f3))
    L('typeset');call('draw_text');go('skiprow')
    L('illustration')
    h('83ff07');br('87','skiprow')
    h('83ef04 6bff1e 6bd31e 83c246')
    call('picture')
    L('skiprow');h('ffc3 83fb0b');br('82','docrow')
    # Position thumb. Width is constant while thumb length follows the row count.
    rect(-7,70,4,330,FIELD)
    h('418b4c241c 83f90b');br('86','footer')
    h('b82e0e0000 31d2 f7f1 83f818 6a185e 0f43f0')
    h('b84a010000 29f0 83e90b 418b542418 39ca 0f47d1 f7e2 f7f1 8d5046')
    X(-7);h('6a0459 41b8'+d(0x9eb3c4));call('fill')
    L('footer')
    rect(0,-22,0,22,0xf3f7fa);rect(0,-22,0,1,RULE)
    labels=['Local library','This link is outside your library','Document could not be read',
            'Choose a document in Files','File permission ended','Disk read failed',
            'One file granted','Local address not found','Three tabs open','Type a library name and press Enter']
    for i,t in enumerate(labels):
        compare(12,i);br('85','status'+str(i))
        if i==0:
            compare(32,0);br('84','library')
            fixed(13,-19,'Local file   /   Read only',ACCENT,0xf3f7fa)
            go('count')
            L('library')
        fixed(13,-19,t,ACCENT if i==0 else INK,0xf3f7fa)
        go('count')
        L('status'+str(i))
    L('count')
    # Decimal line number in bounded, compositor-private storage.
    h('48bf'+q(DESC+0x120)+'c60700 418b442418 ffc0 bb0a000000')
    L('decimal');h('31d2 f7f3 80c230 48ffcf 8817 85c0');br('85','decimal')
    h('48b8'+b'   Line '.hex()+'488947f8 488d77f8')
    X(-101);Y(-19);h('41b8'+d(MUTED)+'41b9'+d(0xf3f7fa)+'6a0359');call('string')
    compare(16,1);br('85','blit')
    rect(-171,66,162,127,0xc7d5e3);rect(-173,64,162,127,RULE)
    rect(-172,65,160,125,PAPER)
    for i,t in enumerate(('New tab          T','Open file         O','Reading list     G','Close tab         W')):
        fixed(-158,72+i*30,t)
    L('blit')
    # Half-open intersection with the frozen dirty box.
    h('418b4508 418b550c 418b4d10 01c1 418b7514 01d6')
    h('413b4710 410f424710 413b5714 410f425714 413b4f18 410f474f18 413b771c 410f47771c 29c1');br('86','done')
    h('29d6');br('86','done')
    h('89f3 69fa80020000 01c7 498d3cbe 412b4508 412b550c 69f280020000 01c6 488d74b500')
    L('line');h('57 56 51 f3a5 59 5e 5f 4881c7000a0000 4881c6000a0000 ffcb');br('85','line')
    L('done');h('4883c408 415f 415e 415d 415c 5d 5b c3')
    routines(a)
    for tag,s in strings.items():
        L(tag);a.raw.extend(s+b'\0')
    for name,rows in ICONS.items():
        L('icon_'+name);a.raw.extend(struct.pack('<12H',*rows))
    return a.finish()


def routines(a):
    h,j,L=a.h,a.r,a.l
    def br(cc,n):j('0f'+cc,n)
    # Fill and icon coordinates are supplied only by the painter.
    L('fill');h('85c9');br('84','ret')
    h('69d280020000 01d0 488d7c8500 4489c0')
    L('fillrow');h('51 57 f3ab 5f 59 4881c7000a0000 ffce');br('85','fillrow')
    L('ret');h('c3')
    L('icon');h('69d280020000 01d0 488d7c8500 6a0c59')
    L('ir');h('0fb706 4883c602 31d2')
    L('ic');h('a900080000');br('84','off')
    h('44890497')
    L('off');h('d1e0 ffc2 83fa0c');br('82','ic')
    h('4881c7000a0000 ffc9');br('85','ir');h('c3')
    L('string');h('4189ca 31c9')
    L('len');h('803c0e00');br('84','draw_text')
    h('ffc1 83f930');br('82','len')
    # EAX/EDX position, ESI pointer (64-bit RSI), ECX byte count,
    # R8/R9 palette, R10 scale (2, 3 or 4 for a larger heading).
    L('draw_text');h('85c9');br('84','ret')
    h('53 4154 4155 4156 4157 4989c4 4189d5 4589d6 49bf'+q(DESC))
    h('41c74708c0030000 41c7470c36000000 45894710 41c7471406000000 45894f18')
    h('41894f1c 41894f20 41894f24 498d7f28 f3a4 4c89ff 48b8'+q(FONT)+'ffd0')
    # Limit the address to the field width and all text to the private plane.
    h('bb80020000 4429e3 4183fd28');br('85','tab_width')
    h('488b442410 8b5810 81ebe7000000')
    j('e9','scale_test');L('tab_width');h('4183fd0a');br('85','scale_test');h('bb54000000');L('scale_test');h('4183fe04');br('84','title_size')
    h('b8c0030000 31d2 41f7f6 39c3 0f47d8 b836000000 31d2 41f7f6 4189c7')
    j('e9','start_text')
    L('title_size');h('41bf24000000')
    L('start_text');h('4569ed80020000 4501e5 4e8d6cad00 4531e4')
    L('drawline');h('4489e0 410fafc6 4183fe04');br('85','sy')
    h('416bc403 d1e8')
    L('sy');h('69c0000f0000 48be'+q(CANVAS)+'4801c6 31ff')
    L('drawpixel');h('89f8 410fafc6 4183fe04');br('85','sx')
    h('6bc703 d1e8')
    L('sx')
    # 2x2 antialiasing of the glyph atlas. Only read within the 960x54 canvas.
    h('3dbe030000');br('87','row_end')
    h('488d1486 f30f7e02 f30f7e8a000f0000 660fe0c1 660f6fc8 660f73d120 660fe0c1 66410f7e44bd00')
    h('ffc7 39df');br('82','drawpixel')
    L('row_end');h('4981c5000a0000 41ffc4 4539fc');br('82','drawline')
    h('415f 415e 415d 415c 5b c3')
    picture(a)


def picture(a):
    # Local river.pzi. Each record describes a horizontal trapezoid using
    # two pairs of edge coordinates. The guest evaluates both edges at the
    # requested scanline so a partial image can begin at any retained strip.
    h,j,L=a.h,a.r,a.l
    def br(cc,n):j('0f'+cc,n)
    L('picture');h('53 4154 4155 4156 4157 4189fc 418b4510 d1e8 2dd2000000 69d280020000 01d0 4c8d6c8500 41be1e000000')
    L('sky');j('4c8d3d','shapes')
    L('shape');h('410fb607 3dff000000');br('84','next_scan')
    h('4489e3 29c3');br('82','next_shape')
    h('450fb64701 4439c3');br('83','next_shape')
    for offset in (2,6):
        h('410fb74f%02x 410fb747%02x'%(offset,offset+2)+'29c8 0fafc3 99 41f7f8 01c8')
        if offset==2:h('498d7c8500 4189c1')
    h('4429c8');br('86','next_shape')
    h('89c1 418b470a f3ab')
    L('next_shape');h('4983c70e');j('e9','shape')
    L('next_scan');h('4981c5000a0000 41ffc4 41ffce');br('85','sky')
    h('415f 415e 415d 415c 5b c3')
    L('shapes')
    def band(y,stop,left,right,ink,l2=None,r2=None):
        a.raw.extend(struct.pack('<BB4HI',y,stop-y,left,left if l2 is None else l2,
                                 right,right if r2 is None else r2,ink))
    for y,c in enumerate([0xffdfbd,0xffdbb2,0xffd6a6,0xffd09d,0xffc593,0xffbb84]):
        band(y*10,y*10+10,0,420,c)
    for y,r in enumerate([4,7,9,11,12,13,14,15,16,16,17,17,18,18,18,19,19,19,19,19]):
        for row in (16+y,55-y):
            band(row,row+1,267-r,267+r,0xfff7cf)
    def peaks(points,base,ink):
        for (x,y),(x1,y1) in zip(points,points[1:]):
            band(max(y,y1),base,x,x1,ink)
            if y<y1:band(y,y1,x,x,ink,x,x1)
            if y>y1:band(y1,y,x1,x1,ink,x,x1)
    peaks([(0,35),(42,18),(92,44),(140,26),(184,46),(216,38),(269,57),(320,35),(344,42),(405,20),(420,29)],60,0xd38271)
    peaks([(0,23),(28,32),(79,37),(100,48),(144,41),(178,56),(220,49),(260,60),(310,51),(352,34),(380,39),(420,23)],61,0x8a6673)
    peaks([(0,30),(26,35),(43,47),(78,43),(134,56),(155,58),(208,60),(298,60),(326,54),(378,50),(420,38)],62,0x3b5c68)
    for y,c in enumerate([0xffcf99,0xf5b88a,0xe19e7e,0xbe8380,0x966f7b,0x675e74]):
        band(60+y*10,70+y*10,0,420,c)
    for y,x,w in [(62,253,30),(65,261,19),(69,244,41),(72,251,33),(75,263,11),(78,249,49),(81,260,26),(85,240,53),(89,249,31),(94,259,25),(102,237,43),(106,263,15),(115,242,39)]:
        band(y,y+2,x,x+w,0xffe7ae)
    for y,x,w in [(66,100,60),(72,69,45),(77,193,19),(80,130,34),(89,82,39),(92,191,30),(94,294,55),(101,130,76),(110,173,57),(82,307,75),(86,323,48),(115,286,41)]:
        band(y,y+1,x,x+w,0xffc193)
    for y,stop,left,right,x,z in [(47,61,0,4,0,113),(61,66,0,144,0,26),(56,63,420,420,317,420),
        (63,66,300,420,395,420),(88,120,0,0,0,180),(100,120,420,420,293,420),
        (74,80,0,10,0,64),(80,85,0,64,0,7)]:
        band(y,stop,left,right,0x204757,x,z)
    for x,y,r in [(3,20,11),(17,26,8),(29,30,8),(36,42,6),(409,27,9),(391,41,7),(380,43,7),(58,46,4)]:
        band(y,60,x,x,0x204757,max(0,x-r),min(x+r,420))
    # Lateen sail and its reflection.
    band(81,87,153,215,0x163947,165,204)
    band(47,82,188,190,0x163947)
    band(48,78,186,186,0xfff6dc,162,186)
    band(54,78,192,192,0xb44435,192,204)
    band(89,91,165,205,0x845265)
    band(94,95,175,198,0x845265)
    for x,y in ((89,17),(109,10),(126,20),(321,24)):
        band(y,y+4,x,x+3,0x403949,x+6,x+7)
        band(y,y+4,x+11,x+14,0x403949,x+6,x+7)
    h('ff')
