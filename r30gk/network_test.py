"""External checks of the catalog machine bytes."""
import ctypes as C, mmap, random, struct, subprocess, sys
from pathlib import Path
D=Path(sys.argv[1])
P=C.c_void_p;U=C.c_uint32;Q=C.c_uint64
maps=[]
def load(i,*args):
    b=(D/f'{i}.bin').read_bytes()
    m=mmap.mmap(-1,len(b),prot=3);m.write(b);maps.append(m)
    p=C.addressof(C.c_char.from_buffer(m))
    assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0
    return C.CFUNCTYPE(C.c_int64,*args)(p)
import threading,socket,ssl,os,contextlib,tempfile,time,base64,hashlib,signal
# Test-only local peers, no external name resolution.
dial=load(241,U,U,U);dns=load(242,U,P,Q);io=load(243,U,P,Q,U);response=load(244,P,Q)
tls=load(245,P,U,P,P,P,Q)
ip=struct.unpack('<I',socket.inet_aton('127.0.0.1'))[0]
@contextlib.contextmanager
def peer(fn,kind=1):
    with socket.socket(socket.AF_INET,kind) as s:
        s.bind(('127.0.0.1',0));s.settimeout(4)
        if kind==1:s.listen()
        errors=[]
        def serve():
            try:
                if kind==2:fn(s)
                else:
                    with s.accept()[0] as c:c.settimeout(4);fn(c)
            except BaseException as e:errors.append(e)
        worker=threading.Thread(target=serve,daemon=True);worker.start()
        try:yield s.getsockname()[1]
        finally:worker.join(5)
        assert not worker.is_alive()
        if errors:raise errors[0]
def receive(s,n):
    buf=b''
    while len(buf)<n:
        b=s.recv(n-len(buf));assert b;buf+=b
    return buf
def header(s):
    buf=b''
    while not buf.endswith(b'\r\n\r\n'):
        assert len(buf)<4096;buf+=receive(s,1)
    return buf
def resolve():
    q=b'\x04demo\x04test\0';addr=b'\xc0\x00\x02\x07'
    for mode in ['ok','id','trunc','mismatch','badlength','nxdomain','extra']:
        def server(s):
            b,src=s.recvfrom(512)
            assert b[2:]==bytes.fromhex('01000001000000000000')+q+b'\0\1\0\1'
            out=bytearray(b[:2]+bytes.fromhex('81800001000100000000')+b[12:]+bytes.fromhex('c00c000100010000001e0004')+addr)
            if mode=='id':out[0]^=1
            if mode=='trunc':out=out[:-1]
            if mode=='mismatch':out[14]^=1
            if mode=='badlength':out[-5]=5
            if mode=='nxdomain':out[3]=0x83
            if mode=='extra':out+=b'X'
            s.sendto(out,src)
        with peer(server,2) as port:
            p=subprocess.run([D/'net-query'],input=struct.pack('<H',port)+q,capture_output=True,timeout=4)
            assert (p.returncode,p.stdout)==((0,addr) if mode=='ok' else (1,b'')),(mode,p)
    assert dns(0,b'\x03x\0',3)==dns(0,b'\0\0\0',3)==-22
    print('K: UDP/DNS query, verified answer and eight malformed cases passed')
resolve()
get=b'GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n'
msg=b'HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello'
def http():
    assert dial(ip,0,1)==dial(ip,65536,1)==dial(ip,12,3)==-22
    def server(s):
        assert header(s)==get
        for k in range(0,len(msg),3):s.sendall(msg[k:k+3])
    with peer(server) as port:
        with socket.socket(fileno=dial(ip,port,1)) as s:
            fd=s.fileno();buf=C.create_string_buffer(256)
            assert io(fd,get,len(get),0)==len(get)
            n=io(fd,buf,256,2)
            assert n==len(msg) and buf.raw[:n]==msg and response(buf,n)==5,(n,buf.raw)
    for bad in [msg[:-1],msg+b'x',msg.replace(b'200',b'201'),msg.replace(b'5',b'10'),msg.replace(b'5',b'-'),msg.replace(b'5',b'5\r\nContent-Length: 5'),b'']:
        assert response(bad,len(bad))==-22
    print('K: TCP/HTTP, exact response and framing refusals passed')
