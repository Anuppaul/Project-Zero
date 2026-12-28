"""External qualification of the actual integrated literal supervisor/publisher path."""
import fcntl,hashlib,json,os,resource,signal,stat,struct,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28cf"
sys.path.insert(0,str(ROOT/"r28bz"))
from limits import large_request
EXE=HERE/"dbes-supervised-publish";VER=ROOT/"r28cc/dbes-receipt-verify"
SUP=ROOT/"r28cb/dbes-resource-supervisor";PUB=ROOT/"r28ce/dbes-receipt-publish"
MODES=("build-v2","inspect","authority-snapshot","lab-as2m","lab-fsize512k","lab-nofile128","lab-timeout")
FINAL="receipt.pzrsup";CAP=".pz-supervised.capture";STAGE=".pz-receipt.stage"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def verify(b,m,c,base):
    with tempfile.TemporaryFile(dir=base) as f:
        f.write(b);f.flush()
        p=subprocess.run([VER,MODES[m],str(c)],stdin=f,capture_output=True,env={},timeout=5)
        need(p.returncode==0 and not p.stdout and not p.stderr,"independent frozen verifier")
def start(base,dest,m,raw=b"",*,stall=False,shape="normal",extra=(),limit=None):
    handles=[];fds=[];pipe=None
    try:
        f=tempfile.TemporaryFile(dir=base);f.write(raw);f.flush();f.seek(0);handles.append(f)
        out=tempfile.TemporaryFile(dir=base);err=tempfile.TemporaryFile(dir=base);handles.extend((out,err))
        if stall:pipe=os.pipe2(os.O_CLOEXEC)
        dirs=[os.open(base/x,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC) for x in ("administrative","managed","anchor")];fds.extend(dirs)
        if shape=="missing":dfd=None
        elif shape=="same":dfd=os.dup(dirs[0])
        elif shape=="opath":dfd=os.open(dest,os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)
        elif shape=="file":dfd=os.open(dest,os.O_RDONLY|os.O_CLOEXEC)
        else:dfd=os.open(dest,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        if dfd is not None:fds.append(dfd)
        actual=[]
        for x in (pipe[0] if pipe else f.fileno(),out.fileno(),err.fileno(),*dirs)+((dfd,) if dfd is not None else ()):
            dup=fcntl.fcntl(x,fcntl.F_DUPFD_CLOEXEC,10);actual.append(dup);fds.append(dup)
        actions=[(os.POSIX_SPAWN_DUP2,x,i) for i,x in enumerate(actual)]
        if dfd is None:actions.append((os.POSIX_SPAWN_CLOSE,6))
        old=resource.getrlimit(resource.RLIMIT_FSIZE);oldsig=signal.getsignal(signal.SIGXFSZ)
        if limit is not None:signal.signal(signal.SIGXFSZ,signal.SIG_IGN);resource.setrlimit(resource.RLIMIT_FSIZE,(limit,old[1]))
        try:pid=os.posix_spawn(str(EXE),[str(EXE),MODES[m] if isinstance(m,int) else m,*extra],{},file_actions=actions)
        finally:
            if limit is not None:resource.setrlimit(resource.RLIMIT_FSIZE,old);signal.signal(signal.SIGXFSZ,oldsig)
        return pid,handles,pipe
    except BaseException:
        for h in handles:h.close()
        if pipe:
            for x in pipe:os.close(x)
        raise
    finally:
        for fd in fds:os.close(fd)
def observe_child(pid):
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():continue
        try:
            st=(p/"status").read_text();parent=int(next(x for x in st.splitlines() if x.startswith("PPid:")).split()[1])
            if parent!=pid:continue
            name=os.readlink(p/"exe")
            if "memfd:pz-integrated-supervisor" in name:kind="supervisor";expected=SUP
            elif "memfd:pz-integrated-publisher" in name:kind="publisher";expected=PUB
            else:continue
            fd=os.open(p/"exe",os.O_RDONLY|os.O_CLOEXEC)
            try:b=os.pread(fd,40000,0);seals=fcntl.fcntl(fd,1034)
            finally:os.close(fd)
            if b!=expected.read_bytes() or seals!=63:raise AssertionError("actual sealed executable mismatch")
            return int(p.name),kind
        except (OSError,StopIteration,ValueError):continue
    return None
def finish(job,intervention=None,observe=False):
    pid,hs,pipe=job;seen=set();injected=None;start=time.monotonic()
    try:
        while True:
            got,status=os.waitpid(pid,os.WNOHANG)
            if got:break
            if observe or intervention:
                obs=observe_child(pid)
                if obs:
                    child,kind=obs;seen.add(kind)
                    if intervention and kind=="supervisor" and injected is None:
                        os.kill(child,signal.SIGSTOP if intervention=="stop" else signal.SIGKILL);injected=child
            if time.monotonic()-start>13:
                os.kill(pid,signal.SIGKILL);os.waitpid(pid,0);raise TimeoutError("external watchdog")
            time.sleep(.001)
        for h in hs[1:]:
            h.seek(0);need(not h.read(65537),"unexpected pipeline output")
        if intervention:need(injected is not None and not Path("/proc",str(injected)).exists(),"injected child not reaped")
        return os.waitstatus_to_exitcode(status),dict(observed_sealed_children=sorted(seen),injected_child_reaped=bool(injected),elapsed_s=time.monotonic()-start)
    finally:
        for h in hs:h.close()
        if pipe:
            for x in pipe:os.close(x)
def launch(base,dest,m,raw=b"",**kw):
    intervention=kw.pop("intervention",None);observe=kw.pop("observe",False)
    return finish(start(base,dest,m,raw,**kw),intervention,observe)
def no_stages(d):need(not any((d/n).exists() or (d/n).is_symlink() for n in (CAP,STAGE)),"stage residue")
def no_final(d):need(not (d/FINAL).exists() and not (d/FINAL).is_symlink(),"unexpected final")
def published(d,m,c,base):
    no_stages(d);p=d/FINAL;s=p.lstat()
    need(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_nlink==1 and s.st_uid==os.geteuid(),"published mode")
    b=p.read_bytes();verify(b,m,c,base);return b
def main(base,out):
    exe=EXE.read_bytes();need(bytes.fromhex((HERE/"dbes-supervised-publish.hex").read_text())==exe,"literal match")
    need(exe.endswith(SUP.read_bytes()+PUB.read_bytes()),"frozen images")
    need(exe[:16]==b"\x7fELF\x02\x01\x01"+b"\0"*9 and struct.unpack_from("<HHIQQQIHHHHHH",exe,16)==(2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0),"header")
    need(struct.unpack_from("<IIQQQQQQ",exe,64)==(1,5,0,0x400000,0x400000,len(exe),len(exe),4096),"RX")
    need(struct.unpack_from("<IIQQQQQQ",exe,120)==(0x6474e551,6,0,0,0,0,0,16),"NX")
    rows=[];req,lit=large_request(base)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        root=Path(tmp)
        def folder(label):d=root/label;d.mkdir(mode=0o700);return d
        def good(label,m,raw=b"",code=0,stall=False):
            d=folder(label);c,r=launch(base,d,m,raw,stall=stall,observe=True);need(c==code,label+" exit "+str(c));b=published(d,m,c,base)
            payload=b[128:-32];outcome,wait=struct.unpack_from("<II",b,20)
            need(outcome==(0 if code==0 else 2 if code==11 else 1),"unexpected receipt outcome")
            if code==11:need(wait==9,"inner SIGKILL wait evidence")
            rows.append(dict(case=label,pipeline_exit=c,outcome=outcome,raw_wait=wait,published_bytes=len(b),payload_sha256=sha(payload),**r))
            return payload
        auth=good("initial_authority",2);clean=good("initial_build",0,req);need(len(clean)==1048576 and clean[288:]==lit,"exact build")
        report=good("initial_inspect",1,clean);need(len(report)==80 and report[:8]==b"PZINSP01","inspect")
        for label,m in (("as",3),("fsize",4),("nofile",5),("timeout",6)):
            need(not good(label,m,b"" if m==6 else req,11 if m==6 else 10,stall=m==6),"negative payload")
            need(good("recovery_"+label,0,req)==clean and good("recovery_"+label+"_inspect",1,clean)==report,"recovery drift")
        # No caller-supplied status argument; invalid authority/destination descriptors.
        for label,m,shape,extra,expected in [("unknown","unknown","normal",(),30),("caller_exit",0,"normal",("0",),30),("missing_dest",0,"missing",(),30),("same_authority",0,"same",(),30),("opath",0,"opath",(),30),("not_directory",0,"file",(),30),("wrong_mode",0,"normal",(),30)]:
            d=folder(label);target=d
            if shape=="file":target=d/"file";target.write_bytes(b"sentinel")
            if label=="wrong_mode":d.chmod(0o755)
            c,r=launch(base,target,m,req,shape=shape,extra=extra);need(c==expected,label);no_final(d);no_stages(d);rows.append(dict(case=label,pipeline_exit=c,**r))
        for name in (CAP,STAGE,FINAL):
            for kind in ("regular","symlink"):
                label={CAP:"capture",STAGE:"stage",FINAL:"final"}[name]+"_"+kind;d=folder(label);p=d/name
                sentinel=root/(label+"_sentinel");sentinel.write_bytes(b"sentinel")
                if kind=="regular":p.write_bytes(b"old")
                else:p.symlink_to(sentinel)
                before=p.lstat();c,r=launch(base,d,0,req);after=p.lstat()
                need(c==(32 if name==CAP else 24) and (before.st_dev,before.st_ino,before.st_mode)==(after.st_dev,after.st_ino,after.st_mode) and sentinel.read_bytes()==b"sentinel","collision")
                if kind=="regular":need(p.read_bytes()==b"old","existing bytes")
                for other in (CAP,STAGE,FINAL):
                    if other!=name:need(not (d/other).exists() and not (d/other).is_symlink(),"unexpected other name")
                rows.append(dict(case=label,pipeline_exit=c,preserved=True,**r))
        d=folder("setup_limit");c,r=launch(base,d,0,req,limit=100);need(c==31,"setup limit");no_final(d);no_stages(d);rows.append(dict(case="setup_limit",pipeline_exit=c,**r))
        for label,action,expected in (("supervisor_signal","kill",33),("outer_deadline","stop",35)):
            d=folder(label);c,r=launch(base,d,0,stall=True,intervention=action)
            need(c==expected,label);no_final(d);no_stages(d)
            if action=="stop":need(r["elapsed_s"]>=8,"outer deadline elapsed")
            rows.append(dict(case=label,pipeline_exit=c,**r))
        for i in range(4):
            label="concurrent_"+str(i);d=folder(label);a=start(base,d,0,req);b=start(base,d,0,req)
            ca,ra=finish(a);cb,rb=finish(b);need(0 in (ca,cb) and (ca if cb==0 else cb) in (24,32),"race exits")
            result=published(d,0,0,base);need(result[128:-32]==clean,"race payload")
            rows.append(dict(case=label,pipeline_exits=[ca,cb],payload_sha256=sha(clean),final_exact=True))
        need(good("final_authority",2)==auth,"authority drift")
        need({k for r in rows for k in r.get("observed_sealed_children",[])}=={"supervisor","publisher"},"both executable readbacks required")
    out.write_text(json.dumps(dict(schema="PZDBES-INTEGRATED-SUPERVISED-PUBLICATION-LAB-1",pipeline_bytes=len(exe),pipeline_sha256=sha(exe),cases=rows,authority_unchanged=True,production="NOT_ACCEPTED",gate_promoted=False),indent=2,sort_keys=True)+"\n")
    print(len(rows),"actual integrated case groups",flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
