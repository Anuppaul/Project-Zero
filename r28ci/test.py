"""Actual isolated guardian qualification, including separately labeled orphan stimulus."""
import fcntl,hashlib,json,os,signal,struct,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28ci"
sys.path.insert(0,str(ROOT/"r28cg"))
from test import invoke,large_request
GUARD=HERE/"dbes-lifecycle-guardian";LAB=HERE/"dbes-lab-lifecycle-guardian";WORK=HERE/"dbes-lab-orphan-worker"
FROZEN=ROOT/"r28cf/dbes-supervised-publish";VER=ROOT/"r28cc/dbes-receipt-verify"
LEASE=ROOT/"r28ch/dbes-leased-supervised-publish";Q=ROOT/"r28ch/dbes-leased-receipt-quarantine"
CAP=".pz-supervised.capture";FINAL="receipt.pzrsup";STAGE=".pz-receipt.stage"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def dirs(base):return [os.open(base/x,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW) for x in ("administrative","managed","anchor")]
def run(base,exe,dfd,m,raw=b"",inject=None,args=()):
    ds=[]
    with tempfile.TemporaryFile(dir=base) as f:
        f.write(raw);f.flush();f.seek(0)
        try:
            ds=dirs(base);return invoke(base,exe,[m,*args],{0:f.fileno(),**{i+3:fd for i,fd in enumerate(ds)},6:dfd},inject=inject)
        finally:
            for fd in ds:os.close(fd)
def start(base,exe,dfd,m):
    ds=[];fds=[];handles=[];pipe=os.pipe2(os.O_CLOEXEC)
    try:
        out=tempfile.TemporaryFile(dir=base);err=tempfile.TemporaryFile(dir=base);handles.extend((out,err))
        ds=dirs(base)
        for i,fd in enumerate((pipe[0],out.fileno(),err.fileno(),*ds,dfd)):fds.append((i,fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,20)))
        pid=os.posix_spawn(str(exe),[str(exe),m],{},file_actions=[(os.POSIX_SPAWN_DUP2,f,i) for i,f in fds])
        return pid,handles,pipe
    except BaseException:
        for h in handles:h.close()
        for x in pipe:os.close(x)
        raise
    finally:
        for x in ds:os.close(x)
        for _,x in fds:os.close(x)
def collect(job,limit=24):
    pid,hs,pipe=job
    try:
        deadline=time.monotonic()+limit
        while True:
            got,status=os.waitpid(pid,os.WNOHANG)
            if got:break
            if time.monotonic()>=deadline:
                os.kill(pid,signal.SIGKILL);os.waitpid(pid,0);raise TimeoutError("external watchdog")
            time.sleep(.001)
        for h in hs:
            h.seek(0);need(not h.read(65537),"unexpected guardian output")
        return os.waitstatus_to_exitcode(status)
    finally:
        for h in hs:h.close()
        for x in pipe:os.close(x)
def parent_of(pid):
    try:return int(next(x for x in Path("/proc",str(pid),"status").read_text().splitlines() if x.startswith("PPid:")).split()[1])
    except (OSError,StopIteration,ValueError):return None
def child_of(pid,fragment=None):
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():continue
        n=int(p.name)
        if parent_of(n)!=pid:continue
        try:
            if fragment is None or fragment in os.readlink(p/"exe"):return n
        except OSError:pass
    return None
def poll(fn,seconds):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        v=fn()
        if v:return v
        time.sleep(.001)
    raise TimeoutError("process observation")
def exact_memfd(pid,expect):
    fd=os.open("/proc/"+str(pid)+"/exe",os.O_RDONLY|os.O_CLOEXEC)
    try:b=os.pread(fd,65536,0);s=fcntl.fcntl(fd,1034)
    finally:os.close(fd)
    need(b==expect.read_bytes() and s==63,"actual sealed root mismatch")
def lease_seen(pid,dfd):
    try:
        st=os.stat("/proc/"+str(pid)+"/fd/7");d=os.fstat(dfd)
        return (st.st_dev,st.st_ino)==(d.st_dev,d.st_ino) and any(x.startswith("lock:") and "FLOCK" in x and "WRITE" in x for x in Path("/proc",str(pid),"fdinfo","7").read_text().splitlines())
    except OSError:return False