http()
lib=C.CDLL('libssl.so.3')
def table(names):return (P*len(names))(*(C.cast(getattr(lib,n),P) for n in names))
ops=table('TLS_client_method SSL_CTX_new SSL_CTX_load_verify_locations SSL_CTX_set_verify SSL_new SSL_ctrl SSL_set1_host SSL_set_fd SSL_connect SSL_write SSL_read SSL_free SSL_CTX_free SSL_get_error SSL_shutdown'.split())
def https():
    with tempfile.TemporaryDirectory() as td:
        key=td+'/key';cert=td+'/cert'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-keyout',key,'-out',cert,'-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost'],capture_output=True,check=True)
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,key)
        for mode in ['ok','wronghost','untrusted','truncated','badlength']:
            def server(s):
                try:
                    with ctx.wrap_socket(s,server_side=True) as c:
                        assert mode not in ('wronghost','untrusted')
                        assert header(c)==get
                        c.sendall(msg[:6]);c.sendall(msg[6:-1] if mode=='badlength' else msg[6:])
                        if mode!='truncated':c.unwrap().close()
                except ssl.SSLError:
                    if mode not in ('wronghost','untrusted'):raise
            with peer(server) as port:
                with socket.socket(fileno=dial(ip,port,1)) as s:
                    out=C.create_string_buffer(4096)
                    n=tls(ops,s.fileno(),b'wrong.test' if mode=='wronghost' else b'localhost',b'/etc/ssl/certs/ca-certificates.crt' if mode=='untrusted' else os.fsencode(cert),out,len(out))
                    if mode=='ok':assert n==5 and out.raw[:len(msg)]==msg,(n,out.raw[:100])
                    else:assert n<0,(n,mode)
        assert tls(ops,1,b'a\rb',b'x',out,len(out))==-22
    print('K: HTTPS trusted local CA, hostname and trust failures, truncation and bad framing passed')
https()
def websocket():
    ws=load(246,P,U,P,Q,P,P);crypto=table(['EVP_EncodeBlock','SHA1'])
    for mode in ['binary','max','challenge','masked','fragment','close']:
        data=bytes(range(125)) if mode=='max' else b'Hello\0world'
        def server(s):
            raw=header(s)
            assert raw.startswith(b'GET / HTTP/1.1\r\nHost: localhost:') and b'Sec-WebSocket-Version: 13\r\n' in raw
            key=raw.split(b'Sec-WebSocket-Key: ')[1].split(b'\r')[0]
            assert len(base64.b64decode(key,validate=True))==16
            answer=base64.b64encode(hashlib.sha1(key+b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest())
            if mode=='challenge':answer=b'A'*28
            s.sendall(b'HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: '+answer+b'\r\n\r\n')
            if mode=='challenge':return
            def frame(op):
                t,n=receive(s,2);assert t==op and n&128
                mask=receive(s,4)
                return bytes(v^mask[i%4] for i,v in enumerate(receive(s,n&127)))
            assert frame(0x82)==data
            if mode=='masked':s.sendall(bytes([130,129]));return
            if mode=='fragment':s.sendall(bytes([2,10]));return
            s.sendall(bytes([130,len(data)]));s.sendall(data[::-1])
            assert frame(0x88)==b'\x03\xe8'
            s.sendall(bytes([136,2,3,233 if mode=='close' else 232]))
        with peer(server) as port:
            with socket.socket(fileno=dial(ip,port,1)) as s:
                out=C.create_string_buffer(125)
                n=ws(crypto,s.fileno(),data,len(data),out,('localhost:%d'%port).encode())
                if mode in ('binary','max'):assert n==len(data) and out.raw[:n]==data[::-1],n
                else:assert n<0 and not any(out.raw),mode
    assert ws(crypto,1,b'x',1,out,b'bad\n')==ws(crypto,1,b'x',126,out,b'localhost')==-22
    print('K: WebSocket upgrade, masked binary frames, close and challenge/frame refusals passed')
websocket()
