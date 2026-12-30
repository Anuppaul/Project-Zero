"""Bounded IPv4 clients. Syscalls for transport, explicit OpenSSL 3 ABI."""
from program import Image,Program,refuse,imm
name='net-query'
def dial():
    # IPv4 (network bytes), host-order port, kind 1 TCP or 2 UDP.
    a=Image();h,j,L=a.h,a.rel,a.label
    h('8d46ff 3dfeff0000');j('0f87','bad');h('8d42ff 83f801');j('0f87','bad')
    h('4883ec28 66c704240200 66c1c608 6689742402 897c2404 48c744240800000000')
    h('48c744241002000000 48c744241800000000 89d6 81ce00000800 bf02000000 31d2 b829000000 0f05 4885c0');j('0f88','return')
    h('89c7')
    for opt in (20,21):
        h('be01000000 ba'+imm(opt)+' 4c8d542410 41b810000000 b836000000 0f05 4885c0');j('0f88','close')
    h('4889e6 ba10000000 b82a000000 0f05 4885c0');j('0f88','close')
    h('89f8');j('e9','return')
    L('close');h('4989c1 b803000000 0f05 4c89c8')
    L('return');h('4883c428 c3');refuse(a);return a.finish()
def dns():
    # Connected UDP fd, uncompressed wire labels including final root, bytes.
    a=Image();h,j,L=a.h,a.rel,a.label
    for op,br in [('85ff','88'),('4885f6','84'),('488d42fd 483dfc000000','87'),('4889f0 4801d0','82')]:
        h(op);j('0f'+br,'bad')
    h('31c0')
    L('label');h('0fb60c06 ffc0 85c9');j('0f84','root')
    h('83f93f');j('0f87','bad');h('01c8 39d0');j('0f82','label');j('e9','bad')
    L('root');h('39d0');j('0f85','bad')
    h('53 4154 4155 4881ec00060000 89fb 448d6210 4989e5 488d7c240c 89d1 f3a4 c70700010001')
    h('48b80000010000010000 48890424 c744240800000000 4889e7 be02000000 31d2 b83e010000 0f05 4883f802');j('0f85','err')
    h('89df 4889e6 4489e2 4531d2 4531c0 4531c9 b82c000000 0f05 4c39e0');j('0f85','err')
    h('488db42400020000 ba00040000 41ba20000000 b82d000000 0f05 418d542410 4839d0');j('0f85','err')
    # Match ID, response with recursion desired, no error, one A/IN answer.
    h('4889e7 66a7');j('0f85','err')
    h('66813e8180');j('0f84','flags');h('66813e8100');j('0f85','err')
    L('flags');h('66c747040001 4883c602 4883c702 418d4c24fc f3a6');j('0f85','err')
    h('813ec00c0001');j('0f85','err');h('66817e040001');j('0f85','err');h('66817e0a0004');j('0f85','err')
    h('8b460c');j('e9','end')
    L('err');h('48c7c0b9ffffff')
    L('end');h('4881c400060000 415d 415c 5b c3');refuse(a);return a.finish()

def transfer():
    # mode 0 write full, 1 read exact, 2 read through EOF up to cap-1
    a=Image();h,j,L=a.h,a.rel,a.label
    for op,br in [('85ff','88'),('4885f6','84'),('488d42ff 483dffff0000','87'),('83f902','87'),('4889f0 4801d0','82')]:
        h(op);j('0f'+br,'bad')
    h('53 4154 4155 89cb 4989d4 4531ed 4531c0 4531c9')
    L('more');h('b82d000000 4531d2 85db');j('0f85','call');h('ffc8 41ba00400000')
    L('call');h('0f05 4883f8fc');j('0f84','more');h('4885c0');j('0f88','end');j('0f84','eof')
    h('4901c5 4801c6 4829c2');j('0f85','more')
    h('83fb02');j('0f85','ok');h('48c7c0a6ffffff');j('e9','end')
    L('eof');h('83fb02');j('0f84','ok');h('48c7c0fbffffff');j('e9','end')
    L('ok');h('4c89e8')
    L('end');h('415d 415c 5b c3');refuse(a);return a.finish()

