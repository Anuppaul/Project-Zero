"""Browser v3. Native tabs, history, toolbar, input routing and signed local book."""
import struct
from core44c import (HERE, files, base, Bytes, reader44, d, q, patch, PAINT, PICK,
                     TASK, BIG, SMALL, IDENT, U)
RO,ROWS,dist=base.RO,base.ROWS,base.dist
NAMES=('river.html','bangla.html','guide.html')
ORIGINAL=base.parser


def book():
    ro=bytearray(base.directory({name:(HERE/'pages'/name).read_bytes() for name in NAMES}))
    struct.pack_into('<5I',ro,20,*BIG,0xffffff)
    return bytes(ro)


def parser():
    # One local image resource. Its 120px height occupies four consecutive
    # 30px row records, allowing scroll, rewind and refill within the image.
    tag=b'<img src="river.pzi">'
    class Article(dist.f.k.Bytes):
        def l(self,n):
            super().l(n)
            if n!='tag':return
            h,j=self.h,self.r
            h('488d46%02x 4c39f8'%len(tag));j('0f87','markup')
            for i in range(0,20,4):
                h('817e%02x'%i+tag[i:i+4].hex());j('0f85','markup')
            h('807e14'+tag[-1:].hex());j('0f85','markup')
            h('4585ed');j('0f85','invalid')
            h('4883c6%02x'%len(tag));j('e8','word');j('e8','line')
            for i in range(4):
                h('4183fc30');j('0f83','full')
                h('c64301%02x 41b801000000'%(4+i));j('e8','line')
            j('e9','scan');super().l('markup')
    # 44 scalars and 760 conservative advance units fit in 76 payload
    # bytes even with Bengali (32 units for 3 bytes, 9 minimum for ASCII).
    with patch.object(dist.f.k,'Bytes',Article),patch.object(base,'BUDGET',760),patch.object(base,'COLUMNS',44):
        return ORIGINAL()


