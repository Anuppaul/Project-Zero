"""External interoperability tests. Public certificates are supplied as DER files."""
from application44ae4 import *
from probe44g import Test,audit,check_record
from fixture44g import hierarchy
from trust44f import now
from cryptography.hazmat.primitives import serialization,hashes
from cryptography.hazmat.primitives.asymmetric import padding
import authority44g,hashlib
from check44f import live_certificate

def paths(r12,r13):
    t=Test(transport,['x1_chain'])
    def issuer(der,dt):
        t.put(CHAIN,der);t.put(CHAIN_N,struct.pack('<I',len(der)));t.put(TIME,dt)
        return t.run('x1_chain')==0
    for data in [r12,r13]:
        assert issuer(data,b'270101000000')
        assert not issuer(data,b'300101000000')
        assert not issuer(data,b'200101000000')
        assert not issuer(data[:-1],b'270101000000')
        changed=bytearray(data);changed[-1]^=1
        assert not issuer(changed,b'270101000000')
    # Recompute the full DER pin for a corrupted test copy. RSA verification
    # must still reject the signature independently of the policy digest.
    import copy
    modified=copy.deepcopy(ANCHORS)
    modified['issuers'][1]['digest']=hashlib.sha256(changed).hexdigest()
    with patch.object(authority44g,'ANCHORS',modified):t=Test(transport,['x1_chain'])
    assert not issuer(changed,b'270101000000')
    print('PASS native X1 RSA-4096 verification of R12 and R13 at 2027-01-01 UTC, validity, pins, length and independent signature refusal')
    policy,ca,key,leaf=hierarchy()
    with patch.object(authority44g,'ANCHORS',policy):
        t=Test(transport,['public_leaf','pss'])
    def valid(name=b'atlas.test',bad=False):
        for c,offset,size in [(ca,CHAIN,CHAIN_N),(leaf,PLAIN,SIZE_SLOT)]:
            data=bytearray(c.public_bytes(serialization.Encoding.DER))
            if bad and c==leaf:data[-1]^=1
            t.put(offset,data);t.put(size,struct.pack('<I',len(data)))
        t.put(TIME,now());t.put(NAME,name+b'\x00')
        return t.run('public_leaf')==0
    assert valid() and valid(b'www.atlas.test')
    assert not valid(b'atlas.tes') and not valid(b'wrong.test') and not valid(bad=True)
    assert valid()
    msg=b'TLS 1.3 CertificateVerify primitive test'
    for salt in [32,20]:
        sig=key.sign(msg,padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=salt),hashes.SHA256())
        t.put(RSIG,sig[::-1]);t.put(DIGEST,hashlib.sha256(msg).digest())
        assert (t.run('pss')==0)==(salt==32)
        t.mem[DIGEST]^=1;assert t.run('pss')!=0
    print('PASS private test chain, multi-SAN, wrong names, altered leaf, RSA-PSS SHA256 salt length and altered message')