def response():
    # One HTTP profile. Reject mismatched framing and trailing responses.
    prefix=b'HTTP/1.1 200 OK\r\nContent-Length: '
    a=Image();h,j,L=a.h,a.rel,a.label
    h('4885ff');j('0f84','bad')
    h('4881fe00000100');j('0f87','bad')
    h('4883fe%02x'%(len(prefix)+5));j('0f82','bad')
    h('4801fe');j('0f82','bad')
    h('4989f0');j('488d35','prefix');h('b9'+imm(len(prefix))+' f3a6');j('0f85','bad')
    h('31c0 31c9')
    L('digit');h('0fb617 83ea30 83fa09');j('0f87','tail')
    h('ffc1 83f905');j('0f87','bad')
    h('6bc00a 01d0 48ffc7 4c39c7');j('0f82','digit');j('e9','bad')
    L('tail');h('85c9');j('0f84','bad')
    h('4929f8 8d5004 4939d0');j('0f85','bad')
    h('813f0d0a0d0a');j('0f85','bad');h('c3');refuse(a)
    L('prefix');a.b.extend(prefix);return a.finish()

def tls():
    # provider, connected TCP fd, DNS hostname, CA file, response, capacity
    a=Image();h,j,L=a.h,a.rel,a.label
    for op,br in [('4885ff','84'),('85f6','88'),('4885d2','84'),('4885c9','84'),('4d85c0','84'),('498d41c0 483dc0ff0000','87'),('4c89c0 4c01c8','82')]:
        h(op);j('0f'+br,'bad')
    h('31c0')
    L('ops');h('48833cc700');j('0f84','bad');h('ffc0 83f80f');j('0f82','ops')
    h('31c0')
    L('host');h('440fb61402 4585d2');j('0f84','tail')
    h('4183fa2d');j('0f84','inc');h('4183fa2e');j('0f84','inc')
    h('458d5ad0 4183fb09');j('0f86','inc')
    h('4183ca20 4183ea61 4183fa19');j('0f87','bad')
    L('inc');h('ffc0 3dfe000000');j('0f82','host');j('e9','bad')
    L('tail');h('85c0');j('0f84','bad')
    h('53 4154 4155 4156 4157 4881ec00020000 4889fb 4531e4 4531ed 4d89c6 4d89cf')
    h('893424 4889542408 48894c2410 89442418')
    def api(i,check=False):
        h('ff53%02x'%(8*i))
        if check:h('83f801');j('0f85','err')
    api(0);h('4885c0');j('0f84','err');h('4889c7');api(1)
    h('4989c4 4885c0');j('0f84','err')
    h('4c89e7 488b742410 31d2');api(2,True)
    h('4c89e7 be01000000 31d2');api(3)
    h('4c89e7');api(4);h('4989c5 4885c0');j('0f84','err')
    h('4c89ef be37000000 31d2 488b4c2408');api(5,True)
    h('4c89ef 488b742408');api(6,True)
    h('4c89ef 8b3424');api(7,True)
    h('4c89ef');api(8,True)
    first=b'GET / HTTP/1.1\r\nHost: ';last=b'\r\nConnection: close\r\n\r\n'
    h('488d7c2440');j('488d35','first');h('b9'+imm(len(first))+' f3a4 488b742408 8b4c2418 f3a4')
    j('488d35','last');h('b9'+imm(len(last))+' f3a4 488d742440 4829f7 897c241c 89fa 4c89ef');api(9)
    h('3b44241c');j('0f85','err')
    h('c744242000000000')
    L('read');h('8b442420 498d3406 4489fa 29c2');j('0f84','err')
    h('4c89ef');api(10)
    h('85c0');j('0f8e','eof');h('01442420');j('e9','read')
    L('eof');h('89c6 4c89ef');api(13);h('83f806');j('0f85','err')
    h('4c89ef');api(14)
    h('4c89f7 8b742420');j('e8','http');j('e9','free')
    L('err');h('48c7c0b9ffffff')
    L('free');h('4889442428 4d85ed');j('0f84','ctx')
    h('4c89ef');api(11)
    L('ctx');h('4d85e4');j('0f84','done')
    h('4c89e7');api(12)
    L('done');h('488b442428 4881c400020000 415f 415e 415d 415c 5b c3')
    refuse(a);L('http');a.b.extend(response());L('first');a.b.extend(first);L('last');a.b.extend(last)
    return a.finish()
def records(t):
    return list(enumerate([dial(),dns(),transfer(),response(),tls(),websocket()],241))

