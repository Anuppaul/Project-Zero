"""Native book reader plus incremental disk input, rolling viewport and file controls."""
from access44 import base, MAGIC, U, HERE, d, q, patch

ROWS,dist = base.ROWS,base.dist
Bytes = dist.f.k.Bytes
SAVE = '50 51 52 53 55 56 57 4150 4151 4152 4153 4154 4155 4156 4157'
RESTORE = '415f 415e 415d 415c 415b 415a 4159 4158 5f 5e 5d 5b 5a 59 58'


def stream_parser(a):
    # Reuse the signed-book tokenizer with a different source and sink.
    # R14 is the state page here. Intermediate input boundaries are never
    # treated as EOF. All register and pending-word state survives a refill.
    class Stream:
        def __init__(self):
            self.raw = a.raw
        def r(self,op,name):
            a.r(op,'html_'+name)
        def l(self,name):
            a.l('html_'+name)
            if name=='scan':
                a.h('4c89f8 4829f0 483d00010000')
                a.r('0f83','html_have')
                a.h('498b8628040000 493b8638040000')
                a.r('0f82','refill')
                a.l('html_have')
            if name=='quote':
                a.h('4889f0 4c29d8 483df0000000')
                self.r('0f87','invalid')
            if name=='lookup':
                # There is only one file grant. Disk links have no implicit
                # authority to resolve a sibling or the packaged dictionary.
                a.h('5e')
                self.r('e9','scan')
        def h(self,s):
            if s == '4183fc30':
                # Limit physical storage, not the accumulated line count.
                a.h('48b8'+q(ROWS+48*80)+'4839c3')
            elif s.startswith('41ffc4 4883c350'):
                a.h(s)
                a.h('48b8'+q(ROWS+48*80)+'4839c3')
                a.r('0f85','html_return')
                a.h(SAVE+' 4c89f5 4489a59c040000')
                a.r('e8','viewport')
                # Keep five rows for seamless one-line scroll across batches.
                a.h('48be'+q(ROWS+43*80)+'48bf'+q(ROWS)+'6a3259 f348a5')
                a.h('31c0 b9ce010000 f348ab 8385900400002b')
                a.h(RESTORE+' 48bb'+q(ROWS+400))
            elif s.startswith('48ffc6 ff4550'):
                # No active link selection across disk windows.
                a.h('48ffc6 c7455001000000 31c0 39c0')
            else:
                a.h(s)
        def finish(self):
            return b''
    a.l('stream_parser')
    with patch.object(dist.f.k,'Bytes',Stream):
        base.parser()


