"""External qualification of cooperative independent-directory OFD flock."""
import fcntl,hashlib,json,os,signal,stat,struct,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28ch"
sys.path.insert(0,str(ROOT/"r28cg"))
from test import invoke,large_request
RUN=HERE/"dbes-leased-supervised-publish";Q=HERE/"dbes-leased-receipt-quarantine";C=HERE/"dbes-leased-receipt-confirm"
VER=ROOT/"r28cc/dbes-receipt-verify"
FINAL="receipt.pzrsup";CAP=".pz-supervised.capture";STAGE=".pz-receipt.stage";ACK="owner-quiescent"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def no_stages(d):need(not any((d/n).exists() or (d/n).is_symlink() for n in (CAP,STAGE)),"stages")
def file(p,b):p.write_bytes(b);p.chmod(0o600)
def run(base,dfd,m,raw=b"",inject=None):
    dirs=[]
    with tempfile.TemporaryFile(dir=base) as f:
        f.write(raw);f.flush();f.seek(0)
        try:
            dirs=[os.open(base/x,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW) for x in ("administrative","managed","anchor")]
            return invoke(base,RUN,[m],{0:f.fileno(),**{i+3:fd for i,fd in enumerate(dirs)},6:dfd},inject=inject)
        finally:
            for fd in dirs:os.close(fd)
def recovery(base,exe,args,dfd,p,inject=None):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    try:return invoke(base,exe,args,{0:fd,3:dfd},inject=inject)
    finally:os.close(fd)
def verify(p,m,c):
    with p.open("rb") as f:r=subprocess.run([VER,m,str(c)],stdin=f,capture_output=True,env={},timeout=5)
    need(r.returncode==0 and not r.stdout and not r.stderr,"frozen verifier")
def start(base,exe,args,bindings):
    handles=[];fds=[]
    try:
        out=tempfile.TemporaryFile(dir=base);err=tempfile.TemporaryFile(dir=base);handles.extend((out,err))
        for dst,src in {**bindings,1:out.fileno(),2:err.fileno()}.items():fds.append((dst,fcntl.fcntl(src,fcntl.F_DUPFD_CLOEXEC,20)))
        pid=os.posix_spawn(str(exe),[str(exe),*args],{},file_actions=[(os.POSIX_SPAWN_DUP2,fd,dst) for dst,fd in fds])
        return pid,handles
    except BaseException:
        for h in handles:h.close()
        raise
    finally:
        for _,fd in fds:os.close(fd)
def collect(job,status=None):
    pid,hs=job
    try:
        if status is None:
            end=time.monotonic()+12
            while True:
                got,status=os.waitpid(pid,os.WNOHANG)
                if got:break
                if time.monotonic()>=end:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0);raise TimeoutError("watchdog")
                time.sleep(.001)
        for h in hs:h.seek(0);need(not h.read(65537),"native output")
        return os.waitstatus_to_exitcode(status)
    finally:
        for h in hs:h.close()
def flock_readback(pid,fd,dfd):
    try:
        s=os.stat("/proc/"+str(pid)+"/fd/"+str(fd));d=os.fstat(dfd)
        if (s.st_dev,s.st_ino)!=(d.st_dev,d.st_ino):return False
        lines=Path("/proc",str(pid),"fdinfo",str(fd)).read_text().splitlines()
        return any(x.startswith("lock:") and "FLOCK" in x and "WRITE" in x for x in lines)
    except OSError:return False
def probe_busy(dfd):
    fd=os.open(".",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=dfd)
    try:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return True
        fcntl.flock(fd,fcntl.LOCK_UN);return False
    finally:os.close(fd)
