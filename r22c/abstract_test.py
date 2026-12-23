"""Opt-in native standalone abstract transport acceptance, separate from fd evidence.
Returns 77 on an explicitly unavailable socket facility, not a successful test.
"""
import errno,os,random,socket,subprocess as sp,threading
from test import ROOT,request,response,result,allrecv,shut,finish
def address(n):return b'\0pz.r22c.'+n.to_bytes(2,'big')
def listener():
    for _ in range(30):
        n=random.SystemRandom().randrange(1024,65536);s=socket.socket(socket.AF_UNIX)
        try:s.bind(address(n));s.listen(1);s.settimeout(3);return n,s
        except OSError as e:
            s.close()
            if e.errno!=errno.EADDRINUSE:raise
    raise RuntimeError('no available abstract address')
def main():
    try:n,s=listener()
    except OSError as e:
        if e.errno in (errno.EPERM,errno.EACCES,errno.EAFNOSUPPORT):
            print(f'BLOCKED: abstract Unix listener unavailable: errno {e.errno}');return 77
        raise
    # Independent Python listener, pinned kernel PID of this process.
    d=b'abstract';errors=[]
    def peer():
        try:
            with s,s.accept()[0] as p:
                assert allrecv(p)==request(d);p.sendall(response(d));shut(p)
        except BaseException as e:errors.append(e)
    t=threading.Thread(target=peer);t.start()
    r=sp.run([ROOT/'client',str(n),str(os.getpid())],input=d,capture_output=True,timeout=4);t.join(timeout=4)
    assert not errors and not t.is_alive() and (r.returncode,r.stdout,r.stderr)==(0,result(d),b'')
    # Native bound endpoint, Python client pinned by server.
    n,s=listener();s.close()
    p=sp.Popen([ROOT/'server',str(n),str(os.getpid())],stdout=sp.PIPE,stderr=sp.PIPE)
    try:
        assert p.stdout.readline()==b'READY\n'
        with socket.socket(socket.AF_UNIX) as c:
            c.settimeout(3);c.connect(address(n));c.sendall(request(d));shut(c);assert allrecv(c)==response(d)
        finish(p,0)
    finally:
        if p.poll() is None:p.kill();p.wait()
    # Native pair and duplicate endpoint: no replacement of live listener.
    n,s=listener();s.close()
    p=sp.Popen([ROOT/'server',str(n)],stdout=sp.PIPE,stderr=sp.PIPE)
    try:
        assert p.stdout.readline()==b'READY\n'
        r=sp.run([ROOT/'server',str(n)],capture_output=True,timeout=4)
        assert (r.returncode,r.stdout,r.stderr)==(1,b'',b'')
        r=sp.run([ROOT/'client',str(n)],input=d,capture_output=True,timeout=4)
        assert (r.returncode,r.stdout,r.stderr)==(0,result(d),b'');finish(p,0)
    finally:
        if p.poll() is None:p.kill();p.wait()
    print('4 abstract listener/independent peer/native pair/duplicate-bind cases PASS')
    return 0
if __name__=='__main__':raise SystemExit(main())
