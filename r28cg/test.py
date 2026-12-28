"""Actual owner recovery qualification with narrowly scoped external syscall faults."""
import ctypes,errno,fcntl,hashlib,json,os,resource,signal,stat,struct,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28cg"
sys.path.insert(0,str(ROOT/"r28bz"))
from limits import large_request
RUN=ROOT/"r28cf/dbes-supervised-publish";PUB=ROOT/"r28ce/dbes-receipt-publish"
VER=ROOT/"r28cc/dbes-receipt-verify";Q=HERE/"dbes-receipt-quarantine";C=HERE/"dbes-receipt-confirm"
CAP=".pz-supervised.capture";STAGE=".pz-receipt.stage";FINAL="receipt.pzrsup";ACK="owner-quiescent"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def fault(syscall,fd):
    # External test only: deny just the selected syscall/FD pair with EIO.
    class Filter(ctypes.Structure):_fields_=[("code",ctypes.c_ushort),("jt",ctypes.c_ubyte),("jf",ctypes.c_ubyte),("k",ctypes.c_uint)]
    class Prog(ctypes.Structure):_fields_=[("len",ctypes.c_ushort),("filter",ctypes.POINTER(Filter))]
    a=(Filter*6)(Filter(0x20,0,0,0),Filter(0x15,0,3,syscall),Filter(0x20,0,0,16),Filter(0x15,0,1,fd),Filter(0x06,0,0,0x50000|errno.EIO),Filter(0x06,0,0,0x7fff0000))
    p=Prog(len(a),a);lib=ctypes.CDLL(None,use_errno=True)
    if lib.prctl(38,1,0,0,0)!=0 or lib.prctl(22,2,ctypes.byref(p),0,0)!=0:os._exit(125)
def invoke(base,exe,args,bindings,*,inject=None,fsize=None):
    fds=[];handles=[]
    try:
        out=tempfile.TemporaryFile(dir=base);err=tempfile.TemporaryFile(dir=base);handles.extend((out,err))
        mapping={**bindings,1:out.fileno(),2:err.fileno()}
        for dst,src in mapping.items():fds.append((dst,fcntl.fcntl(src,fcntl.F_DUPFD_CLOEXEC,20)))
        pid=os.fork()
        if pid==0:
            try:
                for dst,src in fds:os.dup2(src,dst,inheritable=True)
                if fsize is not None:
                    signal.signal(signal.SIGXFSZ,signal.SIG_DFL);resource.setrlimit(resource.RLIMIT_FSIZE,(fsize,fsize))
                if inject:fault(*inject)
                os.execve(exe,[str(exe),*args],{})
            except BaseException:os._exit(125)
        end=time.monotonic()+14
        while True:
            got,status=os.waitpid(pid,os.WNOHANG)
            if got:break
            if time.monotonic()>=end:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0);raise TimeoutError("external watchdog")
            time.sleep(.002)
        for f in handles:f.seek(0);need(not f.read(65537),"unexpected native output")
        return os.waitstatus_to_exitcode(status)
    finally:
        for _,fd in fds:os.close(fd)
        for h in handles:h.close()
def runner(base,d,m,raw=b"",inject=None):
    ds=[]
    with tempfile.TemporaryFile(dir=base) as f:
        f.write(raw);f.flush();f.seek(0)
        try:
            ds=[os.open(base/x,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW) for x in ("administrative","managed","anchor")]
            ds.append(os.open(d,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW))
            return invoke(base,RUN,[m],{0:f.fileno(),**{i+3:fd for i,fd in enumerate(ds)}},inject=inject)
        finally:
            for fd in ds:os.close(fd)
