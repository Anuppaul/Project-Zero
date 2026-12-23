#!/usr/bin/env python3
"""External independent wire, endpoint-policy, ABI and timeout verifier."""
import ctypes as C, mmap, csv, os, pathlib, random, socket, struct, subprocess as sp, sys, threading, time, signal
ROOT=pathlib.Path(__file__).resolve().parent
REQ=b'PZTX\x01\x01\x00\x00'
REP=b'PZTX\x01\x02\x00\x00'
def result(data):
    h=14695981039346656037
    for v in data:h=((h^v)*1099511628211)&((1<<64)-1)
    return struct.pack('>IQ',len(data),h)
def packet(data):return REQ+struct.pack('>I',len(data))+data
def reply(data):return REP+result(data)
def listener():
    s=socket.socket();s.settimeout(3);s.bind(('127.0.0.1',0));s.listen();return s
def freeport():
    with listener() as s:return s.getsockname()[1]
def start(exe):
    port=freeport();p=sp.Popen([exe,str(port)],stdout=sp.PIPE,stderr=sp.PIPE)
    assert p.stdout.readline()==b'READY\n'
    return p,port
def cleanup(p):
    if p.poll() is None:p.kill();p.wait(timeout=4)
    p.stdout.close();p.stderr.close()
def finish(p,want):
    assert p.wait(timeout=4)==want
    assert p.stdout.read()==p.stderr.read()==b''
def allrecv(s):
    data=bytearray()
    while True:
        try:b=s.recv(8192)
        except ConnectionResetError:return bytes(data)
        if not b:return bytes(data)
        data+=b
def send(s,b):
    try:s.sendall(b);return True
    except (BrokenPipeError,ConnectionResetError):return False
def halfclose(s):
    try:s.shutdown(socket.SHUT_WR)
    except OSError:pass
def client(exe,port,data):
    return sp.run([exe,str(port)],input=data,capture_output=True,timeout=4)
def check(r,data=None):
    assert (r.returncode,r.stdout,r.stderr)==((1,b'',b'') if data is None else (0,result(data),b'')),r
def server_case(exe,raw,want=None,fragment=False,source=None):
    p,port=start(exe)
    try:
        with socket.socket() as s:
            s.settimeout(3)
            if source:s.bind((source,0))
            s.connect(('127.0.0.1',port))
            for i in range(0,len(raw),7 if fragment else max(1,len(raw))):
                if not send(s,raw[i:i+(7 if fragment else len(raw))]):break
            halfclose(s)
            assert allrecv(s)==(b'' if want is None else reply(want))
        finish(p,int(want is None))
    finally:cleanup(p)
def client_case(exe,data,raw,want=None,fragment=False):
    errors=[]
    with listener() as l:
        def peer():
            try:
                with l.accept()[0] as s:
                    s.settimeout(3);assert allrecv(s)==packet(data)
                    for i in range(0,len(raw),1 if fragment else max(1,len(raw))):
                        if not send(s,raw[i:i+(1 if fragment else len(raw))]):break
                        if fragment:time.sleep(.001)
                    halfclose(s)
            except BaseException as e:errors.append(e)
        t=threading.Thread(target=peer);t.start()
        try:check(client(exe,l.getsockname()[1],data),want)
        finally:t.join(4)
        assert not t.is_alive() and not errors,errors
def pair(c,s,data,success):
    p,port=start(s)
    try:check(client(c,port,data),data if success else None);finish(p,0 if success else 1)
    finally:cleanup(p)
def mutate(data,n):
    for i in range(n):
        for bit in range(8):
            yield data[:i]+bytes([data[i]^(1<<bit)])+data[i+1:]
