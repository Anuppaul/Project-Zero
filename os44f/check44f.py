"""Independent HTTPS leaf collection for positive/negative verification. No VM data injection."""
from probe44f import Test,audit,check_record
from reader44f import *
from trust44f import proxy,trust,now
import socket,ssl
from datetime import timedelta
from cryptography import x509

def live_certificate():
    host='example.com'
    with socket.create_connection(('127.0.0.1',proxy()),timeout=30) as sock:
        sock.sendall(b'CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n')
        buf=b''
        while not buf.endswith(b'\r\n\r\n'):
            b=sock.recv(1)
            assert b and len(buf)<8192
            buf+=b
        assert buf.startswith(b'HTTP/1.1 200 ')
        with ssl.create_default_context().wrap_socket(sock,server_hostname=host) as session:
            leaf=session.getpeercert(binary_form=True)
    anchor=trust()
    t=Test(tls,['certificate'])
    def accepted(data=leaf,name=host,stamp=None,ca=anchor):
        t.put(MOD,ca[:384]);t.put(ISSUER,ca[384:])
        t.put(TIME,stamp or now());t.put(NAME,name.encode()+bytes(1))
        t.put(SIZE_SLOT,struct.pack('<I',len(data)));t.put(PLAIN,data)
        return t.run('certificate')==0
    assert accepted()
    for wrong in ('example.co','x.example.com','example.org','example.com.evil'):
        assert not accepted(name=wrong)
    c=x509.load_der_x509_certificate(leaf)
    for when in (c.not_valid_before_utc-timedelta(seconds=1),c.not_valid_after_utc+timedelta(seconds=1)):
        assert not accepted(stamp=when.strftime('%y%m%d%H%M%S').encode())
    for idx in (70,391):
        ca=bytearray(anchor);ca[idx]^=1
        assert not accepted(ca=ca)
    for idx in (55,-1):
        changed=bytearray(leaf);changed[idx]^=1
        assert not accepted(changed)
    for data in (leaf[:-1],leaf+b'x',leaf[:4]):assert not accepted(data)
    print('PASS managed leaf agrees with verified host TLS. Rejected 4 wrong names, 2 dates, wrong anchor and issuer, altered body and signature, 3 length errors')

def http():
    t=Test(reader,['response'])
    sample=b'<html><title>Verifiable</title><body>Read <script>hidden</script>me</body></html>'
    header=b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n'
    length=b'Content-Length: %d\r\n'%len(sample)
    chunks=b'Transfer-Encoding: chunked\r\n'
    body=b'4\r\n'+sample[:4]+b'\r\n%X\r\n'%(len(sample)-4)+sample[4:]+b'\r\n0\r\n\r\n'
    def valid(data):
        t.put(HTTP,data);t.put(USED,struct.pack('<I',len(data)))
        return t.run('response')==0
    plain=header+length+b'\r\n'+sample
    chunk=header+chunks+b'\r\n'+body
    for data in (plain,chunk):
        assert valid(data)
        n=struct.unpack_from('<I',t.mem,END)[0]
        html=t.mem[PAGE:PAGE+n]
        assert b'Verifiable' in html and b'Read me' in html and b'hidden' not in html
        for i in range(len(data)):assert not valid(data[:i])
    for bad in [plain.replace(b'200',b'404'),plain.replace(b'text/html',b'image/png'),plain+b'!',chunk+b'!',
                plain.replace(length,length*2),chunk.replace(chunks,chunks*2),chunk.replace(chunks,length+chunks),
                chunk.replace(b'4\r\n',b'Z\r\n'),plain.replace(length,b'Content-Encoding: gzip\r\n'+length)]:
        assert not valid(bad)
    print('PASS HTTP Content-Length, multi-chunk, script omission, all',len(plain)+len(chunk),'truncated prefixes and 9 framing/status/type negatives')
def urls():
    # Resolve unrelated entry points to traps for this one-function host check.
    def emit(a):
        client(a)
        for _,label in a.fix:
            if label not in a.labels:a.l(label);a.h('cc')
    t=Test(emit,['build_request'])
    def request(s):
        t.put(JUMP,bytes.fromhex('ffffffff'));t.put(INPUT,s+bytes(1))
        return t.run('build_request')
    for value,host,path in [(b'red planet',b'search.brave.com',b'/search?q=red%20planet'),
                            (b'example.com',b'example.com',b'/'),(b'https://Example.com/Abc',b'example.com',b'/Abc')]:
        assert request(value)==0
        n=struct.unpack_from('<I',t.mem,RLEN)[0]
        assert t.mem[REQUEST:REQUEST+n].startswith(b'GET '+path+b' HTTP/1.1\r\nHost: '+host+b'\r\n')
        assert t.mem[CONNECT:CONNECT+70].startswith(b'CONNECT '+host+b':443 HTTP/1.1\r\n')
    for bad in (b'',b'http://example.com',b'bad..site',b'a.-b.com',b'a-.b.com',b'a.b:8080',b'u@example.com',b'example.com/a\r\nb',b'x.y/hi there'):
        assert request(bad)!=0,bad
    print('PASS request targets and Host, encoded phrase, bare host, absolute HTTPS and 9 refused inputs')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    audit();check_record();http();urls();live_certificate()
