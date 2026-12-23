"""Independent deadline oracle with R22-A contrast and interop.
Test timing is wall monotonic; generous scheduler tolerance is not a real-time guarantee.
"""
import csv,time,threading,subprocess as sp,socket,sys,struct,signal,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'r22a'))
from test import result,packet,freeport,listener,allrecv
# Import module above is the frozen R22-A oracle, not this __main__.
def start(exe):
    p=freeport();proc=sp.Popen([exe,str(p)],stdout=sp.PIPE,stderr=sp.PIPE)
    assert proc.stdout.readline()==b'READY\n';return proc,p,time.monotonic()
def finish(proc,expected):
    assert proc.wait(timeout=4)==expected
    assert proc.stdout.read()==b'' and proc.stderr.read()==b''
    proc.stdout.close();proc.stderr.close()
def connect(p):
    s=socket.create_connection(('127.0.0.1',p),timeout=3);s.settimeout(3);return s
def safe_send(s,b):
    try:s.sendall(b);return True
    except (BrokenPipeError,ConnectionResetError):return False
def shutdown(s):
    try:s.shutdown(socket.SHUT_WR)
    except OSError:pass
def server_case(exe,kind,old=False):
    p,port,t=start(exe);data=b'abc';observed=[]
    # Independent wait observes child termination even while peer sleeps.
    def watch():
        try:p.wait(timeout=4);observed.append(time.monotonic()-t)
        except sp.TimeoutExpired:pass
    watcher=threading.Thread(target=watch);watcher.start()
    try:
        if kind=='no-peer':
            finish(p,1);watcher.join();assert observed;return observed[0]
        if kind=='accept-split':time.sleep(.65)
        with connect(port) as s:
            if kind=='fast':
                for b in packet(data):assert safe_send(s,bytes([b]));time.sleep(.03)
                shutdown(s);want=result(data)
            elif kind=='trickle':
                # Sum 1.3s, each gap far below former 1s inactivity timeout.
                for b in packet(data):
                    if not safe_send(s,bytes([b])):break
                    time.sleep(.22)
                shutdown(s);want=result(data) if old else b''
            elif kind=='accept-split':
                safe_send(s,packet(data));time.sleep(.55);shutdown(s);want=result(data) if old else b''
            elif kind=='no-eof':safe_send(s,packet(data));want=b''
            elif kind=='partial':safe_send(s,packet(data)[:2]);want=b''
            else:raise ValueError(kind)
            assert allrecv(s)==want,(kind,old)
        finish(p,0 if kind=='fast' or old else 1)
        watcher.join();assert observed;return observed[0]
    finally:
        if p.poll() is None:p.kill();p.wait()
        watcher.join()
def client_case(exe,kind,old=False):
    data=b'abc';r=result(data);err=[]
    with listener() as l:
        def peer():
            try:
                with l.accept()[0] as s:
                    s.settimeout(3);assert allrecv(s)==packet(data)
                    if kind=='fast':
                        for b in r:assert safe_send(s,bytes([b]));time.sleep(.02)
                        shutdown(s)
                    elif kind=='trickle':
                        for b in r:
                            if not safe_send(s,bytes([b])):break
                            time.sleep(.13)
                        shutdown(s)
                    elif kind=='no-eof':safe_send(s,r);time.sleep(1.3)
                    elif kind=='partial':safe_send(s,r[:2]);time.sleep(1.3)
            except BaseException as e:err.append(e)
        t=threading.Thread(target=peer);t.start();begin=time.monotonic()
        try:
            p=sp.run([exe,str(l.getsockname()[1])],input=data,capture_output=True,timeout=4)
            elapsed=time.monotonic()-begin
            assert p.returncode==(0 if kind=='fast' or old else 1) and p.stdout==(r if kind=='fast' or old else b'') and not p.stderr,(kind,p)
        finally:t.join(timeout=4)
        assert not t.is_alive() and not err,err
    return elapsed
def stop_resume(server):
    p,_,t=start(server)
    try:
        os.kill(p.pid,signal.SIGSTOP)
        _,status=os.waitpid(p.pid,os.WUNTRACED)
        assert os.WIFSTOPPED(status)
        time.sleep(1.15)
        t=time.monotonic();os.kill(p.pid,signal.SIGCONT);finish(p,1)
        elapsed=time.monotonic()-t
        assert elapsed<.5,elapsed
        return elapsed
    finally:
        if p.poll() is None:p.kill();p.wait()
def interop(client,server):
    p,port,_=start(server);d=bytes(range(256))*16
    try:
        r=sp.run([client,str(port)],input=d,capture_output=True,timeout=4)
        assert r.returncode==0 and r.stdout==result(d) and not r.stderr
        finish(p,0)
    finally:
        if p.poll() is None:p.kill();p.wait()
def main():
    builds=[('native',ROOT/'client',ROOT/'server')]
    if len(sys.argv)>1:
        d=Path(sys.argv[1]);builds += [(b,d/f'{b}-client',d/f'{b}-server') for b in ('dynamic','static')]
    w=csv.writer(sys.stdout,lineterminator='\n');w.writerow(['build','side','case','elapsed_seconds','expected'])
    for label,client,server in builds:
        for kind in ('fast','trickle','accept-split','no-peer','no-eof','partial'):
            elapsed=server_case(server,kind)
            assert elapsed<1.5 and (kind=='fast' or elapsed>=.8),(label,kind,elapsed)
            w.writerow([label,'server',kind,f'{elapsed:.6f}','ok' if kind=='fast' else 'reject'])
        for kind in ('fast','trickle','no-eof','partial'):
            elapsed=client_case(client,kind)
            assert elapsed<1.5 and (kind=='fast' or elapsed>=.8),(label,kind,elapsed)
            w.writerow([label,'client',kind,f'{elapsed:.6f}','ok' if kind=='fast' else 'reject'])
        w.writerow([label,'server','stop_resume_after_deadline',f'{stop_resume(server):.6f}','reject_after_resume'])
    # Demonstrate original allows exact same over-budget fragmentation.
    old=ROOT.parent/'r22a'
    for kind in ('trickle','accept-split'):
        elapsed=server_case(old/'server',kind,True);assert elapsed>1.0
        w.writerow(['R22-A','server',kind,f'{elapsed:.6f}','old_accepts_over_budget'])
    elapsed=client_case(old/'client','trickle',True);assert elapsed>1.0
    w.writerow(['R22-A','client','trickle',f'{elapsed:.6f}','old_accepts_over_budget'])
    interop(ROOT/'client',old/'server');interop(old/'client',ROOT/'server')
    print('R22-A cross-pair wire compatibility: 2/2 PASS',file=sys.stderr)
if __name__=='__main__':main()
