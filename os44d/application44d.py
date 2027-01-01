"""Wire the R44-D document path into the isolated browser. Keep the streaming reader."""
from layout44d import *
from document44d import document
ROWS=base.ROWS
dist=base.dist


def book():
    ro=bytearray(base.directory({name:(HERE/'pages'/name).read_bytes() for name in app.NAMES}))
    struct.pack_into('<5I',ro,20,*c.BIG,0xffffff)
    return bytes(ro)


class Browser(app.App):
    def l(self,n):
        super().l(n)
        h,j=self.h,self.r
        if n=='parse':
            # The book cursor and directory are already checked by v3.
            h('51 52 56 57');j('e8','rich');h('5f 5e 5a 59 85c0')
            j('0f85','signed_layout')
        if n in ('load','from_files'):
            h('83bd7c02000000');j('0f84',n+'_normal')
            h('57 51 50 48bf'+q(CTX)+'b9'+d(SIZE//8)+'31c0 f348ab 58 59 5f')
            h('c7857c02000000000000 c7853c05000000000000')
            Bytes.l(self,n+'_normal')
        if n=='restart':
            h('c7857c02000000000000 c7853c05000000000000')
        if n=='publish':
            h('83bd7c02000000');j('0f84','old_view')
            h('c7858c05000000000000 48b8'+q(CTX)+'8b4014 89853c050000')
            Bytes.l(self,'old_view')
        if n=='parsed':
            # A changed viewport may leave the old scroll position beyond EOF.
            h('89c1 31d2 83e90b 0f48ca 398d04020000');j('0f86','keep_scroll')
            h('898d04020000')
            Bytes.l(self,'keep_scroll')
        if n=='html_invalid':
            # CSS or an image can start after the first packet. Rewind on
            # the first unsupported legacy token and let the document parser decide.
            h('4c89f5 488ba580040000 4881bd3804000000001000');j('0f87','malformed')
            h('48c7852804000000000000 48c7859004000000000000 c7857c02000001000000')
            j('e9','packets')
        if n=='html_scan':
            h('4c39fe');j('0f83','plain_stream')
            h('4183beac04000001');j('0f85','plain_stream')
            h('498d8600080000 4839c6');j('0f85','plain_stream')
            h('50 51 52 56 57 4c89fa 4829f2');j('e8','rich')
            h('85c0 5f 5e 5a 59 58');j('0f85','gather')
            Bytes.l(self,'plain_stream')

    def h(self,s):
        if getattr(self,'skip_old',False):return
        if s=='6a3458 cd80':
            super().h(s)
            self.h('4885c0');self.r('0f85','fatal')
            self.h('83bd7c02000000');self.r('0f85','resize')
            return
        if s=='8b8524020000' and 'content' in self.labels and 'track' not in self.labels:
            self.h('83bd7c02000000');self.r('0f85','hit')
        super().h(s)

    def finish(self):
        if 'event' in self.labels:
            extras(self)
        return super().finish()


def extras(a):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def go(n):j('e9',n)
    def br(c,n):j('0f'+c,n)
    # Detection only, no parsing or styling on the host. Plain HTML keeps
    # the rolling packet path, including its first-packet launch latency.
    L('rich');h('89d1 83f908');br('82','no_css')
    h('83e907')
    L('probe_css');h('8b06 0d20202020')
    for prefix in (b'<sty',b' sty',b'<img',b'<hea',b'<sec',b'<art',b'<mai',b'<fig'):
        h('3d'+prefix.hex());br('84','yes_css')
    h('48ffc6 ffc9');br('85','probe_css')
    L('no_css');h('31c0 c3')
    L('yes_css');h('6a0158 c3')
    L('gather')
    h('4c89f5 488ba580040000 4881bd3804000000001000');br('87','malformed')
    h('c7857c02000001000000 48bf'+q(CTX+SOURCE))
    h('488b8d28040000 f3a4')
    L('packets')
    h('488b8528040000 483b8538040000');br('84','disk_layout')
    h('6a0158');call('file_call')
    h('4883f8f5');br('85','deliver')
    h('48ff4540 6a0158 cd80');call('who');h('6a3658cd80')
    for scan,target in [(1,'exit_file'),(14,'leave_file'),(45,'leave_file')]:
        h('83f8%02x'%scan);br('84',target)
    go('packets')
    L('deliver');h('4885c0');br('8e','no_data')
    h('48bf'+q(CTX+SOURCE)+'4803bd28040000 48018528040000 ff85ac040000')
    h('4889c1 488db500080000 f3a4');go('packets')
    L('disk_layout');h('48be'+q(CTX+SOURCE)+'8b9538040000')
    call('arrange')
    h('85c0');br('8e','malformed')
    h('89859c040000 c7859804000001000000');go('viewport')
    L('resize');h('83bda804000000');br('84','load')
    h('488ba580040000');go('disk_layout')
    L('signed_layout')
    call('arrange')
    h('85c0');br('8e','reject_book')
    h('83f830');br('87','reject_book')
    # Place keyboard link targets in the existing virtual row index.
    h('50 48bf'+q(ROWS)+'31c0 b900020000 f348ab 48be'+q(CTX+LIST)+'48b8'+q(CTX)+'8b4814 4531c0')
    L('links');h('85c9');br('84','links_done')
    h('833e02');br('85','skip_link')
    h('448b4e74 4585c9');br('84','skip_link')
    h('8b4608 31d2 6a1e5f f7f7 83f830');br('83','skip_link')
    h('6bc050 48bf'+q(ROWS)+'4801c7 41ffc0 c6470102 44884f02 44884703')
    L('skip_link');h('4881c680000000 ffc9');go('links')
    L('links_done');h('58 c3')
    L('reject_book');h('c7857c02000000000000 b8eaffffff c3')
    L('arrange')
    h('c7857c02000001000000 48bf'+q(CTX)+'8b8d08010000 83e912')
    call('layout');h('c3')
    L('hit')
    h('83eb04 6b85180500001e 01c6 48bf'+q(CTX+LIST)+'8b8d3c050000')
    L('findbox');h('85c9');br('84','refresh_ui')
    h('833f02');br('85','missbox')
    h('89d8 2b4704 3b470c');br('83','missbox')
    h('89f0 2b4708 3b4710');br('83','missbox')
    h('8b5774 85d2');br('84','highlight_line')
    h('83bda804000000');br('85','no_link')
    h('83fa03');br('87','blocked')
    go('visit')
    L('highlight_line');h('8b4708 31d2 6a1e59 f7f1 ffc0 898570020000');go('refresh_ui')
    L('missbox');h('4881c780000000 ffc9');go('findbox')
    L('layout');a.raw.extend(document())


def program():
    with patch.object(dist.f.k,'Bytes',Browser),patch.object(base,'parser',app.parser):
        return base.program()


def message(ro=None):
    return dist.message(base.IDENT,4,8,2,program(),book() if ro is None else ro,bytes(4096))