def code():
    # stdin host byte order u16 port followed by DNS labels for a local resolver.
    a=Program([100,101,241,242]);h,j,L,e=a.h,a.rel,a.label,a.ext
    h('4881ec10010000 4531e4')
    L('read');h('31ff 4a8d3424 ba02010000 4429e2');e(100);a.guard();j('0f84','start')
    h('4101c4 4181fc01010000');j('0f87','fail');j('e9','read')
    L('start');h('4183fc05');j('0f82','fail')
    h('bf7f000001 0fb73424 ba02000000');e(241);a.guard()
    h('89c7 488d742402 418d5424fe');e(242);a.guard()
    h('890424 bf01000000 4889e6 ba04000000');e(101);h('83f804');j('0f85','fail')
    a.exits();return a.result()

def websocket():
    # ops=[EVP_EncodeBlock,SHA1], TCP fd, bytes, n 1..125, out[125], authority
    a=Image();h,j,L=a.h,a.rel,a.label
    for op,br in [('4885ff','84'),('48833f00','84'),('48837f0800','84'),('85f6','88'),('4885d2','84'),('488d41ff 4883f87c','87'),('4d85c0','84'),('4d85c9','84')]:
        h(op);j('0f'+br,'bad')
    h('31c0')
    L('host');h('450fb61401 4585d2');j('0f84','tail')
    for n in (45,46,58):
        h('4183fa%02x'%n);j('0f84','inc')
    h('458d5ad0 4183fb09');j('0f86','inc')
    h('4183ca20 4183ea61 4183fa19');j('0f87','bad')
    L('inc');h('ffc0 3d10010000');j('0f82','host');j('e9','bad')
    L('tail');h('85c0');j('0f84','bad')
    h('53 4154 4155 4156 4157 4881ec00080000 4889fb 4189f4 4989d5 4989ce 4d89c7')
    head=b'GET / HTTP/1.1\r\nHost: '
    headers=b'\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: '
    expect=b'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: '
    guid=b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11'
    def literal(label,b):
        j('488d35',label);h('b9'+imm(len(b))+' f3a4')
    def address(n,reg='rsi'):h({'rdi':'488dbc24','rsi':'488db424','rdx':'488d9424'}[reg]+imm(n))
    def xfer(off,n,mode=1):
        h('4489e7');address(off)
        if n:h('ba'+imm(n))
        h('b9'+imm(mode));j('e8','io');h('4885c0');j('0f88','err')
    address(384,'rdi');literal('head',head);h('4c89ce 89c1 f3a4');literal('fields',headers)
    h('4889bc24f0070000 4889e7 be18000000 31d2 b83e010000 0f05 83f818');j('0f85','err')
    address(32,'rdi');h('4889e6 ba10000000 ff13 83f818');j('0f85','err')
    h('488bbc24f0070000');address(32);h('b918000000 f3a4 c7070d0a0d0a 4883c704 4829e7 4881ef80010000 89fa')
    xfer(384,None,0)
    address(56,'rdi');literal('guid',guid)
    address(32,'rdi');h('be3c000000');address(96,'rdx');h('ff5308 4885c0');j('0f84','err')
    address(128,'rdi');literal('expected',expect)
    address(96);h('ba14000000 ff13 83f81c');j('0f85','err')
    h('c78424'+imm(128+len(expect)+28)+'0d0a0d0a')
    size=len(expect)+32
    xfer(1024,size);address(1024);address(128,'rdi');h('b9'+imm(size)+' f3a6');j('0f85','err')
    # One final binary message. Always mask client frames, never server frames.
    address(1280,'rdi');h('c60782 4489f0 0c80 884701 8b442410 894702 31c9')
    L('mask');h('89ca 83e203 418a440d00 32441410 88440f06 ffc1 4439f1');j('0f82','mask')
    h('418d5606');xfer(1280,None,0)
    xfer(1536,2);h('80bc240006000082');j('0f85','err')
    h('0fb6942401060000 8d42ff 83f87c');j('0f87','err')
    h('899424f8070000');xfer(1538,None)
    # Close with normal status. Require peer acknowledgment.
    address(1280,'rdi');h('66c7078882 8b442414 894702 663503e8 66894706')
    xfer(1280,8,0);xfer(1024,4);h('81bc2400040000880203e8');j('0f85','err')
    h('8b8424f8070000 89c1 4c89ff');address(1538);h('f3a4');j('e9','end')
    L('err');h('48c7c0b9ffffff')
    L('end');h('4881c400080000 415f 415e 415d 415c 5b c3')
    refuse(a);L('io');a.b.extend(transfer())
    for label,b in [('head',head),('fields',headers),('guid',guid),('expected',expect)]:
        L(label);a.b.extend(b)
    return a.finish()