def wire(c,s):
    rng=random.Random(2203);counts={}
    fixtures=[b'',b'hello',bytes(range(256)),b'\0'*4096,b'x'*4096]+[rng.randbytes(n) for n in (1,2,3,4,7,15,16,31,32,63,64,127,128,255,257,511,512,1023,1024,2048,4095,4096)]
    for i,d in enumerate(fixtures):
        server_case(s,packet(d),d,fragment=i%2==0)
        client_case(c,d,reply(d),d,fragment=i%2==0)
        pair(c,s,d,True)
    counts['valid']=len(fixtures)*3
    d=b'abc';q=packet(d);r=reply(d)
    requests=[q[:i] for i in range(len(q))]+list(mutate(q,12))+[REQ+struct.pack('>I',n) for n in (4097,0xffffffff)]+[q+b'x',packet(b'')+b'\0',struct.pack('>I',3)+d]
    for raw in requests:server_case(s,raw)
    counts['bad_request']=len(requests)
    responses=[r[:i] for i in range(len(r))]+list(mutate(r,20))+[r+b'x',result(d)]
    for raw in responses:client_case(c,d,raw)
    counts['bad_response']=len(responses)
    for v in range(256):
        if v==1:continue
        # All version byte values other than supported 1.
        server_case(s,q[:4]+bytes([v])+q[5:])
        client_case(c,d,r[:4]+bytes([v])+r[5:])
    counts['unsupported_version']=510
    for arg in ('','0','1023','65536','-1','+1024',' 1024','1024 ','a','9999999999999'):
        check(client(c,arg,b''));check(sp.run([s,arg],capture_output=True,timeout=4))
    for exe in (c,s):
        for args in ([],['12345','x']):check(sp.run([exe,*args],capture_output=True,timeout=4))
    check(client(c,freeport(),b'x'))
    # Oversize input must reject before connecting to a real listener.
    with listener() as l:
        check(client(c,l.getsockname()[1],b'x'*4097))
        l.settimeout(.03)
        try:
            a,_=l.accept()
            a.close()
            raise AssertionError('oversize input connected')
        except socket.timeout:pass
    with listener() as l:check(sp.run([s,str(l.getsockname()[1])],capture_output=True,timeout=4))
    counts['invocation']=27
    # Real TCP alias: correctly formatted request nevertheless rejected.
    server_case(s,q,source='127.0.0.2')
    counts['source_alias']=1
    return counts
def direct_peer():
    count=0
    for name in ('client','server'):
        raw=(ROOT/name).read_bytes();offsets={n:int(o,16) for o,n in (line.split() for line in (ROOT/(name+'.map')).read_text().splitlines())}
        mm=mmap.mmap(-1,len(raw),prot=mmap.PROT_READ|mmap.PROT_WRITE);mm.write(raw)
        addr=C.addressof(C.c_char.from_buffer(mm));lib=C.CDLL(None,use_errno=True)
        assert lib.mprotect(C.c_void_p(addr),C.c_size_t(len(raw)),5)==0
        peer=C.CFUNCTYPE(C.c_int,C.c_int)(addr+offsets['peer'])
        assert peer(-1)==-1;count+=1
        r,w=os.pipe()
        try:assert peer(r)==-1;count+=1
        finally:os.close(r);os.close(w)
        with socket.socket() as u:assert peer(u.fileno())==-1;count+=1
        a,b=socket.socketpair()
        try:assert peer(a.fileno())==-1;count+=1
        finally:a.close();b.close()
        with listener() as l:
            assert peer(l.fileno())==-1;count+=1
            for source,expect in [('127.0.0.1',0),('127.0.0.2',-1)]:
                with socket.socket() as a:
                    a.bind((source,0));a.connect(l.getsockname())
                    with l.accept()[0] as b:
                        assert peer(a.fileno())==0 and peer(b.fileno())==expect
                        # Borrowed fds remain usable.
                        a.sendall(b'x');assert b.recv(1)==b'x'
                        count+=2
        mm.close()
    return count
