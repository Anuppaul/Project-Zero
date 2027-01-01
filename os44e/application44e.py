"""R44-E location entry, origin selection, HTTP framing and response layout."""
from native44e import *
import application44d as prev
from application44d import dist
from document44e import document
HERE=Path(__file__).resolve().parent
class Web(prev.Browser):
    def l(self,n):
        super().l(n)
        h,j=self.h,self.r
        if n in ('load','from_files'):
            h('c785d003000000000000 48c7851804000000000000')
        if n=='bookonly':
            h('83bdd003000000');j('0f84','not_online')
            h('488db500060000 488dbd40050000 6a0859 f348a5 c7852805000001000000')
            h('8b851c020000 c784853005000004000000')
            Bytes.l(self,'not_online')
        if n in ('left','reload','resize'):
            h('83bdd003000000');j('0f85',{'left':'net_back','reload':'net_again','resize':'net_size'}[n])
    def h(self,s):
        if s=='c7851402000007000000' and 'resolve' in self.labels:
            self.r('e9','fetch')
            return
        if s in ('0fb65602 83fa08','83fa03') and not getattr(self,'skip_old',False):
            if s.startswith('0f'):self.h('0fb65602')
            self.h('83bdd003000000');self.r('0f85','go_link')
        super().h(s)
    def finish(self):
        if 'event' in self.labels:network(self)
        return super().finish()

