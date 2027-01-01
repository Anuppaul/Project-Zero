"""Files panel integration. Literal instructions execute in the pinned Ring 3 shell."""
from contextlib import contextmanager
from unittest.mock import patch
from registry_abi import d,q,VA
import panels as p

def panel():
    raw=bytearray(p.panel(2))
    def put(i,*fields):raw[64*i:64*i+64]=p.row(*fields)
    put(11,44,66,128,44,0x12283f,p.MINT,'FILES',True)
    for i,text in enumerate(('N   New','R   Rename','C   Copy','S   Resize','K   Check')):
        put(12+i,44,116+39*i,126,34,0x12283f,p.MUTED,text)
    put(18,44,399,125,22,0x12283f,p.MUTED,'Native  R43-J')
    put(19,194,64,384,42,p.PANEL,p.INK,'')
    put(20,198,111,382,29,p.DARK,p.MINT,'')
    put(21,194,398,400,32,p.PANEL,p.MUTED,'')
    return raw

def desktop(a):
    h,L,r=a.h,a.l,a.r
    strings={}
    def br(cc,n):r('0f'+cc,n)
    def go(k):r('e9',k)
    def call(k):r('e8',k)
    def key(scan,n):h('4181fc'+d(scan));br('84','j_'+n)
    def label(k):L('j_'+k)
    def val(at,v):h('c785'+d(at)+d(v))
    def mode(n):val(128,n)
    def line(text,width=32):
        data=text.encode()
        assert len(data)<=width
        tag='j_line'+str(len(strings))
        strings[tag]=data.ljust(width,b'\0')
        r('488d35',tag)
    def note(text):line(text);call('notify')
    def invoke(op,err='j_problem'):
        val(0xd8,op);h('6a1059 6a015a 6a3e58 cd80');val(0xd8,0)
        h('4885c0');br('88',err)
    def finish(text):
        call('clear');mode(12);note(text);go('refresh')
    def hasfile():h('83bd3c0e000000');br('84','refresh')
    label('keys')
    h('4183fd0c');br('83','j_volume')
    h('4183fd02');br('85','j_passthrough')
    h('4183fc2f');br('85','j_passthrough')
    invoke(32,'j_unavailable');finish('Mounted / TPM verified')
    label('unavailable');note('Volume unavailable');go('refresh')
    label('problem')
    h('83f8e4');br('85','j_not_full')
    note('No free record or extent');go('refresh')
    label('not_full');h('83f8fb');br('85','error')
    # Discard the stale view. The next mount rereads both roots and the TPM.
    invoke(33,'j_unavailable');call('clear');mode(2)
    note('Storage error / mount again');go('refresh')
    label('volume')
    key(1,'escape')
    h('4183fc43');br('85','j_continue')
    h('4183fd0e');br('85','j_leave')
    h('83bdf400000000');br('84','j_leave')
    note('Save or Esc before moving');go('refresh')
    label('continue')
    h('4183fd0c');br('85','j_form')
    for scan,k in [(0x148,'up'),(0x150,'down'),(28,'open'),(49,'new'),(19,'rename'),
                   (31,'resize'),(46,'copy'),(0x153,'delete'),(37,'scrub'),(34,'grow'),(22,'leave')]:
        key(scan,k)
    # USB click event. Only six on-screen rows may initiate an open.
    h('41f7c400000040');br('84','refresh')
    h('4489e0 25ff030000 8d48d4 83f97e');br('83','j_target')
    h('4489e2 c1ea0a 81e2ff030000')
    for i,k in enumerate(('new','rename','copy','resize','scrub')):
        h('8d8a'+d(-116-39*i)+'83f922');br('82','j_'+k)
    go('refresh')
    label('target');h('2dc6000000 3d7e010000');br('83','refresh')
    h('4489e0 c1e80a 25ff030000 2d97000000 31d2 6a2359 f7f1 83f806');br('83','refresh')
    h('83fa1f');br('83','refresh')
    h('8b8d280e0000 83e905');br('82','j_click')
    h('01c8');label('click');h('3b853c0e0000');br('83','refresh')
    h('8985280e0000');go('j_open')
    label('escape');h('4183fd0c');br('85','j_back')
    label('leave');invoke(33);call('clear');mode(2);val(0x84,0);note('Volume unmounted');go('refresh')
    label('back');invoke(34);finish('Volume / changes discarded')
    label('up');h('83bd280e000000');br('84','refresh')
    h('ff8d280e0000');go('j_show')
    label('down');h('8b85280e0000 ffc0 3b853c0e0000');br('83','refresh')
    h('8985280e0000')
    label('show');invoke(34);go('refresh')
    label('scrub');invoke(42);finish('Verified / copies synchronized')
    for k,v in [('new',13),('resize',15),('rename',16),('copy',17),('delete',18),('grow',19)]:
        label(k)
        if v not in (13,19):hasfile()
        call('clear');mode(v);go('refresh')
    label('open');hasfile();val(0xe2c,0)
    label('read')
    invoke(36);mode(14);call('clear');val(0xf0,0);val(0xf4,0)
    h('8b8d440e0000 85c9');br('84','j_text')
    h('488db5600e0000')
    label('printable');h('ac 2c20 3c5e');br('87','j_hex')
    h('ffc9');br('85','j_printable')
    label('text')
    h('8b8d440e0000 898d90000000 898db0000000 488db5600e0000 488dbd00010000 f3a4')
    go('j_loaded')
    label('hex');val(0xf0,1)
    h('8b8d440e0000 8d0409 898590000000 8985b0000000 488db5600e0000 488dbd00010000')
    r('488d1d','j_digits')
    label('encode');h('85c9');br('84','j_loaded')
    h('ac 89c2 c0e804 d7 aa 89d0 240f d7 aa ffc9');go('j_encode')
    label('loaded')
    h('83bd500e000000');br('84','j_loaded_ok')
    note('Replica read / K to repair');go('refresh')
    label('loaded_ok');note('Verified / Enter saves window');go('refresh')
    label('form')
    key(28,'apply')
    h('4183fd12');br('84','refresh')
    h('4183fd0e');br('85','textkey')
    for scan,k in [(0x149,'prev'),(0x151,'next'),(64,'first'),(65,'last'),(60,'binary'),(62,'seek')]:
        h('4181fc'+d(scan));br('85','j_no_'+k)
        h('83bdf400000000');br('84','j_'+k)
        note('Save or Esc before moving');go('refresh')
        label('no_'+k)
    go('textkey')
    label('seek');call('clear');mode(20);go('refresh')
    label('binary');call('clear');go('j_hex')
    label('first');val(0xe2c,0);go('j_read')
    label('last');h('8b85400e0000 85c0');br('84','refresh')
    h('ffc8 83e0c0 89852c0e0000');go('j_read')
    label('prev');h('83bd2c0e000000');br('84','refresh')
    h('83ad2c0e000040');go('j_read')
    label('next')
    h('8b852c0e0000 83c040 3b85400e0000');br('87','refresh')
    h('89852c0e0000');go('j_read')
    label('apply')
    for v,k in [(13,'create'),(14,'write'),(15,'number'),(16,'move'),(17,'duplicate'),(18,'remove'),(19,'number'),(20,'number')]:
        h('4183fd%02x'%v);br('84','j_'+k)
    go('refresh')
    label('number')
    h('8b8d90000000 85c9');br('84','j_invalid')
    h('83f909');br('87','j_invalid')
    h('488db500010000 31d2')
    label('parse');h('0fb606 83e830 83f809');br('87','j_invalid')
    h('6bd20a 01c2 48ffc6 ffc9');br('85','j_parse')
    h('8995480e0000 4183fd13');br('84','j_expand')
    h('4183fd14');br('85','j_size')
    h('3b95400e0000');br('87','j_invalid')
    h('83e2c0 89952c0e0000');go('j_read')
    label('size');invoke(38);finish('File resized')
    label('expand');invoke(43);finish('Volume expanded')
    label('invalid');note('Invalid value');go('refresh')
    label('write')
    h('83bdf000000000');br('84','j_save')
    # Decode into spare space first. Invalid hex leaves the editable text intact.
    h('8b8d90000000 f6c101');br('85','j_invalid')
    h('488db500010000 488dbd80010000')
    label('parse_pair');h('85c9');br('84','j_decoded')
    for i in (0,1):
        h('ac 2c30 3c09');br('86','j_digit'+str(i))
        h('0c20 2c31 3c05');br('87','j_invalid')
        h('040a')
        label('digit'+str(i));h('c0e004 88c2' if i==0 else '08d0 aa')
    h('83e902');go('j_parse_pair')
    label('decoded')
    label('save');invoke(37,'j_problem');finish('File saved / committed')
    for k,op,text in [('create',35,'File created'),('move',39,'File renamed'),('remove',40,'File deleted'),('duplicate',41,'File copied')]:
        label(k);invoke(op);finish(text)

    def ptr(i,offset=0):h('498dbf'+d(i*64+16+offset))
    def string(i,text,at=0):
        line(text,48-at);ptr(i,at);h('b9'+d(48-at)+'f3a4')
    def decimal(i,at,where):ptr(i,at);h('8b85'+d(where));call('decimal40')
    def filename(row):
        for i in (row,row+1):
            ptr(i);h('b920000000 f3a4')
    label('draw');h('49bf'+q(VA+0x3000));r('488d35','j_panel')
    h('4c89ff b900010000 f348a5 448bad80000000 488db500030000');ptr(28);h('6a0459 f348a5')
    h('4183fd0c');br('85','j_prompt')
    string(19,'User volume')
    h('83bd380e000003');br('84','j_paired')
    string(19,'One directory copy / K repairs')
    label('paired')
    string(20,'Files         Used         Pages')
    decimal(20,6,0xe3c);decimal(20,19,0xe34);decimal(20,33,0xe30)
    string(21,'Enter Open   G Grow   Del Remove   U Unmount')
    h('83bd3c0e000000');br('85','j_rows')
    string(22,'Empty volume / N creates a file');go('publish')
    label('rows')
    h('448ba5280e0000 41bd05000000 4539ec 450f47e5 4531f6')
    label('row')
    h('4489f0 6bc044 488db405600e0000 807e0400');br('84','publish')
    h('498dbc0780050000 4539e6');br('85','j_plain')
    h('c74708'+d(p.ACTIVE)+'c7470c'+d(p.MINT))
    label('plain');h('4883c710 4883c604 b91f000000 f3a4 4883c702 8b46dd')
    call('decimal40')
    h('41ffc6 4183fe06');br('82','j_row');go('publish')
    label('prompt')
    for v,title in [(13,'New file'),(14,'File editor'),(15,'Resize in bytes'),(16,'Rename file'),(17,'Copy file'),(18,'Delete file?'),(19,'Grow in 4 KiB pages'),(20,'Go to byte / 64-byte window')]:
        h('4183fd%02x'%v);br('85','j_other'+str(v))
        string(19,title)
        if v==14:
            string(20,'Offset           Size              Text')
            decimal(20,7,0xe2c);decimal(20,22,0xe40)
            h('83bdf000000000');br('84','j_tip')
            string(20,'Hex',35);label('tip')
            string(21,'PgUp/Dn  F6/7 Ends  F4 Go  F2 Hex  Enter Save')
            h('488db5200f0000');filename(26)
        else:
            string(21,'Enter Confirm   Esc Cancel')
            if v in (15,16,17,18):
                h('8b85280e0000 b905000000 39c8 0f47c1 6bc044 488db405640e0000')
                filename(26)
                if v==18:go('publish')
        ptr(22);call('line');go('publish')
        label('other'+str(v))
    go('publish')
    label('digits');a.raw.extend(b'0123456789ABCDEF')
    label('panel');a.raw.extend(panel())
    for k,v in strings.items():L(k);a.raw.extend(v)