def deadline_server(exe,kind):
    p,port=start(exe);begin=time.monotonic();observed=[]
    def watch():
        p.wait(timeout=4);observed.append(time.monotonic()-begin)
    t=threading.Thread(target=watch);t.start()
    try:
        if kind!='no-peer':
            if kind=='accept-split':time.sleep(.65)
            with socket.create_connection(('127.0.0.1',port),timeout=3) as s:
                s.settimeout(3);q=packet(b'abc')
                if kind in ('fast','trickle'):
                    for x in q:
                        if not send(s,bytes([x])):break
                        time.sleep(.012 if kind=='fast' else .11)
                    halfclose(s)
                elif kind=='accept-split':send(s,q);time.sleep(.55);halfclose(s)
                elif kind=='no-eof':send(s,q)
                elif kind=='partial':send(s,q[:9])
                assert allrecv(s)==(reply(b'abc') if kind=='fast' else b'')
        finish(p,0 if kind=='fast' else 1)
    finally:cleanup(p);t.join()
    assert observed
    return observed[0]
def deadline_client(exe,kind):
    d=b'abc';r=reply(d);errors=[]
    with listener() as l:
        def peer():
            try:
                with l.accept()[0] as s:
                    s.settimeout(3);assert allrecv(s)==packet(d)
                    if kind in ('fast','trickle'):
                        for x in r:
                            if not send(s,bytes([x])):break
                            time.sleep(.01 if kind=='fast' else .08)
                        halfclose(s)
                    elif kind=='no-eof':send(s,r);time.sleep(1.3)
                    elif kind=='partial':send(s,r[:9]);time.sleep(1.3)
            except BaseException as e:errors.append(e)
        t=threading.Thread(target=peer);t.start();begin=time.monotonic()
        try:
            check(client(exe,l.getsockname()[1],d),d if kind=='fast' else None)
            elapsed=time.monotonic()-begin
        finally:t.join(4)
        assert not t.is_alive() and not errors,errors
    return elapsed
def stop_resume(s):
    p,_=start(s)
    try:
        os.kill(p.pid,signal.SIGSTOP)
        _,status=os.waitpid(p.pid,os.WUNTRACED);assert os.WIFSTOPPED(status)
        time.sleep(1.15);t=time.monotonic();os.kill(p.pid,signal.SIGCONT);finish(p,1)
        elapsed=time.monotonic()-t;assert elapsed<.5
        return elapsed
    finally:cleanup(p)
def main(out,builddir):
    builds=[('native',ROOT/'client',ROOT/'server')]
    if builddir:
        builds += [(b,builddir/f'{b}-client',builddir/f'{b}-server') for b in ('dynamic','static')]
    with (out/'wire.csv').open('x') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['build','category','passed'])
        for name,c,s in builds:
            for cat,count in wire(c,s).items():w.writerow([name,cat,count]);f.flush()
        w.writerow(['native','direct_peer_checks',direct_peer()])
        old=ROOT.parent/'r22b'
        pair(ROOT/'client',old/'server',b'abc',False);pair(old/'client',ROOT/'server',b'abc',False)
        w.writerow(['native','legacy_rejected_both_directions',2])
        for name,c,s in builds[1:]:
            pair(c,ROOT/'server',b'hello',True);pair(ROOT/'client',s,b'hello',True)
            w.writerow([name,'cross_pair_native',2])
    with (out/'deadline.csv').open('x') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['build','side','case','elapsed_seconds','expected'])
        for name,c,s in builds:
            for side,exe,fn,kinds in [('server',s,deadline_server,('fast','trickle','accept-split','no-peer','no-eof','partial')),('client',c,deadline_client,('fast','trickle','no-eof','partial'))]:
                for kind in kinds:
                    elapsed=fn(exe,kind)
                    assert elapsed<1.5 and (kind=='fast' or elapsed>=.8),(name,side,kind,elapsed)
                    w.writerow([name,side,kind,f'{elapsed:.6f}','ok' if kind=='fast' else 'reject']);f.flush()
            w.writerow([name,'server','stop_resume',f'{stop_resume(s):.6f}','reject_after_resume'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else None)