def reader(a):
    h,L,j = a.h,a.l,a.r
    def br(cc,tag): j('0f'+cc,tag)
    def go(tag): j('e9',tag)
    def call(tag): j('e8',tag)
    def set32(x,n): h('c785'+d(x)+d(n))
    def poll():
        h('48ff4540 6a0158 cd80')
    def key(code,tag):
        h('3d'+d(code));br('84',tag)
    def text(name,t):
        L(name); b=t.encode()
        a.raw.extend(bytes([len(b),0,0,0])+b)

    # The app can never choose a directory ID, file path or target buffer.
    L('file_call')
    h('898524040000 bb'+d(MAGIC))
    call('who');h('6a3a58 cd80 c3')

    L('from_files')
    h('4889a580040000')
    set32(0x494,0)
    L('restart')
    h('488ba580040000 31c0 48898528040000 898590040000 48898598040000')
    set32(0x4a8,1);set32(0x4b0,0)
    h('4889e9 31d2 488db500080000 48bf'+q(ROWS))
    call('stream_parser')
    h('85c0');br('88','malformed')
    h('89859c040000')
    set32(0x498,1);call('viewport')
    h('0f0b')

    # A token starts with at least 256 bytes of lookahead, unless at EOF.
    # Shift unconsumed bytes before the incoming 2 KiB span. A mark split
    # between packets goes through the exact same validation as any other.
    L('refill')
    h('50 51 52 53 55 57 4150 4151 4152 4153 4c89f5')
    h('4c89f9 4829f1 488dbd00080000 4829cf 57 f3a4 5e')
    L('read_more')
    h('56 6a0158');call('file_call');h('5e 4883f8f5')
    br('85','received')
    h('56');poll();call('who');h('6a3658 cd80 5e')
    key(1,'exit_file');key(14,'leave_file');key(45,'leave_file')
    go('read_more')
    L('received')
    h('4885c0');br('8e','no_data')
    h('48018528040000 ff85ac040000 4c8dbc0500080000')
    h('415b 415a 4159 4158 5f 5d 5b 5a 59 58')
    go('html_scan')
    L('no_data');h('83f8fb');br('84','disk_error')
    h('31c0');call('file_call')
    h('83f801');br('84','replaced')
    go('revoked')

    # All abnormal or user-directed exits unwind to the book reader. Clear
    # the packet and carry buffer before re-projecting the saved book page.
    L('replaced');h('488ba580040000');go('from_files')
    L('disk_error');set32(0x214,5);go('discard')
    L('malformed');set32(0x214,2);go('discard')
    L('revoked');set32(0x214,4);go('discard')
    L('leave_file');set32(0x214,0)
    L('discard')
    h('488ba580040000 6a0258');call('file_call')
    h('6a075b');call('who');h('6a3758 cd80')
    h('488dbd20040000 b97c010000 31c0 f348ab')
    go('load')
    L('exit_file');h('488ba580040000 6a0258');call('file_call');go('close')

    # 490 first retained row, 494 requested row, 498 EOF, 49c rows parsed,
    # 4a0 displayed row, 4a4 redraws, 4a8 active, 4ac packets delivered.
    L('viewport')
    h('8b8594040000 3b8590040000');br('82','restart')
    h('8b8d9c040000 83e905');br('83','bottom_ok')
    h('31c9')
    L('bottom_ok')
    h('39c8');br('86','display_file')
    h('83bd9804000000');br('84','more_rows')
    h('89c8')
    L('display_file')
    h('8985a0040000 898594040000')
    call('chrome')
    L('file_events')
    poll()
    h('31c0');call('file_call')
    h('85c0');br('88','revoked');br('85','replaced')
    call('who');h('6a3658 cd80')
    for code,target in [(1,'exit_file'),(14,'leave_file'),(45,'leave_file'),
                        (0x147,'first_line'),(0x14f,'last_line'),(0x148,'previous'),
                        (0x150,'following'),(0x149,'earlier'),(0x151,'later'),
                        (28,'no_link'),(49,'no_link')]:
        key(code,target)
    go('file_events')
    L('no_link');set32(0x4b0,1);go('viewport')
    L('first_line');h('31c0');go('jump')
    L('last_line');h('b8ffffff7f');go('jump')
    for name,delta in [('previous',-1),('following',1),('earlier',-5),('later',5)]:
        L(name);h('8b85a0040000 83c0%02x'%(delta&255));br('89','jump')
        h('31c0');go('jump')
    L('jump');h('898594040000');set32(0x4b0,0);go('viewport')
    L('more_rows');h('c3')

    # Seven text controls and one meter. The bar tracks fetched bytes, the
    # footer counts rendered lines. A URL-like caption is presentation only.
    L('chrome')
    h('488dbd00050000 31c0 6a2059 f348ab')
    h('488dbd04050000 48b8'+b'file:///'.hex()+'48ab 488db540040000 31c9')
    L('filename')
    h('ac 84c0');br('84','name_done')
    h('3c20');br('82','unknown_char')
    h('3c7f');br('82','name_char')
    L('unknown_char');h('b03f')
    L('name_char');h('aa ffc1 83f90b');br('82','filename')
    h('803e00');br('84','name_done')
    h('c747fd2e2e2e00')
    L('name_done')
    h('83c108 898d00050000')
    h('488dbd84050000 b8'+b'Line'.hex()+'ab b020 aa')
    h('8b85a0040000 ffc0 31c9 6a0a5b')
    L('digits_file')
    h('31d2 f7f3 80c230 52 ffc1 85c0');br('85','digits_file')
    h('8d4110 898580050000')
    L('print_number');h('58 aa ffc9');br('85','print_number')
    j('488d35','foot_label');h('6a0b59 f3a4')
    h('31db')
    L('control')
    h('488dbd00010000 31c0 6a1059 f348ab 488dbd00010000')
    h('c70708000000 c7470890010000 c7470c38000000 c7471406000000 c74710cadcec00')
    h('85db');br('84','address')
    h('83fb07');br('84','meter')
    h('6bc338 83c00a 894704 83fb06');br('84','foot')
    h('8b85a0040000 8d4418ff 3b859c040000');br('83','empty_file')
    h('2b8590040000 ffc0');call('row')
    h('807e0100');br('84','ink')
    h('c747107adbf900 c7471408000000 c7471801000000')
    go('ink')
    L('empty_file');j('488d35','space_label');go('ink')
    L('address');h('488db500050000');go('ink')
    L('foot')
    h('488db580050000 83bdb004000000');br('84','ink')
    j('488d35','grant_msg')
    L('ink')
    h('0fb60e 894f1c 894f20 894f24 4883c604 4883c728 f3a4')
    go('submit')
    L('meter')
    h('c7470439000000 c7470c08000000 c747106be5a500 c7471404000000')
    h('486b852804000064 31d2 48f7b538040000 894718')
    L('submit')
    h('53');call('who');h('6a3858 cd80 5b 4885c0');br('85','fatal')
    h('ffc3 83fb08');br('82','control')
    h('ff85a4040000 ff8518020000 c3')
    L('foot_label');a.raw.extend(b'  Read only')
    text('space_label',' ')
    text('grant_msg','One file granted')
    text('use_picker','F9 Files   V then O')
    text('ended','File access ended')
    text('io_error','Disk read failed')
    stream_parser(a)


class Application(Bytes):
    def l(self,tag):
        super().l(tag)
        if tag=='event':
            self.h('31c0'); self.r('e8','file_call')
            self.h('83f801'); self.r('0f84','from_files')
        if tag=='bar':
            for value,target in [(3,'use_picker'),(4,'ended'),(5,'io_error')]:
                self.h('83bd14020000%02x'%value); self.r('488d35',target); self.r('0f84','text')
    def h(self,s):
        super().h(s)
        if s == '6a3658 cd80' and 'event' in self.labels and 'parse' not in self.labels:
            self.h('83f818'); self.r('0f85','book_key')
            self.h('c7851402000003000000'); self.r('e9','paint')
            self.l('book_key')
    def finish(self):
        if 'event' in self.labels:
            reader(self)
        return super().finish()


def program():
    with patch.object(dist.f.k,'Bytes',Application):
        return base.program()


def message(ro=None):
    return dist.message(base.IDENT,2,8,2,program(),base.book() if ro is None else ro,bytes(4096))
