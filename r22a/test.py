#!/usr/bin/env python3
"""Independent protocol/ABI oracle. Python is external test tooling only."""
import ctypes as C, mmap, os, pathlib, random, socket, struct, subprocess, sys, threading, time
ROOT=pathlib.Path(__file__).resolve().parent
CLIENT=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'client'
SERVER=pathlib.Path(sys.argv[2]).resolve() if len(sys.argv)>2 else ROOT/'server'
R=random.Random(2201)
def result(data):
    h=14695981039346656037
    for v in data:h=((h^v)*1099511628211)&((1<<64)-1)
    return struct.pack('>IQ',len(data),h)
def packet(data):return struct.pack('>I',len(data))+data
def listener():
    s=socket.socket();s.settimeout(3);s.bind(('127.0.0.1',0));s.listen();return s
def freeport():
    with listener() as s:return s.getsockname()[1]
def start():
    p=freeport()
    s=subprocess.Popen([SERVER,str(p)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    assert s.stdout.readline()==b'READY\n',(s.poll(),s.stderr.read())
    return s,p
def allrecv(s):
    data=bytearray()
    while True:
        try:b=s.recv(8192)
        except ConnectionResetError:break
        if not b:return bytes(data)
        data+=b
    return bytes(data)
def cli(port,data,timeout=5):
    return subprocess.run([CLIENT,str(port)],input=data,capture_output=True,timeout=timeout)
def finish(p,want):
    assert p.wait(timeout=5)==want
    assert p.stdout.read()==b'' and p.stderr.read()==b''
    p.stdout.close();p.stderr.close()
def serve_python(data,response,fragment=False,stall=False):
    with listener() as l:
        err=[]
        def peer():
            try:
                with l.accept()[0] as s:
                    s.settimeout(3);assert allrecv(s)==packet(data)
                    if stall:time.sleep(1.5)
                    else:
                        if fragment:
                            for b in response:s.sendall(bytes([b]));time.sleep(.001)
                        else:s.sendall(response)
                        s.shutdown(socket.SHUT_WR)
            except BaseException as e:err.append(e)
        t=threading.Thread(target=peer);t.start()
        try:r=cli(l.getsockname()[1],data)
        finally:t.join(timeout=5)
        assert not t.is_alive() and not err,err
        return r
def server_case(raw,expected,ok,fragment=False,stall=False):
    p,port=start()
    with socket.create_connection(('127.0.0.1',port),timeout=3) as s:
        if fragment:
            for i in range(0,len(raw),7):s.sendall(raw[i:i+7])
        else:s.sendall(raw)
        if stall:time.sleep(1.5)
        else:s.shutdown(socket.SHUT_WR)
        assert allrecv(s)==expected
    finish(p,0 if ok else 1)
def good(r,data):assert r.returncode==0 and r.stdout==result(data) and not r.stderr,r
def bad(r):assert r.returncode==1 and r.stdout==b'' and r.stderr==b'',r
def protocol():
    fixtures=[b'',b'hello',bytes(range(256)),b'\0'*4096,b'x'*4096]+[R.randbytes(n) for n in (1,2,3,4,7,15,16,31,32,63,64,127,128,255,257,511,512,1023,1024,2048,4095,4096)]
    for i,d in enumerate(fixtures):
        server_case(packet(d),result(d),True,fragment=i%2==0)
        good(serve_python(d,result(d),fragment=i%2==0),d)
        p,port=start();good(cli(port,d),d);finish(p,0)
    print(f'{len(fixtures)*3} independent server/client/paired cases')
    d=b'abc'
    malformed=[b'',b'\0',b'\0\0',b'\0\0\0',struct.pack('>I',4097),struct.pack('>I',0xffffffff),packet(d)[:-1],packet(d)+b'x',packet(b'')+b'\x00',struct.pack('>I',4096)+b'x']
    for raw in malformed:server_case(raw,b'',False)
    response=result(d)
    wrong=[response[:i] for i in range(12)]+[response+b'x',bytes([response[0]^1])+response[1:],response[:-1]+bytes([response[-1]^1])]
    for res in wrong:bad(serve_python(d,res))
    for s in ('','0','1023','65536','-1','+1024',' 1024','1024 ','a','9999999999999'):
        bad(cli(s,b''))
        r=subprocess.run([SERVER,s],capture_output=True,timeout=5);bad(r)
    bad(cli(freeport(),b'x'))
    bad(cli(freeport(),b'x'*4097))
    for exe in (CLIENT,SERVER):
        for args in ([],['12345','x']):bad(subprocess.run([exe,*args],capture_output=True,timeout=5))
    p,port=start();finish(p,1)
    server_case(packet(d),b'',False,stall=True)
    bad(serve_python(d,response,stall=True))
    # Existing listener rejects same port; no unrelated socket takeover.
    with listener() as l:bad(subprocess.run([SERVER,str(l.getsockname()[1])],capture_output=True,timeout=5))
    print(f'{len(malformed)+len(wrong)+20+2+4+3+1} negative/timeout/invocation cases')
def abi():
    # Independently map the exact published native bytes RX; no generated machine instructions.
    counts=0
    for mode in ('client','server'):
        data=(ROOT/mode).read_bytes()
        offsets={name:int(hexoff,16) for hexoff,name in (x.split() for x in (ROOT/(mode+'.map')).read_text().splitlines())}
        mm=mmap.mmap(-1,len(data),prot=mmap.PROT_READ|mmap.PROT_WRITE);mm.write(data)
        base=C.addressof(C.c_char.from_buffer(mm));lib=C.CDLL(None,use_errno=True)
        assert lib.mprotect(C.c_void_p(base),C.c_size_t(len(data)),5)==0
        def f(name,res,*args):return C.CFUNCTYPE(res,*args)(base+offsets[name])
        i=C.c_int; ptr=C.c_void_p; sz=C.c_size_t
        digest=f('digest',C.c_uint64,ptr,C.c_uint32);parse=f('parse',i,C.c_char_p)
        fill=f('fill',i,i,ptr,sz); send=f('send',i,i,ptr,sz);write=f('write',i,i,ptr,sz)
        eof=f('eof',i,i,ptr);collect=f('collect',i,i,ptr,sz);opening=f('open',i,i,i)
        tm=f('timeouts',i,i)
        for n in range(257):
            data=R.randbytes(n);b=C.create_string_buffer(data)
            assert digest(b,n)==struct.unpack('>IQ',result(data))[1];counts+=1
        for n in (1024,12345,65535):assert parse(str(n).encode())==n;counts+=1
        for p in (b'',b'0',b'65536',b'-1234'):assert parse(p)==-1;counts+=1
        # Independent direct-call socket/pipe transfer, fd remains borrowed.
        for n in (0,1,17,4096):
            payload=R.randbytes(n);b=C.create_string_buffer(payload);dst=C.create_string_buffer(n+1)
            a,s=socket.socketpair()
            try:
                assert tm(a.fileno())==0
                assert send(a.fileno(),b,n)==0
                assert fill(s.fileno(),dst,n)==0 and dst.raw[:n]==payload
                a.shutdown(socket.SHUT_WR);assert eof(s.fileno(),dst)==0
                assert fill(s.fileno(),dst,1)==-1
                counts+=5
            finally:a.close();s.close()
            r,w=os.pipe()
            try:
                assert write(w,b,n)==0;os.close(w);w=-1
                assert collect(r,dst,n+1)==n and dst.raw[:n]==payload;counts+=2
            finally:
                os.close(r)
                if w!=-1:os.close(w)
        a,s=socket.socketpair()
        try:
            dst=C.create_string_buffer(8)
            def fragmented():
                for b in (b'ab',b'cd',b'efgh'):
                    a.sendall(b);time.sleep(.02)
            t=threading.Thread(target=fragmented);t.start()
            assert fill(s.fileno(),dst,8)==0 and dst.raw==b'abcdefgh';t.join()
            a.sendall(b'x');assert eof(s.fileno(),dst)==-1
        finally:a.close();s.close()
        a,s=socket.socketpair();s.close()
        try:assert send(a.fileno(),dst,1)==-1
        finally:a.close()
        r,w=os.pipe()
        try:
            os.write(w,b'ab');assert collect(r,dst,2)==-1
        finally:os.close(r);os.close(w)
        counts+=4
        p=freeport();fd=opening(p,1);assert fd>=0
        ls=socket.socket(fileno=fd)
        try:
            assert ls.getsockname()==('127.0.0.1',p)
            fd2=opening(p,0);assert fd2>=0
            with socket.socket(fileno=fd2) as c, ls.accept()[0] as peer:
                assert c.getpeername()==('127.0.0.1',p)
            counts+=3
        finally:ls.close()
        mm.close()
    print(f'{counts} independent direct-call ABI checks across both ELF images')
if __name__=='__main__':
    protocol()
    if len(sys.argv)==1:abi()