def http():
    from edges44ae4 import ORIGIN
    raw=Bytes()
    with compact():
        scheduled_transport(raw)
        client_bytes=raw.finish()
    def emit(a):
        a.l('test_input');a.h('488db5'+d(RECORD)+'8b8d'+d(SIZE));a.r('e9','collect')
        start=0
        for offset,label in sorted((raw.labels[n]-ORIGIN,n) for n in ('collect','response')):
            a.raw.extend(client_bytes[start:offset])
            a.l(label)
            start=offset
        a.raw.extend(client_bytes[start:])
    from probe44ae4 import Test as Wide
    t=Wide(emit,['test_input','response'])
    assert bytes(t.code[:]).count(client_bytes)==1 and program().count(client_bytes)==1
    sample=b'<html><title>Verifiable</title><body>Read <script>hidden</script>me</body></html>'
    header=b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n'
    length=b'Content-Length: %d\r\n'%len(sample)
    chunks=b'Transfer-Encoding: chunked\r\n'
    body=b'4\r\n'+sample[:4]+b'\r\n%X\r\n'%(len(sample)-4)+sample[4:]+b'\r\n0\r\n\r\n'
    def valid(data,frag=16384,frame_only=False):
        t.put(USED,bytes(4));t.put(TOTAL,bytes(40))
        for i in range(0,len(data),frag):
            part=data[i:i+frag];t.put(RECORD,part);t.put(SIZE,struct.pack('<I',len(part)))
            if t.run('test_input')!=0:return False
        if frame_only or t.mem[KIND]==4:return t.mem[FRAME]==9 and not t.mem[CLIPPED]
        return t.run('response')==0
    for code in range(200,600):
        data=b'HTTP/1.1 %d Status\r\nLocation: /new\r\nContent-Length: 0\r\n\r\n'%code
        assert valid(data,1,True)==(code in (200,301,302,303,307,308)),code
        if code==200:assert not valid(data,1)
    for code in (301,302,303,307,308):
        data=b'HTTP/1.1 %d Moved\r\nLocation: /new\r\nContent-Length: 5\r\n\r\nHello'%code
        for width in (1,3,8,1024):
            assert valid(data,width,True) and not valid(data[:-1],width,True)
            assert struct.unpack_from('<I',t.mem,FORMAT)[0]==code
    print('PASS 400 top-level statuses with untyped empty bodies, five redirect codes, 20 complete and 20 truncated transfers')
    plain=header+length+b'\r\n'+sample
    chunk=header+chunks+b'\r\n'+body
    for data in (plain,chunk):
        for k in range(1,len(data)+1):assert valid(data,k),k
        n=struct.unpack_from('<I',t.mem,END)[0]
        ptr=struct.unpack_from("<Q",t.mem,HTML)[0]-t.base+0x200000
        html=t.arena[ptr:ptr+n]
        assert html==sample
        for i in range(len(data)):assert not valid(data[:i])
    for bad in [plain.replace(b'200',b'404'),plain.replace(b'text/html',b'image/png'),plain+b'!',chunk+b'!',
                plain.replace(length,length*2),chunk.replace(chunks,chunks*2),chunk.replace(chunks,length+chunks),
                chunk.replace(b'4\r\n',b'Z\r\n'),plain.replace(length,b'Content-Encoding: gzip\r\n'+length)]:
        assert not valid(bad)
    print('PASS HTTP length and chunks, full body retained,',len(plain)+len(chunk),'fragment widths and truncated prefixes, 9 other negatives')
    huge=sample+b' '*(8*1024*1024)
    for wire in [header+b'Content-Length: %d\r\n\r\n'%len(huge)+huge,header+chunks+b'\r\n%X\r\n'%len(huge)+huge+b'\r\n0\r\n\r\n']:
        assert not valid(wire,16193) and t.mem[FRAME]==9
        assert struct.unpack_from('<QQ',t.mem,TOTAL)==(len(wire),len(huge))
        assert struct.unpack_from('<I',t.mem,USED)[0]==BUDGET and t.mem[CLIPPED]==1
        assert not valid(wire[:-1])
    print('PASS two streamed bodies of',len(huge),'bytes, retained prefix',BUDGET,'including headers, oversized and truncated rejected')
    # Interleave receive fragments with a sentinel in the old display
    # range. Even an oversized response must leave that range untouched.
    t.put(KIND,struct.pack('<I',4))
    start=0x200000+HTTP
    marker=bytes(range(256))*256
    t.arena[start:start+len(marker)]=marker
    count=0
    for mime in [b'text/plain',b'application/json']:
        top=header.replace(b'text/html',mime)
        payload=b'x'*447
        for wire in [top+b'Content-Length: 447\r\n\r\n'+payload,
                     top+chunks+b'\r\n1BF\r\n'+payload+b'\r\n0\r\n\r\n']:
            for width in (1,2,3,7,16,32,64,128,512,16384):
                assert valid(wire,width)
                offset=struct.unpack_from('<I',t.mem,HEADLEN)[0]
                assert bytes(t.mem[API_BODY+offset:API_BODY+offset+447])==payload
                assert t.arena[start:start+len(marker)]==marker
                count+=1
            assert not valid(wire[:-1])
    assert count==40
    print('PASS 40 signed fetch framing cases at old 447-byte boundary and four truncations')
    # Exercise the signed parser one byte at a time, including a
    # 304 representation length which does not describe a message body.
    def status(code,fields=b'',body=b''):
        return b'HTTP/1.1 '+code+b' Result\r\n'+fields+b'\r\n'+body
    one=b'Content-Type: text/plain\r\nContent-Length: 1\r\n'
    empty=b'Content-Length: 0\r\n'
    for code in range(200,600):
        val=str(code).encode()
        wire=status(val) if code in (204,205,304) else status(val,one,b'A')
        assert valid(wire,1),code
        assert struct.unpack_from('<I',t.mem,FORMAT)[0]==code
    assert valid(status(b'304',b'Content-Length: 400\r\n'),1)
    assert valid(status(b'200',empty),1)
    assert valid(status(b'429',b'Content-Type: text/plain\r\n'+chunks,b'0\r\n\r\n'),1)
    for bad in (b'199',b'600',b'999',b'2A0',b'2',b'20',b'2000',b'20 '):
        assert not valid(status(bad,one,b'A'),1),bad
    for code in (b'204',b'205',b'304'):
        assert not valid(status(code,empty,b'X'),1)
    for code in (b'204',b'205'):
        assert not valid(status(code,one),1)
    assert not valid(status(b'200',b'Content-Length: \r\n'),1)
    t.put(ACTIVE,struct.pack('<I',FIRST))
    t.put(FIRST+387,b'\x01')
    for code in (b'201',b'404',b'503'):
        assert not valid(status(code,one,b'A'),1)
    t.put(ACTIVE,bytes(4))
    print('PASS 400 API status codes, zero and absent bodies, 304 length, malformed framing and preflight rejection')
    # Exercise all guest destinations with sentinels before and after
    # their windows. A valid size no longer depends on header length.
    count=0
    for lane in range(LANES):
        t.put(LANE,struct.pack('<I',lane))
        base=API_BODY+lane*CHANNEL_BYTES
        t.put(base+STRIDE,b'guard')
        for n in (448,4096,65536,BODY_MAX-1,BODY_MAX,BODY_MAX+1):
            value=(bytes([65+lane])*n)
            for wire in (top+b'Content-Length: %d\r\n\r\n'%n+value,top+chunks+b'\r\n%X\r\n'%n+value+b'\r\n0\r\n\r\n'):
                assert valid(wire,4093)==(n<=BODY_MAX)
                assert t.mem[CLIPPED]==int(n>BODY_MAX)
                pos=base+struct.unpack_from('<I',t.mem,HEADLEN)[0]
                assert bytes(t.mem[pos:pos+min(n,BODY_MAX)])==value[:BODY_MAX]
                assert t.mem[base+STRIDE:base+STRIDE+5]==b'guard'
                assert t.arena[start:start+len(marker)]==marker
                count+=1
    print('PASS',count,'multi-buffer length and chunk boundaries through',BODY_MAX,'bytes including oversized refusals')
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
        assert bytes(t.mem[REQUEST:REQUEST+n]).startswith(b'GET '+path+b' HTTP/1.1\r\nHost: '+host+b'\r\n')
        assert bytes(t.mem[CONNECT:CONNECT+70]).startswith(b'CONNECT '+host+b':443 HTTP/1.1\r\n')
    for bad in (b'',b'http://example.com',b'bad..site',b'a.-b.com',b'a-.b.com',b'a.b:8080',b'u@example.com',b'example.com/a\r\nb',b'x.y/hi there'):
        assert request(bad)!=0,bad
    print('PASS request targets and Host, encoded phrase, bare host, absolute HTTPS and 9 refused inputs')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    audit();check_record();urls();http()
    paths(*(Path(n).read_bytes() for n in sys.argv[1:]))
    live_certificate()
