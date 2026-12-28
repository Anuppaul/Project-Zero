"""Isolated actual branch qualification; synthetic worker, real kernel wait statuses."""
import fcntl,hashlib,json,os,resource,signal,struct,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28cd"
sys.path.insert(0,str(ROOT/"r28cb"))
from test import invoke as frozen_invoke,large_request,MODES as FROZEN
sys.path.insert(0,str(HERE))
from worker import MODES
SUP=HERE/"dbes-lab-supervisor";WORK=HERE/"dbes-lab-worker";VER=ROOT/"r28cc/dbes-receipt-verify"
def sha(b):return hashlib.sha256(b).digest()
def need(x,msg):
    if not x:raise ValueError(msg)
def discover(pid):
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():continue
        try:
            st=(p/"status").read_text()
            parent=int(next(x for x in st.splitlines() if x.startswith("PPid:")).split()[1])
            if parent!=pid:continue
            return int(p.name)
        except (OSError,StopIteration,ValueError):pass
    return None
def readback(pid,mode):
    p=Path("/proc",str(pid))
    try:
        if "memfd:pz-resource-lab-worker" not in os.readlink(p/"exe"):return None
        status=(p/"status").read_text()
        if not any(x.split()==["NoNewPrivs:","1"] for x in status.splitlines()):return None
        vals=next(x for x in (p/"limits").read_text().splitlines() if x.startswith("Max cpu time")).split()
        expect=[str(1),str(1 if mode==3 else 2)]
        if vals[3:5]!=expect:return None
        fd=os.open(p/"exe",os.O_RDONLY|os.O_CLOEXEC)
        try:
            b=os.pread(fd,4096,0);seals=fcntl.fcntl(fd,1034)
        finally:os.close(fd)
        need(b==WORK.read_bytes() and seals==63,"worker executable/seals")
        return dict(cpu_soft=int(vals[3]),cpu_hard=int(vals[4]),seals=seals,no_new_privs=True,worker_sha256=sha(b).hex())
    except (OSError,StopIteration,IndexError):return None
def procstate(pid):
    try:return next(s.split()[1] for s in (Path("/proc",str(pid))/"status").read_text().splitlines() if s.startswith("State:"))
    except (OSError,StopIteration,IndexError):return None
def launch(base,mode,delivery=False):
    fds=[];dirs=[];pipe=os.pipe2(os.O_CLOEXEC) if mode in (6,8) else None
    with tempfile.TemporaryFile(dir=base) as inp,tempfile.NamedTemporaryFile(dir=base) as out,tempfile.TemporaryFile(dir=base) as err:
        try:
            dirs=[os.open(base/x,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC) for x in ("administrative","managed","anchor")]
            for fd in (pipe[0] if pipe else inp.fileno(),out.fileno(),err.fileno(),*dirs):fds.append(fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,10))
            actions=[(os.POSIX_SPAWN_DUP2,fd,i) for i,fd in enumerate(fds)]
            old=signal.getsignal(signal.SIGXFSZ)
            if delivery:signal.signal(signal.SIGXFSZ,signal.SIG_IGN)
            try:pid=os.posix_spawn(str(SUP),[str(SUP),MODES[mode][0]],{},file_actions=actions)
            finally:signal.signal(signal.SIGXFSZ,old)
            start=time.monotonic();child=None;seen=None;paused=False;zombie=False
            try:
                while True:
                    got,status,usage=os.wait4(pid,os.WNOHANG)
                    if got:break
                    if child is None:child=discover(pid)
                    if child and seen is None:seen=readback(child,mode)
                    if mode==6 and seen and not paused:
                        os.kill(pid,signal.SIGSTOP)
                        # Stop confirmation is an actual kernel wait event, not a sleep assumption.
                        while True:
                            got,st=os.waitpid(pid,os.WNOHANG|os.WUNTRACED)
                            if got:need(os.WIFSTOPPED(st),"supervisor exited before stop");break
                            need(time.monotonic()-start<2,"stop timeout");time.sleep(.001)
                        paused=True
                        if delivery:resource.prlimit(pid,resource.RLIMIT_FSIZE,(100,100))
                        os.write(pipe[1],b"x")
                        while procstate(child)!="Z":
                            need(time.monotonic()-start<2,"child failed to exit");time.sleep(.001)
                        zombie=True
                        # Force observed reap later than deadline, not a SIGKILL timeout.
                        if not delivery:
                            while time.monotonic()-start<.5:time.sleep(.005)
                        os.kill(pid,signal.SIGCONT)
                    if time.monotonic()-start>9:raise TimeoutError("external watchdog")
                    time.sleep(.002)
            except BaseException:
                try:os.kill(pid,signal.SIGKILL)
                except ProcessLookupError:pass
                try:os.waitpid(pid,0)
                except ChildProcessError:pass
                raise
            out.seek(0);b=out.read(1048737);err.seek(0);e=err.read(65537);need(not e,"supervisor stderr")
            if mode in (0,3,6,8):need(seen is not None and child and not Path("/proc",str(child)).exists(),"owned child observation/reap")
            return b,os.waitstatus_to_exitcode(status),dict(worker_readback=seen,child_zombie_while_parent_stopped=zombie,supervisor_wait4_user_s=usage.ru_utime,supervisor_wait4_system_s=usage.ru_stime)
        finally:
            for fd in fds+dirs:os.close(fd)
            if pipe:
                for fd in pipe:os.close(fd)