def busy(dfd):
    fd=os.open(".",os.O_RDONLY|os.O_DIRECTORY,dir_fd=dfd)
    try:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return True
        fcntl.flock(fd,fcntl.LOCK_UN);return False
    finally:os.close(fd)
def quarantine(base,dfd,p):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    try:return invoke(base,Q,["capture","owner-quiescent"],{0:fd,3:dfd})
    finally:os.close(fd)
def verify(p,m,c):
    with p.open("rb") as f:r=subprocess.run([VER,m,str(c)],stdin=f,capture_output=True,env={},timeout=5)
    need(r.returncode==0 and not r.stdout and not r.stderr,"frozen CC verification")
    return p.read_bytes()[128:-32]
def main(base,out):
    for p in (GUARD,LAB,WORK):
        b=p.read_bytes();need(bytes.fromhex(p.with_suffix(".hex").read_text())==b,"literal match")
        need(b[:16]==b"\x7fELF\x02\x01\x01"+b"\0"*9 and struct.unpack_from("<HHIQQQIHHHHHH",b,16)==(2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0),"ELF")
    need(GUARD.read_bytes().endswith(FROZEN.read_bytes()) and LAB.read_bytes().endswith(WORK.read_bytes()),"embedded image pins")
    rows=[];req,lit=large_request(base)
    with tempfile.TemporaryDirectory(dir=base) as temp:
        root=Path(temp);fds=[]
        def folder(n):
            d=root/n;d.mkdir(mode=0o700);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);fds.append(fd);return d,fd
        try:
            def good(label,m,data=b"",expected=0,stall=False):
                d,fd=folder(label);code=collect(start(base,GUARD,fd,m)) if stall else run(base,GUARD,fd,m,data)
                need(code==expected,label+" exit "+str(code));need(not busy(fd) and not (d/CAP).exists() and not (d/STAGE).exists(),"terminal cleanup")
                payload=verify(d/FINAL,m,code);rows.append(dict(case=label,exit=code,payload_sha256=sha(payload),verified=True,lease_released=True));return payload
            auth=good("initial_authority","authority-snapshot")
            clean=good("initial_build","build-v2",req);need(len(clean)==1048576 and clean[288:]==lit,"exact image")
            report=good("initial_inspect","inspect",clean);need(len(report)==80 and report[:8]==b"PZINSP01","inspect")
            for n,m in (("as","lab-as2m"),("fsize","lab-fsize512k"),("nofile","lab-nofile128"),("timeout","lab-timeout")):
                need(not good(n,m,req,11 if n=="timeout" else 10,stall=n=="timeout"),"negative payload")
                need(good("recovery_"+n,"build-v2",req)==clean and good("recovery_"+n+"_inspect","inspect",clean)==report,"recovery drift")
            d,fd=folder("shared");fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:need(run(base,GUARD,fd,"build-v2",req)==40 and not (d/CAP).exists(),"same OFD contention")
            finally:fcntl.flock(fd,fcntl.LOCK_UN)
            rows.append(dict(case="shared_ofd_refusal",exit=40))
            for label,exe,m,expected,inject,args in (("unknown",GUARD,"unknown",30,None,()),("extra",GUARD,"build-v2",30,None,("0",)),("lab_selector_on_real",GUARD,"lab-hold",30,None,()),("real_selector_on_lab",LAB,"build-v2",30,None,()),("flock_fault",GUARD,"build-v2",41,(73,7),()),("subreaper_fault",GUARD,"build-v2",42,(157,36),())):
                d,fd=folder(label);c=run(base,exe,fd,m,req,inject=inject,args=args);need(c==expected,label+" "+str(c));need(not (d/CAP).exists() and not (d/FINAL).exists() and not busy(fd),"prelaunch mutation")
                rows.append(dict(case=label,exit=c,lease_released=True))
            # Actual frozen runner postcommit uncertainty continues to propagate.
            d,fd=folder("postcommit");c=run(base,GUARD,fd,"build-v2",req,inject=(74,3));need(c==26 and verify(d/FINAL,"build-v2",0)==clean and not busy(fd),"postcommit forwarding")
            rows.append(dict(case="postcommit_uncertainty",exit=c,final_present=True,lease_released=True))
            # Actual root crash while nested real supervisor/delegate are live.
            d,fd=folder("real_crash");job=start(base,GUARD,fd,"build-v2");g=job[0]
            try:
                w=poll(lambda:child_of(g,"memfd:pz-guardian-frozen-writer"),1);exact_memfd(w,FROZEN)
                sup=poll(lambda:child_of(w,"memfd:pz-integrated-supervisor"),1)
                delegate=poll(lambda:child_of(sup,"memfd:pz-control-sealed-tool"),1)
                need(lease_seen(g,fd) and busy(fd),"guardian lease missing")
                os.kill(w,signal.SIGKILL);c=collect(job)
                need(c==50 and all(not Path("/proc",str(x)).exists() for x in (w,sup,delegate)) and not busy(fd) and not (d/FINAL).exists(),"real crash drain")
            except BaseException:
                # Only known test-owned PIDs; guardian may be already reaped.
                try:os.kill(g,signal.SIGKILL);os.waitpid(g,0)
                except (OSError,ChildProcessError):pass
                raise
            need((d/CAP).is_file(),"actual stale capture absent")
            need(quarantine(base,fd,d/CAP)==0,"crash quarantine")
            need(run(base,GUARD,fd,"build-v2",req)==0 and verify(d/FINAL,"build-v2",0)==clean,"crash retry")
            rows.append(dict(case="real_writer_crash",exit=c,actual_nested_pids_reaped=True,lease_released=True,stale_capture_quarantined=True,retry_exact=True))
            # Separate lab-only root deliberately leaves a live child behind.
            for label,intervene,expected,mode in (("lab_orphan_crash",True,50,"lab-hold"),("lab_orphan_deadline",False,51,"lab-hold"),("lab_orphan_normal_exit",False,52,"lab-root-exit")):
                d,fd=folder(label);(d/CAP).write_bytes(b"stale");(d/CAP).chmod(0o600)
                job=start(base,LAB,fd,mode);g=job[0];rootpid=None;orphan=None
                try:
                    rootpid=poll(lambda:child_of(g,"memfd:pz-guardian-lab-orphan"),1);exact_memfd(rootpid,WORK)
                    orphan=poll(lambda:child_of(rootpid),1)
                    if intervene:os.kill(rootpid,signal.SIGKILL)
                    poll(lambda:parent_of(orphan)==g and not Path("/proc",str(rootpid)).exists(),4)
                    need(not Path("/proc",str(rootpid)).exists() and lease_seen(g,fd) and busy(fd),"adopted live child lease")
                    need(run(base,LEASE,fd,"build-v2",req)==40 and quarantine(base,fd,d/CAP)==40,"live orphan exclusion")
                    need((d/CAP).read_bytes()==b"stale" and not (d/FINAL).exists(),"mutated under orphan lease")
                    os.write(job[2][1],b"x");c=collect(job)
                    need(c==expected and not Path("/proc",str(orphan)).exists() and not busy(fd),"orphan drain release")
                except BaseException:
                    for pid in (orphan,rootpid,g):
                        if pid:
                            try:os.kill(pid,signal.SIGKILL)
                            except ProcessLookupError:pass
                    try:os.waitpid(g,0)
                    except ChildProcessError:pass
                    raise
                need(quarantine(base,fd,d/CAP)==0 and (d/(CAP+".quarantine")).read_bytes()==b"stale","orphan recovery")
                need(run(base,GUARD,fd,"build-v2",req)==0 and verify(d/FINAL,"build-v2",0)==clean,"orphan retry")
                rows.append(dict(case=label,exit=c,adopted_live_child_observed=True,lease_held_after_root_reaped=True,writer_blocked=True,recovery_blocked=True,orphan_reaped=True,lease_released=True,retry_exact=True))
            need(good("final_authority","authority-snapshot")==auth,"authority drift")
        finally:
            for f in fds:os.close(f)
    out.write_text(json.dumps(dict(schema="PZDBES-LIFECYCLE-GUARDIAN-LAB-1",artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in (GUARD,LAB,WORK)},cases=rows,authority_unchanged=True,production="NOT_ACCEPTED",gate_promoted=False),indent=2,sort_keys=True)+"\n")
    print(len(rows),"actual guardian case groups",flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
