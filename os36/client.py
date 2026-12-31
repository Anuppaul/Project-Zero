"""Reusable Ring 3 event, text and timeline components. Literal bytes and records."""
import struct
from registry_abi import U,d,q

def control(x,y,w,h,color,kind,value=0,text='',hint=b''):
    src=text.encode() if isinstance(text,str) else text
    assert len(src)<=84
    assert len(hint)<=4
    return struct.pack('<10I84s4s',x,y,w,h,color,kind,value,len(src),len(src),len(src),src,hint)

def keys():
    rows={2:'1234567890-=',16:'qwertyuiop[]',30:"asdfghjkl;'`",43:'\\zxcvbnm,./',57:' ',28:'\n'}
    en={start+j:c for start,line in rows.items() for j,c in enumerate(line)}
    caps={k:c.upper() for k,c in en.items()}
    for start,line in [(2,'!@#$%^&*()_+'),(26,'{}'),(39,':"~'),(43,'|'),(51,'<>?')]:
        caps.update({start+j:c for j,c in enumerate(line)})
    bn=dict(en);shift=dict(caps)
    for start,line,alt in [(2,'১২৩৪৫৬৭৮৯০-=','ৎঋএঐঔৠৢৣৄওড়৳'),(16,'ঙযেরতয়ুিওপড়ঢ়','ঞঐএঋথঔঊঈোডঢঠ'),
                           (30,'াসদফগহজকল্ৎঁ','আশধঊঘঃঝখঌঅইউ'),(43,'ংজষচভবনম,।/','ৃশসছৌভণৈীূট')]:
        bn.update({start+j:c for j,c in enumerate(line)})
        shift.update({start+j:c for j,c in enumerate(alt)})
    return b''.join(table.get(i,'').encode().ljust(3,b'\0') for table in (en,bn,caps,shift) for i in range(58))

def emit(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n):j('0f'+c,n)
    def go(n):j('e9',n)
    def call(n):j('e8',n)
    def match(n,dest):h('3d'+d(n));br('84',dest)
    def send(k):h('bb'+d(k));call('submit')
    def op(n):h('6a%02x58cd80'%n)
    # RDI=private data. RBP points at eight private control records.
    L('submit');h('57 51 89de c1e607 4801ee 4881c700010000 6a1059 f348a5 59 5f')
    op(0x38);h('4885c0');br('85','bad');h('c3')
    L('events')
    h('48ff4740 6a0158cd80')
    h('83bf8000000000');br('84','poll')
    op(0x3a)
    # Elapsed guest ticks, saturated to 128, sampled in 32 intervals with quadratic ease-out.
    h('482b8788000000 48c1e802 4883f820');br('82','fraction')
    h('6a2058 c7878000000000000000')
    L('fraction');h('3b8790000000');br('84','poll')
    h('898790000000 898578020000 51 52 6a4059 29c1 0fafc1 0faf8794000000 99 b900040000 f7f9 5a 59 038798000000 898518020000')
    send(4)
    L('poll');op(0x36);h('4885c0');br('88','events')
    h('48894760 48ff4758')
    for code,name in [(1,'close'),(60,'locale'),(61,'layer'),(62,'all'),(63,'animate'),(64,'toggle'),(65,'action'),
                      (66,'extend'),(0x148,'up'),(0x150,'down'),(0x147,'home'),(0x14f,'end'),
                      (0x14b,'left'),(0x14d,'right'),(14,'back'),(0x153,'delete')]:match(code,name)
    h('83f83a');br('83','events')
    # Three-byte UTF-8 scalar or one ASCII byte. No injected strings.
    h('448b879c000000 456bc03a 4401c0 6bc003');j('4c8d0d','keyboard')
    h('4901c1 450fb611 4585d2');br('84','events')
    h('41bb01000000 4180fa80');br('82','replace')
    h('41bb03000000');go('replace')
    L('close');op(0x35);h('6a0258cd80')
    L('bad');h('0f0b')
    L('locale');h('83b79c00000001 83b59800000001');send(1);go('events')
    L('layer');h('83b79c00000002 83b59801000001');send(3);go('events')
    L('toggle');h('83b51801000001');send(2);go('events')
    L('action');call('activate');send(0);send(6);go('events')
    L('extend');h('83b7a000000001');go('events')
    L('animate')
    op(0x3a)
    h('48898788000000 8b8518020000 898798000000 448b8598020000 4129c0 44898794000000')
    h('c7878000000001000000 c7879000000000000000');go('events')
    L('up');h('83bd9802000064');br('83','events')
    h('8385980200000a');go('slider')
    L('down');h('83bd9802000000');br('84','events')
    h('83ad980200000a')
    L('slider');send(5);go('events')
    # Boundary search uses the actual SDK Unicode data, including conjuncts.
    L('bounds')
    h('57 51 4889ee 4881c700010000 6a1059 f348a5 59 5f')
    op(0x39);h('4885c0');br('8e','bad')
    h('4c8d8700030000 448b5520')
    L('scan');h('453910');br('83','found')
    h('4983c008 ffc8');br('85','scan');go('bad')
    L('found');h('c3')
    L('left');call('bounds');h('4585d2');br('84','move')
    h('458b50f8');go('move')
    L('right');call('bounds');h('83f801');br('86','move')
    h('458b5008');go('move')
    L('home');h('4531d2');go('move')
    L('end');h('448b551c')
    L('move');h('44895520 83bfa000000000');br('85','paint')
    h('44895524');go('paint')
    L('all');h('8b451c 894520 c7452400000000');go('paint')
    L('back');call('bounds');h('443b5524');br('85','remove')
    h('4585d2');br('84','events')
    h('418b40f8 894524');go('remove')
    L('delete');call('bounds');h('443b5524');br('85','remove')
    h('83f801');br('86','events')
    h('418b4008 894524')
    L('remove');h('4531db')
    # Stage prefix, new scalar and suffix before publishing. Refuse overflow
    # without consuming the selection or changing any bytes.
    L('replace')
    h('448b4520 448b5524 4539d0');br('86','sorted')
    h('4587d0')
    L('sorted');h('8b451c 4429d0 4401c0 4401d8 83f854');br('87','events')
    h('57 51 50 4881c700020000 488d7528 4489c1 f3a4 4c89ce 4489d9 f3a4')
    h('8b4d1c 4429d1 4a8d741528 f3a4 58 89451c 89c1 488b742408 4881c600020000 488d7d28 f3a4')
    h('6a5459 29c1 31c0 f3aa 59 5f 4501d8 44894520')
    # A newly joined grapheme can include the old suffix. Snap forward.
    call('bounds');h('418b00 894520 894524 c787a000000000000000')
    L('paint');send(0);go('events')
    L('keyboard');a.raw.extend(keys())