def parse(b,mode,code):
    need(len(b)>=160,"short lab receipt")
    magic,v,h,m,o,w,d,n,e,p,t,g,s=struct.unpack_from("<8s6I4Q32s32s",b)
    need((magic,v,h,m,d)==(b"PZRSLAB1",1,128,mode,MODES[mode][2]),"lab identity")
    need(n<=4194304 and e<=4194304 and p<=1048576 and len(b)==160+p,"bounds")
    need(g==sha(WORK.read_bytes()) and s==sha(b[128:-32]) and b[-32:]==sha(b[:128]),"hashes")
    valid=0<n<=1048576 and e==0 and (m!=1 or n==80) and (m!=2 or n==712)
    if o==0:need(w==0 and p==n and valid and t<d*1000000 and code==0,"success")
    elif o==1:need(w!=0 and not p and t<d*1000000 and code==10,"failure")
    elif o==2:need(not p and t>=d*1000000 and code==11,"timeout")
    elif o==3:need(w==0 and not p and not valid and t<d*1000000 and code==10,"invalid")
    else:raise ValueError("outcome")
    return dict(outcome=o,raw_wait=w,deadline_ms=d,elapsed_ns=t,stdout_bytes=n,stderr_bytes=e,payload_bytes=p,supervisor_exit=code)
def native_verify(b,mode,code,base,expect=0):
    with tempfile.TemporaryFile(dir=base) as f:
        f.write(b);f.flush()
        p=subprocess.run([VER,FROZEN[mode][0],str(code)],stdin=f,capture_output=True,env={},timeout=5)
        need(p.returncode==expect and not p.stdout and not p.stderr,"frozen verifier")
def main(base,out):
    worker=WORK.read_bytes();sup=SUP.read_bytes()
    for p,b in ((WORK,worker),(SUP,sup)):
        need(bytes.fromhex(p.with_suffix(".hex").read_text())==b,"literal match")
    need(sup[-len(worker):]==worker,"embedded worker mismatch")
    rows=[];req,lit=large_request(base)
    def frozen(m,raw=b""):
        b,c=frozen_invoke(base,FROZEN[m][0],raw);need(c==0,"frozen operation");native_verify(b,m,c,base)
        return b[128:-32]
    auth=frozen(2);clean=frozen(0,req);need(len(clean)==1048576 and clean[288:]==lit,"baseline")
    report=frozen(1,clean);need(report[:8]==b"PZINSP01" and len(report)==80,"baseline inspect")
    for m,expected in [(7,(0,0,1,0,1)),(0,(1,24,0,0,0)),(3,(1,9,0,0,0)),(9,(3,0,0,0,0)),(1,(3,0,1,0,0)),(2,(3,0,1,0,0)),(4,(3,0,1,1,0)),(5,(3,0,1048577,0,0)),(6,(2,0,1,0,0)),(8,(2,9,0,0,0))]:
        b,c,extra=launch(base,m);r=parse(b,m,c)
        print(MODES[m][0],r,extra,flush=True)
        need(tuple(r[k] for k in ("outcome","raw_wait","stdout_bytes","stderr_bytes","payload_bytes"))==expected,"unexpected branch")
        if m in (0,3):need(extra["supervisor_wait4_user_s"]+extra["supervisor_wait4_system_s"]>=.8,"CPU usage lower than limit")
        if m==6:need(extra["child_zombie_while_parent_stopped"],"late reap not independently observed")
        native_verify(b,0,c,base,2)
        need(frozen(0,req)==clean and frozen(1,clean)==report,"frozen recovery drift")
        rows.append(dict(case=MODES[m][0],**r,**extra,frozen_recovery=True,frozen_verifier_rejected_lab=True))
    b,c,extra=launch(base,6,delivery=True);need(c==14 and len(b)==100 and b[:8]==b"PZRSLAB1","partial delivery")
    native_verify(b,0,10,base,2)
    need(frozen(0,req)==clean and frozen(1,clean)==report,"delivery recovery")
    rows.append(dict(case="delivery_failure",supervisor_exit=c,partial_bytes=len(b),**extra,frozen_recovery=True,frozen_verifier_rejected_lab=True))
    need(frozen(2)==auth,"authority drift")
    out.write_text(json.dumps(dict(schema="PZDBES-LAB-SUPERVISOR-FAILURE-1",worker_bytes=len(worker),worker_sha256=sha(worker).hex(),supervisor_bytes=len(sup),supervisor_sha256=sha(sup).hex(),cases=rows,authority_unchanged=True,production="NOT_ACCEPTED",gate_promoted=False),indent=2,sort_keys=True)+"\n")
    print(len(rows),"actual stimulus groups; frozen build/inspect and verifier recovery after each",flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