def network(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n='net_error'):j('0f'+c,n)
    def go(n):j('e9',n)
    def call(n):j('e8',n)
    def literal(n,s):
        j('488d35',n);h('b9'+d(len(s))+'f3a4')
        pool.append((n,s))
    pool=[]
    L('go_link')
    h('83ea10 83fa10');br('83','blocked')
    h('c1e205 48be'+q(CTX+0x5800)+'4801d6 488dbd30020000 48b8'+b'peer.tes'.hex()+'48ab b074 aa 6a1d59 f3a4')
    h('488db5d8030000 488dbd40060000 6a0859 f348a5 c7851c04000001000000');go('do_fetch')
    L('net_back')
    h('83bd1c04000000');br('84','return_home')
    h('488db540060000 488dbd30020000 6a0859 f348a5');go('fetch')
    L('return_home');h('c7851402000000000000 48c7850402000000000000');go('load')
    L('net_again');h('488db5d8030000 488dbd30020000 6a0859 f348a5')
    go('do_fetch')
    L('fetch');h('c7851c04000000000000')
    L('do_fetch')
    h('488dbd040c0000')
    literal('get',b'GET /')
    h('488db530020000 803e00');br('84')
    h('813e68747470');br('85','check_host')
    h('817e03703a2f2f');br('85','check_host')
    h('4883c607')
    L('check_host')
    h('48b8'+b'peer.tes'.hex()+'483906');br('85','search')
    h('807e0874');br('85')
    h('4883c609 803e00');br('84','headers')
    h('803e2f');br('85')
    h('48ffc6 31d2');go('encode')
    L('search')
    h('488dbd040c0000');literal('find',b'GET /search?q=')
    h('488db530020000 6a015a')
    L('encode');h('ac 84c0');br('84','headers')
    h('3c3a');br('84')
    h('85d2');br('84','path')
    for ch in b'./=?':h('3c%02x'%ch);br('84')
    L('path');h('3c20');br('85','putchar')
    h('66c7072532 4883c702 b030')
    L('putchar');h('aa');go('encode')
    L('headers');literal('hfields',b' HTTP/1.0\r\nHost: peer.test\r\nConnection: close\r\n\r\n')
    h('488db5040c0000 4829f7 89bd000c0000')
    # Keep canonical origin and request target separate from editable text.
    h('48bf'+q(CTX+SCAN+0x3000))
    literal('origin',b'http://peer.test')
    h('488db5080c0000 6a2f59')
    L('canonical');h('ac 3c20');br('84','url_end')
    h('aa ffc9');br('85','canonical')
    h('803e20');br('85')
    L('url_end');h('c60700')
    call('who');h('bb04390000 6a3f58cd80 4885c0');br('85')
    h('c7851804000000000000')
    L('net_wait');h('48ff4540 6a0158cd80');call('who')
    h('bb01390000 6a3f58cd80 4883f8f5');br('84','net_wait')
    h('85c0');br('8e')
    h('8b9518040000 89c1 4801d0 483d00200000');br('87')
    h('898518040000 48bf'+q(CTX+SCAN+0x4000)+'4801d7 488db5040c0000 f3a4')
    # The final chunk is signalled by the link service in U+0xc00 bit 31.
    h('83bd000c000000');br('89','net_wait')
    h('83f814');br('82')
    h('48be'+q(CTX+SCAN+0x4000)+'488d1406 48b9'+b'HTTP/1.0'.hex()+'48390e');br('84','http_ok')
    h('48b9'+b'HTTP/1.1'.hex()+'48390e');br('85')
    L('http_ok');h('817e0820323030');br('85')
    h('807e0c20');br('85')
    # Header names are case-insensitive. Require a single Content-Length
    # and reject transfer/content coding rather than rendering encoded bytes.
    h('31ff 4883c60d')
    L('header_line')
    h('488d4e02 4839d1');br('83')
    h('66813e0d0a');br('84','line_end')
    h('48ffc6');go('header_line')
    L('line_end')
    h('4883c602 488d4e02 4839d1');br('83')
    h('66813e0d0a');br('84','separator')
    for index,name in enumerate([b'transfer-encoding:',b'content-encoding:',b'content-length:']):
        skip='field'+str(index)
        h('488d4e%02x'%len(name)+'4839d1');br('83',skip)
        for i,ch in enumerate(name):
            h('8a46%02x 0c20 3c%02x'%(i,ch));br('85',skip)
        if index!=2:go('net_error')
        else:
            h('85ff');br('85')
            h('4883c60f');go('space_before_len')
        L(skip)
    go('header_line')
    L('space_before_len')
    h('4839d6');br('83')
    h('803e20');br('84','skip_space')
    h('803e09');br('85','decimal')
    L('skip_space');h('48ffc6');go('space_before_len')
    L('decimal');h('4839d6');br('83')
    h('0fb606 83e830 83f809');br('87','len_end')
    h('6bff0a 01c7 81ff00200000');br('87')
    h('48ffc6');go('decimal')
    L('len_end');h('85ff');br('84')
    h('803e0d');br('85')
    h('807e010a');br('85')
    go('header_line')
    L('separator');h('4883c602')
    L('render_net')
    h('4829f2 39fa');br('85')
    h('8995d4030000')
    # File detach clears the packet page. Keep a temporary copy in the document scratch area.
    h('48bf'+q(CTX+SCAN)+'8b8dd4030000 f3a4')
    call('detach')
    h('48be'+q(CTX+SCAN+0x3000)+'488dbd00060000 6a0859 f348a5')
    h('488db530020000 488dbdd8030000 6a0859 f348a5 c785d003000001000000')
    h('48be'+q(CTX+SCAN));go('net_draw')
    L('net_size');h('48be'+q(CTX+SOURCE))
    L('net_draw');h('8b95d4030000 48c7850402000000000000')
    call('signed_layout');h('85c0');br('8e','net_parse_fail')
    h('c785140200000a000000');go('parsed')
    L('net_parse_fail');h('c7851402000002000000');go('load')
    L('net_error');h('c7851402000007000000');go('refresh_ui')
    for name,data in pool:L(name);a.raw.extend(data)
def program():
    with patch.object(prev,"document",document),patch.object(dist.f.k,'Bytes',Web),patch.object(base,'parser',app.parser):
        raw=base.program()
    table=bytearray(59)
    for i,s in [(2,'1234567890-'),(16,'qwertyuiop'),(30,'asdfghjkl'),(44,'zxcvbnm'),(52,'./'),(39,':')]:
        table[i:i+len(s)]=s.encode()
    assert raw.count(table)==1
    new=bytearray(table)
    new[57],new[13],new[51]=32,61,63
    return raw.replace(table,new)

def message(ro=None):
    return dist.message(base.IDENT,5,24,2,program(),prev.book() if ro is None else ro,bytes(4096))