def recovery(base,exe,args,d,source,*,write=False,inject=None,opath=False):
    f=os.open(source,(os.O_RDWR if write else os.O_RDONLY)|os.O_NOFOLLOW)
    try:
        dfd=os.open(d,(os.O_PATH if opath else os.O_RDONLY)|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:return invoke(base,exe,args,{0:f,3:dfd},inject=inject)
        finally:os.close(dfd)
    finally:os.close(f)
def verify(base,p,m,c):
    with p.open("rb") as f:
        proc=subprocess.run([VER,m,str(c)],stdin=f,capture_output=True,env={},timeout=5)
    need(proc.returncode==0 and not proc.stdout and not proc.stderr,"frozen CC")
def no_final(d):need(not (d/FINAL).exists() and not (d/FINAL).is_symlink(),"unexpected final")
def no_stages(d):need(not any((d/n).exists() or (d/n).is_symlink() for n in (CAP,STAGE)),"stale stage")
def file(p,b):p.write_bytes(b);p.chmod(0o600)
def main(base,out):
    for p in (Q,C):
        b=p.read_bytes();need(bytes.fromhex(p.with_suffix(".hex").read_text())==b,"literal match")
        need(b[:16]==b"\x7fELF\x02\x01\x01"+b"\0"*9 and struct.unpack_from("<HHIQQQIHHHHHH",b,16)==(2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0),"ELF")
        need(struct.unpack_from("<IIQQQQQQ",b,64)==(1,5,0,0x400000,0x400000,len(b),len(b),4096),"RX")
        need(struct.unpack_from("<IIQQQQQQ",b,120)==(0x6474e551,6,0,0,0,0,0,16),"NX")
    req,lit=large_request(base);rows=[]
    with tempfile.TemporaryDirectory(dir=base) as temp:
        root=Path(temp)
        def folder(n):d=root/n;d.mkdir(mode=0o700);return d
        initial=folder("initial")
        need(runner(base,initial,"build-v2",req)==0,"baseline pipeline");build=(initial/FINAL).read_bytes();image=build[128:-32]
        need(len(image)==1048576 and image[288:]==lit,"baseline image")
        verify(base,initial/FINAL,"build-v2",0)
        a=folder("authority");need(runner(base,a,"authority-snapshot")==0,"authority before");auth=(a/FINAL).read_bytes()[128:-32]
        def confirm(label,d,mode,code,expected,p=None,**kw):
            p=p or d/FINAL;before=p.read_bytes();st=p.stat()
            c=recovery(base,C,[mode,str(code),ACK],d,p,**kw);need(c==expected,label+" exit "+str(c))
            after=p.stat();need(before==p.read_bytes() and (st.st_dev,st.st_ino,st.st_mode)==(after.st_dev,after.st_ino,after.st_mode),"confirmation mutated source")
            rows.append(dict(case=label,exit=c,source_sha256=sha(before),unchanged=True))
        confirm("known_success",initial,"build-v2",0,0)
        confirm("unknown_success",initial,"build-v2","unknown-exit",8)
        confirm("wrong_exit",initial,"build-v2",10,2)
        confirm("wrong_selector",initial,"inspect",0,2)
        confirm("unknown_exit_suffix",initial,"build-v2","unknown-exitx",1)
        confirm("confirm_sync_fault",initial,"build-v2",0,5,inject=(74,3))
        confirm("confirm_opath",initial,"build-v2",0,1,opath=True)
        for label,ack in (("confirm_wrong_ack","wrong"),("confirm_ack_suffix",ACK+"x")):
            c=recovery(base,C,["build-v2","0",ack],initial,initial/FINAL);need(c==1 and (initial/FINAL).read_bytes()==build,label)
            rows.append(dict(case=label,exit=c,unchanged=True))
        negdir=folder("known_negative")
        need(runner(base,negdir,"lab-as2m",req)==10,"actual bound negative")
        confirm("known_negative",negdir,"lab-as2m",10,0)
        # Real CF publisher postcommit failure via external directory-fsync-only EIO.
        for label,m,code in (("postcommit_success","build-v2",0),("postcommit_negative","lab-as2m",10)):
            d=folder(label);c=runner(base,d,m,req,inject=(74,3));need(c==26,label+" pipeline exit "+str(c));no_stages(d)
            verify(base,d/FINAL,m,code)
            rows.append(dict(case=label,exit=c,final_present=True,source_sha256=sha((d/FINAL).read_bytes()),injected=True))
            confirm(label+"_unknown_resync",d,m,"unknown-exit",8)
            prior=(d/FINAL).read_bytes();need(runner(base,d,m,req)==24 and (d/FINAL).read_bytes()==prior,"postcommit no overwrite");rows[-1]["retry_collision_preserved"]=True
        # True capture left by CF after CB was reaped and exact unlink was faulted.
        d=folder("actual_capture");c=runner(base,d,"build-v2",req,inject=(263,6));need(c==34,"capture fault "+str(c));no_final(d)
        p=d/CAP;before=p.read_bytes();need(before[128:-32]==image,"capture content")
        verify(base,p,"build-v2",0);need(runner(base,d,"build-v2",req)==32,"stale capture refusal")
        rows.append(dict(case="actual_capture_fault",exit=c,source_bytes=len(before),injected=True))
        # True stage left by frozen publisher: kernel SIGXFSZ during stage write.
        sdir=folder("actual_stage")
        with (initial/FINAL).open("rb") as f:
            dfd=os.open(sdir,os.O_RDONLY|os.O_DIRECTORY)
            try:c=invoke(base,PUB,["build-v2","0"],{0:f.fileno(),3:dfd},fsize=100)
            finally:os.close(dfd)
        need(c==-signal.SIGXFSZ,"actual stage interruption "+str(c));no_final(sdir);need((sdir/STAGE).read_bytes()==build[:100],"partial stage")
        need(runner(base,sdir,"build-v2",req)==24,"stale stage refusal")
        rows.append(dict(case="actual_stage_signal",exit=c,source_bytes=100,injected=True))
        def quarantine(label,d,name,expected=0,*,inject=None):
            p=d/name;before=p.read_bytes();st=p.stat()
            c=recovery(base,Q,["capture" if name==CAP else "stage",ACK],d,p,inject=inject);need(c==expected,label+" exit "+str(c))
            dest=d/(name+".quarantine")
            if c in (0,5):
                need(not p.exists() and dest.read_bytes()==before and dest.stat().st_ino==st.st_ino,"quarantine identity")
            else:need(p.read_bytes()==before and p.stat().st_ino==st.st_ino,"unexpected mutation")
            rows.append(dict(case=label,exit=c,source_sha256=sha(before),source_bytes=len(before),preserved=True))
        quarantine("capture_quarantine",d,CAP);no_final(d);need(runner(base,d,"build-v2",req)==0 and (d/FINAL).read_bytes()[128:-32]==image,"capture retry");verify(base,d/FINAL,"build-v2",0);need((d/(CAP+".quarantine")).read_bytes()==before,"capture archive changed");rows[-1]["retry_exact"]=True
        quarantine("stage_quarantine",sdir,STAGE);no_final(sdir);need(runner(base,sdir,"build-v2",req)==0 and (sdir/FINAL).read_bytes()[128:-32]==image,"stage retry");verify(base,sdir/FINAL,"build-v2",0);need((sdir/(STAGE+".quarantine")).read_bytes()==build[:100],"stage archive changed");rows[-1]["retry_exact"]=True
        d=folder("quarantine_sync_fault");file(d/CAP,b"partial");quarantine("quarantine_sync_fault",d,CAP,5,inject=(74,3));need(runner(base,d,"build-v2",req)==0 and (d/FINAL).read_bytes()[128:-32]==image and (d/(CAP+".quarantine")).read_bytes()==b"partial","retry after quarantine uncertainty");verify(base,d/FINAL,"build-v2",0);rows[-1]["retry_exact"]=True
        # Existing quarantine name collision and invalid source identity/type.
        for n in ("capture","stage"):
            name=CAP if n=="capture" else STAGE
            d=folder(n+"_collision");file(d/name,b"source");file(d/(name+".quarantine"),b"old")
            quarantine(n+"_collision",d,name,3);need((d/(name+".quarantine")).read_bytes()==b"old","quarantine replaced")
        for label,kind,expected in (("different_inode","different",2),("absent_name","absent",2),("symlink_name","symlink",2),("hardlink_source","hardlink",1),("wrong_mode","mode",1),("write_fd","write",1),("opath_dir","opath",1),("wrong_ack","ack",1),("ack_suffix","suffix",1),("oversize","oversize",1)):
            d=folder(label);p=d/CAP;other=d/"other";file(other,b"other")
            if kind=="different":file(p,b"source")
            elif kind=="absent":pass
            elif kind=="symlink":p.symlink_to(other)
            elif kind=="hardlink":os.link(other,p);other=p
            elif kind=="oversize":file(p,b"x"*1048737);other=p
            else:
                file(p,b"source");other=p
                if kind=="mode":p.chmod(0o644)
            ack="wrong" if kind=="ack" else ACK+"x" if kind=="suffix" else ACK
            c=recovery(base,Q,["capture",ack],d,other,write=kind=="write",opath=kind=="opath")
            need(c==expected,label+" exit "+str(c));need(not (d/(CAP+".quarantine")).exists(),"invalid moved")
            rows.append(dict(case=label,exit=c,no_quarantine=True))
        # Confirmation refuses a complete but wrong/modified inode and malformed final.
        for label,kind,expected in (("confirm_other_inode","other",4),("confirm_missing","missing",4),("confirm_symlink","symlink",4),("confirm_hardlink","hardlink",1),("confirm_mode","mode",1),("confirm_tampered","tampered",2),("confirm_partial","partial",2),("confirm_write_fd","write",1)):
            d=folder(label);p=d/FINAL;other=d/"other";file(other,build)
            if kind=="other":file(p,build)
            elif kind=="missing":pass
            elif kind=="symlink":p.symlink_to(other)
            elif kind=="hardlink":os.link(other,p);other=p
            else:
                b=build[:-1] if kind=="partial" else build[:128]+bytes([build[128]^1])+build[129:] if kind=="tampered" else build
                file(p,b);other=p
                if kind=="mode":p.chmod(0o644)
            confirm(label,d,"build-v2",0,expected,p=other,write=kind=="write")
        final=folder("authority_after");need(runner(base,final,"authority-snapshot")==0 and (final/FINAL).read_bytes()[128:-32]==auth,"authority drift")
    out.write_text(json.dumps(dict(schema="PZDBES-OWNER-RECOVERY-LAB-1",quarantine_bytes=Q.stat().st_size,quarantine_sha256=sha(Q.read_bytes()),confirm_bytes=C.stat().st_size,confirm_sha256=sha(C.read_bytes()),cases=rows,authority_unchanged=True,production="NOT_ACCEPTED",gate_promoted=False),indent=2,sort_keys=True)+"\n")
    print(len(rows),"actual recovery case groups",flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