def shell(a):
    h,j,L=a.h,a.r,a.l
    def br(cc,n):j('0f'+cc,n)
    def go(n):j('e9',n)
    def call(n):j('e8',n)
    def op(n):h('6a%02x58 cd80'%n)
    def get(off):h('8b85'+d(off))
    def put(off):h('8985'+d(off))
    def set32(off,x):h('c785'+d(off)+d(x))
    def cmp(off,n):h('83bd'+d(off)+'%02x'%n)
    def key(code,target):h('3d'+d(code));br('84',target)
    def loadtab():
        get(0x21c);h('6bc070 488d9c0580020000')
    def request(n):
        h('bb'+d(n));call('who');op(0x3a)
    # Each 112-byte tab has a separate page, top, focus, history cursor,
    # high-water mark and 17 packed page/top/focus snapshots.
    L('remember')
    loadtab()
    h('4889df 488db500020000 6a0359 f3a5 8b4b0c 8a03 8a6304 6689448b14 8a4308 88448b16 c3')
    L('visit')
    h('52');call('remember');h('5a 837b0c10');br('82','advance')
    h('488d7318 488d7b14 6a0859 f348a5 ff4b0c')
    L('advance');h('ff430c 8b430c 894310 899500020000 48c7850402000000000000')
    set32(0x214,0);go('load')
    L('previous_doc');call('remember');h('837b0c00');br('84','event')
    h('ff4b0c');go('restore')
    L('next_doc');call('remember');h('8b430c 3b4310');br('83','event')
    h('ff430c')
    L('restore')
    h('8b4b0c 488d748b14 488dbd00020000')
    for _ in range(3):h('0fb606 ab 48ffc6')
    set32(0x214,0);go('load')
    L('savebook')
    call('remember');get(0x200);put(0x508)
    get(0x208);put(0x514)
    get(0x204);put(0x518);put(0x58c)
    get(0x20c);put(0x51c)
    h('8b430c');put(0x528);h('8b4310 2b430c');put(0x52c)
    set32(0x520,0)
    h('48b8'+b'zero://\0'.hex()+'48898540050000')
    get(0x200);h('ffc8 c1e005 48be'+q(RO+64)+'4801c6 488dbd47050000 6a0359 f348a5')
    go('metadata')
    L('filepaint')
    set32(0x508,0);set32(0x514,0);set32(0x520,1)
    set32(0x528,1);set32(0x52c,0)
    get(0x4a0);put(0x518);h('2b8590040000');put(0x58c)
    get(0x49c);put(0x51c)
    h('486b852804000064 31d2 48f7b538040000');put(0x524)
    h('48b8'+b'file:///'.hex()+'48898540050000 488db540040000 488dbd48050000 6a0859 f348a5')
    # Keep non-ASCII filename bytes out of the address editor.
    h('488dbd48050000 6a4059')
    L('safe_name');h('8a07 84c0');br('84','metadata')
    h('3c20');br('82','substitute')
    h('3c7f');br('82','name_next')
    L('substitute');h('c6073f')
    L('name_next');h('48ffc7 ffc9');br('85','safe_name')
    L('metadata')
    get(0x270);put(0x588)
    for src,dst in [(0x21c,0x500),(0x220,0x504),(0x214,0x50c),(0x228,0x510),
                    (0x280,0x530),(0x2f0,0x534),(0x360,0x538)]:
        get(src);put(dst)
    cmp(0x4a8,0);br('84','bookonly')
    get(0x21c);h('c784853005000000000000')
    cmp(0x4b0,0);br('84','bookonly')
    set32(0x50c,6)
    L('bookonly')
    cmp(0x228,2);br('85','publish')
    h('488db530020000 488dbd40050000 6a0859 f348a5')
    get(0x22c);h('66c78405400500007c00')
    set32(0x50c,9)
    L('publish')
    request(PAINT)
    h('4885c0');br('85','fatal')
    h('48c7457801000000 ff8518020000 c3')
    L('refresh_ui')
    cmp(0x4a8,0);br('84','paint')
    go('viewport')
    L('input')
    h('85c0');br('88','idle')
    set32(0x270,0)
    h('a900000040');br('85','click')
    cmp(0x228,2);br('84','typing')
    cmp(0x228,1);br('85','commands')
    set32(0x228,0);key(1,'refresh_ui')
    L('commands')
    for code,t in [(20,'add_tab'),(17,'remove_tab'),(38,'location'),(50,'menu'),(34,'guide'),
                   (24,'files'),(35,'start'),(19,'reload'),(63,'reload'),(0x14b,'left'),(0x14d,'right'),
                   (2,'tab_0'),(3,'tab_1'),(4,'tab_2'),(33,'size')]:
        key(code,t)
    L('route')
    cmp(0x4a8,0);br('85','file_keys')
    go('book_keys')
    L('idle');cmp(0x4a8,0);br('85','file_events');go('event')
    L('files');set32(0x228,0);request(PICK);go('refresh_ui')
    L('tasks');request(TASK);go('idle')
    L('menu');h('83b52802000001');go('refresh_ui')
    L('left');cmp(0x4a8,0);br('85','leave_file');go('previous_doc')
    L('right');cmp(0x4a8,0);br('85','idle');go('next_doc')
    L('reload');cmp(0x4a8,0);br('85','restart')
    set32(0x214,0);go('load')
    L('size');h('83b52402000001');br('84','bigger')
    j('488d35','small_size');go('set_size')
    L('bigger');j('488d35','big_size')
    L('set_size');h('488dbd00010000 48a5 48a5');call('who');op(0x34)
    h('4885c0');br('85','fatal');go('refresh_ui')
    # Navigating away ends disk authority before changing tabs or documents.
    # Reset RSP to the saved file-entry frame, preserving the return address.
    L('detach')
    cmp(0x4a8,0);br('84','attached')
    h('415a 488ba580040000 4152 52 6a0258');call('file_call');h('5a')
    h('488dbd20040000 b97c010000 31c0 f348ab')
    L('attached');set32(0x228,0);set32(0x214,0);h('c3')
    for name,num in [('start',1),('guide',3)]:
        L(name);h('ba'+d(num));go('navigate')
    L('navigate');call('detach');go('visit')
    L('add_tab');cmp(0x220,3);br('83','limit')
    call('detach');get(0x220);put(0x21c);h('ff8520020000')
    loadtab();h('4889df 31c0 6a0e59 f348ab c70303000000')
    go('activate')
    L('limit');set32(0x214,8);go('refresh_ui')
    for i in range(3):
        L('tab_'+str(i));cmp(0x220,i+1);br('82','idle')
        cmp(0x21c,i);br('84','refresh_ui')
        call('detach');set32(0x21c,i);loadtab();go('activate')
    L('remove_tab');cmp(0x220,1);br('84','quit')
    call('detach');loadtab()
    get(0x220);h('ffc8');put(0x220);h('2b851c020000');br('84','last_tab')
    h('6bc80e 4889df 488d7370 f348a5');go('activate')
    L('last_tab');h('ff8d1c020000');loadtab()
    L('activate');h('4889de 488dbd00020000 6a0359 f3a5');go('load')
    L('quit');cmp(0x4a8,0);br('85','exit_file');go('close')
    L('location');set32(0x228,2);set32(0x22c,0);h('c6853002000000');go('refresh_ui')
    L('typing')
    key(1,'dismiss');key(14,'erase');key(28,'resolve')
    h('83f83a');br('87','idle')
    j('488d35','letters')
    h('0fb60406 85c0');br('84','idle')
    h('8b8d2c020000 83f926');br('83','idle')
    h('6689840d30020000 ff852c020000');go('refresh_ui')
    L('erase');get(0x22c);h('85c0');br('84','idle')
    h('ffc8');put(0x22c);h('c684053002000000');go('refresh_ui')
    L('dismiss');set32(0x228,0);go('refresh_ui')
    L('resolve');set32(0x228,0)
    for i,name in enumerate(NAMES,1):
        for s in [name.split('.')[0],name,'zero://'+name]:
            t='url'+str(i)+'_'+str(len(s))
            j('488d3d',t);h('488db530020000 b9'+d(len(s)+1)+'ba'+d(i)+'f3a6');br('84','navigate')
    set32(0x214,7);go('refresh_ui')
    L('click')
    h('89c3 81e3ff030000 c1e80a 25ff030000 89c6 89d9 b874020000')
    cmp(0x224,0);br('84','wide_click');h('b82a020000')
    L('wide_click');h('29c1')
    cmp(0x228,1);br('85','not_menu')
    set32(0x228,0)
    h('81f957ffffff');br('82','refresh_ui')
    h('83f9f4');br('83','refresh_ui')
    h('83ee42 81fe78000000');br('83','refresh_ui')
    for y,t in [(30,'add_tab'),(60,'files'),(90,'guide'),(120,'remove_tab')]:
        h('83fe%02x'%y);br('82',t)
    L('not_menu');h('83fe1f');br('82','strip')
    h('83fe41');br('83','content')
    for x,t in [(30,'left'),(56,'right'),(82,'reload'),(108,'start')]:
        h('83fb%02x'%x);br('82',t)
    for x,t in [(-101,'location'),(-70,'address_go'),(-36,'files')]:
        h('81f9'+d(x));br('82',t)
    set32(0x228,1);go('refresh_ui')
    L('address_go');cmp(0x228,2);br('84','resolve');go('reload')
    L('strip')
    for x,t in [(-32,'quit'),(-60,'size'),(-88,'tasks')]:
        h('83f9%02x'%(x&255));br('83',t)
    h('83fb20');br('82','start')
    for i in range(3):
        h('81fb'+d(36+136*i+132));br('83','other'+str(i))
        cmp(0x220,i);br('86','add_tab')
        h('81fb'+d(36+136*i+105));br('82','pick'+str(i))
        cmp(0x21c,i);br('84','remove_tab')
        # Closing an inactive tab keeps the active history and grant intact.
        br('82','keep_idx'+str(i))
        h('ff8d1c020000')
        L('keep_idx'+str(i))
        h('ff8d20020000 488dbd'+d(0x280+i*112)+'488d7770 b9'+d(14*(2-i))+'f348a5')
        go('refresh_ui')
        L('pick'+str(i));go('tab_'+str(i))
        L('other'+str(i))
    go('idle')
    L('content')
    cmp(0x228,2);br('84','dismiss')
    h('83ee46 81fe4a010000');br('83','idle')
    h('83f9f4');br('83','track')
    # Hit-test the document column. Click a text row to select it.
    get(0x224);h('6bc025 01c3 83eb68 81fba4010000');br('83','refresh_ui')
    h('89f0 31d2 b91e000000 f7f1 038518050000 ffc0 3b851c050000');br('87','refresh_ui')
    h('50 2b8590040000');call('row');h('58 807e0102');br('85','select_text')
    cmp(0x4a8,0);br('85','no_link')
    put(0x208);go('enter')
    L('select_text');h('803e00');br('84','refresh_ui')
    put(0x270);go('refresh_ui')
    L('track');h('89f0 f7a51c050000 b94a010000 f7f1')
    cmp(0x4a8,0);br('85','jump');go('scroll')
    L('small_size');a.raw.extend(struct.pack('<4I',*SMALL))
    L('big_size');a.raw.extend(struct.pack('<4I',*BIG))
    letters=bytearray(59)
    for i,s in [(2,'1234567890-'),(16,'qwertyuiop'),(30,'asdfghjkl'),(44,'zxcvbnm'),(52,'./'),(39,':')]:
        letters[i:i+len(s)]=s.encode()
    L('letters');a.raw.extend(letters)
    for i,name in enumerate(NAMES,1):
        for s in [name.split('.')[0],name,'zero://'+name]:
            L('url'+str(i)+'_'+str(len(s)));a.raw.extend(s.encode()+b'\0')