def main(base,out):
    for p in (RUN,Q,C):
        b=p.read_bytes();need(bytes.fromhex(p.with_suffix(".hex").read_text())==b,"literal match")
        need(b[:16]==b"\x7fELF\x02\x01\x01"+b"\0"*9 and struct.unpack_from("<HHIQQQIHHHHHH",b,16)==(2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0),"ELF")
        need(struct.unpack_from("<IIQQQQQQ",b,64)==(1,5,0,0x400000,0x400000,len(b),len(b),4096),"RX")
        need(struct.unpack_from("<IIQQQQQQ",b,120)==(0x6474e551,6,0,0,0,0,0,16),"NX")
    need(RUN.read_bytes().endswith((ROOT/"r28cb/dbes-resource-supervisor").read_bytes()+(ROOT/"r28ce/dbes-receipt-publish").read_bytes()),"embedded frozen pair")
    rows=[];req,lit=large_request(base)
    with tempfile.TemporaryDirectory(dir=base) as temp:
        root=Path(temp);ds=[]
        def folder(name):
            d=root/name;d.mkdir(mode=0o700);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);ds.append(fd);return d,fd
        try:
            base_dir,basefd=folder("baseline");need(run(base,basefd,"build-v2",req)==0,"leased writer baseline")
            receipt=(base_dir/FINAL).read_bytes();image=receipt[128:-32];need(len(image)==1048576 and image[288:]==lit,"baseline image");verify(base_dir/FINAL,"build-v2",0);no_stages(base_dir)
            rows.append(dict(case="writer_baseline",exit=0,verified=True))
            authdir,authfd=folder("authority");need(run(base,authfd,"authority-snapshot")==0,"authority");auth=(authdir/FINAL).read_bytes()[128:-32]
            need(recovery(base,C,["build-v2","0",ACK],basefd,base_dir/FINAL)==0,"leased confirm baseline")
            rows.append(dict(case="confirm_baseline",exit=0,verified=True))
            need(recovery(base,C,["build-v2","unknown-exit",ACK],basefd,base_dir/FINAL)==8,"leased unbound confirm")
            rows.append(dict(case="confirm_unbound",exit=8,verified=True))
            d,dfd=folder("same_ofd");file(d/CAP,b"stale");file(d/FINAL,receipt)
            # Parent locks exact same inherited descriptor, not a different pathname.
            fcntl.flock(dfd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:
                for label,code in (
                    ("writer_shared_ofd",run(base,dfd,"build-v2",req)),
                    ("quarantine_shared_ofd",recovery(base,Q,["capture",ACK],dfd,d/CAP)),
                    ("confirm_shared_ofd",recovery(base,C,["build-v2","0",ACK],dfd,d/FINAL))):
                    need(code==40,label);rows.append(dict(case=label,exit=code,same_caller_ofd=True))
                need((d/CAP).read_bytes()==b"stale" and (d/FINAL).read_bytes()==receipt and not (d/(CAP+".quarantine")).exists(),"mutated under contention")
                # Same inode through independently opened alias also blocked.
                alias=os.open(".",os.O_RDONLY|os.O_DIRECTORY,dir_fd=dfd)
                try:need(run(base,alias,"build-v2",req)==40,"alias lock")
                finally:os.close(alias)
                rows.append(dict(case="writer_alias_inode",exit=40))
                other,ofd=folder("independent");need(run(base,ofd,"build-v2",req)==0 and (other/FINAL).read_bytes()[128:-32]==image,"independent dir")
                rows.append(dict(case="independent_directory",exit=0,verified=True))
            finally:fcntl.flock(dfd,fcntl.LOCK_UN)
            need(recovery(base,Q,["capture",ACK],dfd,d/CAP)==0 and (d/(CAP+".quarantine")).read_bytes()==b"stale","quarantine after release")
            rows.append(dict(case="quarantine_after_release",exit=0,archive_preserved=True))
            need(recovery(base,C,["build-v2","0",ACK],dfd,d/FINAL)==0,"confirm after release");rows.append(dict(case="confirm_after_release",exit=0))
            # Actual live writer owns lease and is blocked on input, not an external holder.
            live,lfd=folder("live_writer");pipe=os.pipe2(os.O_CLOEXEC);authority=[]
            try:
                authority=[os.open(base/x,os.O_RDONLY|os.O_DIRECTORY) for x in ("administrative","managed","anchor")]
                job=start(base,RUN,["build-v2"],{0:pipe[0],**{i+3:v for i,v in enumerate(authority)},6:lfd})
                pid=job[0];deadline=time.monotonic()+1.5
                while not (live/CAP).exists() or not flock_readback(pid,7,lfd):
                    need(time.monotonic()<deadline,"live native lease not observed");time.sleep(.001)
                need(probe_busy(lfd),"live lease did not contend")
                need(run(base,lfd,"build-v2",req)==40,"live writer contender")
                rows.append(dict(case="live_writer_vs_writer",exit=40,actual_flock_readback=True))
                need(recovery(base,Q,["capture",ACK],lfd,live/CAP)==40,"live writer vs quarantine")
                rows.append(dict(case="live_writer_vs_quarantine",exit=40,actual_flock_readback=True))
                need(recovery(base,C,["build-v2","0",ACK],lfd,base_dir/FINAL)==40,"live writer vs confirm")
                rows.append(dict(case="live_writer_vs_confirm",exit=40,actual_flock_readback=True))
                code=collect(job);need(code==11,"live writer did not publish actual timeout");verify(live/FINAL,"build-v2",11);no_stages(live);need(not probe_busy(lfd),"lease not released")
                rows.append(dict(case="live_writer_terminal_release",exit=code,verified=True,lease_released=True))
                need(recovery(base,C,["build-v2","11",ACK],lfd,live/FINAL)==0,"negative receipt confirm")
                rows.append(dict(case="confirm_negative_after_release",exit=0))
            finally:
                for fd in pipe+tuple(authority):os.close(fd)
            # Actual confirm process holds a native lock; stop only after /proc fdinfo FLOCK.
            def pause_confirm(label,kill):
                for attempt in range(12):
                    f=os.open(base_dir/FINAL,os.O_RDONLY)
                    try:job=start(base,C,["build-v2","0",ACK],{0:f,3:basefd})
                    finally:os.close(f)
                    pid=job[0];end=time.monotonic()+.5;stopped=False;status=None
                    while time.monotonic()<end:
                        got,st=os.waitpid(pid,os.WNOHANG)
                        if got:status=st;break
                        if flock_readback(pid,4,basefd):
                            try:os.kill(pid,signal.SIGSTOP)
                            except ProcessLookupError:break
                            for _ in range(200):
                                got,st=os.waitpid(pid,os.WNOHANG|os.WUNTRACED)
                                if got:
                                    if os.WIFSTOPPED(st):stopped=True
                                    else:status=st
                                    break
                                time.sleep(.0001)
                            break
                        time.sleep(.0001)
                    if not stopped:
                        need(collect(job,status)==0,"confirm attempt failed");continue
                    try:
                        need(flock_readback(pid,4,basefd) and probe_busy(basefd),"stopped native confirm lost lock")
                        need(run(base,basefd,"build-v2",req)==40,"writer while recovery active")
                        need((base_dir/FINAL).read_bytes()==receipt,"final mutation")
                        if kill:os.kill(pid,signal.SIGKILL)
                        else:os.kill(pid,signal.SIGCONT)
                        code=collect(job);need(code==(-9 if kill else 0),"confirm terminal")
                    except BaseException:
                        try:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
                        except (OSError,ChildProcessError):pass
                        raise
                    need(not probe_busy(basefd),"kernel lease not released")
                    need(recovery(base,C,["build-v2","0",ACK],basefd,base_dir/FINAL)==0,"confirmation recovery")
                    rows.append(dict(case=label,exit=40,recovery_exit=code,actual_flock_readback=True,lease_released=True,verified=True))
                    return
                raise ValueError("could not independently pause live confirmation")
            pause_confirm("live_confirm_vs_writer_resume",False)
            pause_confirm("live_confirm_vs_writer_kill",True)
            # Actual flock syscall EIO faults, test-only; no publication/recovery mutations.
            fault,ffd=folder("fault")
            need(run(base,ffd,"build-v2",req,inject=(73,7))==41,"writer flock fault")
            need(not (fault/FINAL).exists(),"fault published");no_stages(fault);rows.append(dict(case="writer_lease_fault",exit=41))
            file(fault/STAGE,b"partial")
            need(recovery(base,Q,["stage",ACK],ffd,fault/STAGE,inject=(73,4))==41 and (fault/STAGE).read_bytes()==b"partial","quarantine flock fault")
            rows.append(dict(case="quarantine_lease_fault",exit=41))
            file(fault/FINAL,receipt);need(recovery(base,C,["build-v2","0",ACK],ffd,fault/FINAL,inject=(73,4))==41 and (fault/FINAL).read_bytes()==receipt,"confirm flock fault")
            rows.append(dict(case="confirm_lease_fault",exit=41))
            need(recovery(base,Q,["stage",ACK],ffd,fault/STAGE)==0 and (fault/(STAGE+".quarantine")).read_bytes()==b"partial","fault recovery");rows.append(dict(case="lease_fault_recovery",exit=0,archive_preserved=True))
            end,efd=folder("final_authority");need(run(base,efd,"authority-snapshot")==0 and (end/FINAL).read_bytes()[128:-32]==auth,"authority drift")
        finally:
            for fd in ds:os.close(fd)
    out.write_text(json.dumps(dict(schema="PZDBES-COOPERATIVE-DIRECTORY-LEASE-LAB-1",artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in (RUN,Q,C)},cases=rows,authority_unchanged=True,production="NOT_ACCEPTED",gate_promoted=False),indent=2,sort_keys=True)+"\n")
    print(len(rows),"actual cooperative lease case groups",flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