@contextmanager
def shell(mod):
    old=mod.shell37.body
    oldpanel=mod.shell37.panel
    def body(Bytes):
        class Live(Bytes):
            def h(self,s):
                super().h(s)
                if s=='48ff85c0000000':
                    self.r('e9','j_keys');self.l('j_passthrough')
            def l(self,k):
                super().l(k)
                if k=='refresh':
                    self.h('83bd800000000c');self.r('0f83','j_draw')
                if k=='typed':
                    self.h('4183fd0e');self.r('0f85','j_unmodified')
                    self.h('c785f400000001000000');self.l('j_unmodified')
                if k=='limit':
                    self.h('4183fd0e');self.r('0f85','j_check_name')
                    self.h('b840000000 83bdf000000000');self.r('0f84','j_limit')
                    self.h('b880000000');self.r('e9','j_limit')
                    self.l('j_check_name')
                    self.h('4183fd0c');self.r('0f82','j_limit')
                    self.h('b83f000000');self.l('j_limit')
            def finish(self):
                desktop(self)
                return super().finish()
        return old(Live)
    def draw(i):
        data=bytearray(oldpanel(i))
        if i==2:data[1360:1408]=b'V Volume   N File   D Folder   R Rename   Del'.ljust(48,b'\0')
        return bytes(data)
    with patch.object(mod.shell37,'body',body),patch.object(mod.shell37,'panel',draw):yield