class ChromeEnd(Exception):
    pass


class App(Bytes):
    def l(self,n):
        # The original painter and its status text are superseded.
        if n=='chrome' and getattr(self,'disk',False):
            raise ChromeEnd
        if n=='who':self.skip_old=False
        if getattr(self,'skip_old',False):return
        super().l(n)
        if n=='paint':
            self.r('e8','savebook');self.r('e9','event');self.skip_old=True
        if n=='back':self.r('e9','previous_doc')
        if n=='event':
            super().h('31c0');self.r('e8','file_call')
            super().h('83f801');self.r('0f84','from_files')
        if n in ('load','from_files'):
            super().h('c7857002000000000000')
        if n=='from_files':
            super().h('c7852802000000000000 c7851402000000000000')
        if n=='load':
            super().h('83bd2002000000');self.r('0f85','known_tabs')
            super().h('c7852002000001000000')
            super().l('known_tabs')

    def r(self,op,target):
        if not getattr(self,'skip_old',False):super().r(op,target)
    def h(self,s):
        if getattr(self,'skip_old',False):return
        if not getattr(self,'disk',False):
            if s=='8b8510020000' and 'enter' in self.labels and 'blocked' not in self.labels:
                self.r('e9','visit')
            s={'83e805 3b8504020000':'83e80a 3b8504020000',
               '8b8d0c020000 83e906 39c8 0f4fc1 31d2 85c0 0f48c2 898504020000':
               '8b8d0c020000 83e90b 39c8 0f4fc1 31d2 85c0 0f48c2 898504020000',
               '8b8504020000 83c0fa':'8b8504020000 83c0f5',
               '8b8504020000 83c006':'8b8504020000 83c00b'}.get(s,s)
        else:
            if s=='8b8d9c040000 83e905':s='8b8d9c040000 83e90b'
            s=s.replace('8b85a0040000 83c0fb','8b85a0040000 83c0f5').replace('8b85a0040000 83c005','8b85a0040000 83c00b')
            if s.startswith('48be'+q(ROWS+43*80)):
                s='48be'+q(ROWS+37*80)+'48bf'+q(ROWS)+'6a6e59 f348a5'
            if s=='31c0 b9ce010000 f348ab 8385900400002b':
                s='31c0 b992010000 f348ab 83859004000025'
            if s.endswith(' 48bb'+q(ROWS+400)):
                s=reader44.RESTORE+' 48bb'+q(ROWS+880)
        super().h(s)
        if s=='6a3658 cd80':
            self.r('e9','input')
            super().l('file_keys' if getattr(self,'disk',False) else 'book_keys')

    def finish(self):
        if 'event' in self.labels:
            self.disk=True
            try:reader44.reader(self)
            except ChromeEnd:pass
            super().l('chrome')
            self.r('e8','filepaint')
            super().h('ff85a4040000 c3')
            reader44.stream_parser(self)
            shell(self)
        return super().finish()


def program():
    with patch.object(dist.f.k,'Bytes',App),patch.object(base,'parser',parser):
        return base.program()


def message(ro=None):
    return dist.message(IDENT,3,8,2,program(),book() if ro is None else ro,bytes(4096))
