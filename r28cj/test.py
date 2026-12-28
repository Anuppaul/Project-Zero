"""External isolated qualification of crash intent, including actual guardian loss."""
import ctypes,importlib.util,json,os,signal,struct,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28cj"
spec=importlib.util.spec_from_file_location("prior_ci",ROOT/"r28ci/test.py")
ci=importlib.util.module_from_spec(spec);spec.loader.exec_module(ci)
from test import invoke,large_request,recovery,file
G=HERE/"dbes-marked-lifecycle-guardian";L=HERE/"dbes-lab-marked-lifecycle-guardian"
Q=HERE/"dbes-marked-receipt-quarantine";C=HERE/"dbes-marked-receipt-confirm"
M=".pz-guardian.intent";CAP=ci.CAP;FINAL=ci.FINAL;STAGE=ci.STAGE
need=ci.need;sha=ci.sha
def marker(d,g,fd,lab=False):
    b=(d/M).read_bytes();st=(d/M).stat();ds=os.fstat(fd)
    need(len(b)==128 and b[:8]==b"PZINTN01" and struct.unpack_from("<IIIIIIQQQ",b,8)[:8]==(1,128,int(lab),0,g,os.geteuid(),ds.st_dev,ds.st_ino),"marker fields")
    need(st.st_mode==0o100600 and st.st_nlink==1 and st.st_uid==os.geteuid() and b[56:88].hex()==sha((ci.WORK if lab else ci.FROZEN).read_bytes()) and b[88:104]!=bytes(16) and b[104:]==bytes(24),"marker identity")
    return b,st.st_ino
def reap(pid,timeout=4):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        got,status=os.waitpid(pid,os.WNOHANG)
        if got:return os.waitstatus_to_exitcode(status)
        time.sleep(.005)
    raise TimeoutError("adopted process")
def main(base,out):
    lib=ctypes.CDLL(None,use_errno=True);need(lib.prctl(36,1,0,0,0)==0,"harness subreaper")
    req,lit=large_request(base);rows=[]
    def row(n,**kw):rows.append(dict(case=n,**kw))
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        root=Path(tmp);fds=[]
        def folder(n):
            d=root/n;d.mkdir(mode=0o700);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);fds.append(fd);return d,fd
        def run(fd,m="build-v2",raw=req,**kw):return ci.run(base,G,fd,m,raw,**kw)
        def recover(d,which,source=None,ack=None):
            return recovery(base,Q,[which,ack or ("owner-verified-quiescent" if which=="intent" else "owner-quiescent")],d,source or d/({"intent":M,"capture":CAP,"stage":STAGE}[which]))
        def confirmed(d,p,code="0"):return recovery(base,C,["build-v2",code,"owner-quiescent"],d,p)
        def good(n,m,raw=b"",expected=0,stall=False):
            d,fd=folder(n);c=ci.collect(ci.start(base,G,fd,m)) if stall else run(fd,m,raw)
            need(c==expected,n+" exit "+str(c));need(not (d/M).exists() and not ci.busy(fd) and not (d/CAP).exists() and not (d/STAGE).exists(),n+" cleanup")
            p=ci.verify(d/FINAL,m,c);row(n,exit=c,verified=True,marker_removed=True,payload_sha256=sha(p));return d,p
        try:
            _,auth=good("initial_authority","authority-snapshot")
            normal,clean=good("initial_build","build-v2",req);need(len(clean)==1048576 and clean[288:]==lit,"exact image")
            _,report=good("initial_inspect","inspect",clean)
            need(confirmed(normal,normal/FINAL)==0,"confirm clean")
            row("clean_confirmation",exit=0)
            for n,m in (("as","lab-as2m"),("fsize","lab-fsize512k"),("nofile","lab-nofile128"),("timeout","lab-timeout")):
                _,p=good(n,m,req,11 if n=="timeout" else 10,n=="timeout");need(not p,"negative payload")
                _,p=good("retry_"+n,"build-v2",req);need(p==clean,"retry image")
                _,p=good("inspect_"+n,"inspect",clean);need(p==report,"retry report")
            d,fd=folder("postcommit");need(run(fd,inject=(74,3))==26 and not (d/M).exists() and ci.verify(d/FINAL,"build-v2",0)==clean and confirmed(d,d/FINAL,"unknown-exit")==8,"postcommit")
            row("postcommit",exit=26,marker_removed=True,unknown_confirm=8)
            for name,fault in (("marker_file_sync",(74,9)),("marker_directory_sync",(74,6))):
                d,fd=folder(name);code=run(fd,inject=fault);need(code==55 and (d/M).stat().st_size==128 and not (d/CAP).exists() and not (d/FINAL).exists() and not ci.busy(fd),name+" "+str(code))
                need(run(fd)==54 and recover(d,"intent")==0 and run(fd)==0 and ci.verify(d/FINAL,"build-v2",0)==clean,"fault recovery")
                row(name,exit=55,retry_blocked=True,owner_quarantine=True,retry_exact=True)
            d,fd=folder("marker_unlink_fault");code=run(fd,inject=(263,6))
            need(code==55 and (d/M).stat().st_size==128 and (d/CAP).exists() and not (d/FINAL).exists() and not ci.busy(fd),"marker unlink fault "+str(code))
            need(run(fd)==54 and recover(d,"capture")==54 and recover(d,"intent")==0 and recover(d,"capture")==0 and run(fd)==0 and ci.verify(d/FINAL,"build-v2",0)==clean,"unlink recovery")
            row("marker_unlink_fault",exit=55,retry_blocked=True,owner_quarantine=True,retry_exact=True)
            for name in ("empty","malformed","symlink","directory"):
                d,fd=folder(name);p=d/M
                if name=="symlink":p.symlink_to("absent")
                elif name=="directory":p.mkdir()
                else:file(p,b"" if name=="empty" else b"partial")
                file(d/CAP,b"stale")
                need(run(fd)==54 and recover(d,"capture")==54 and confirmed(d,normal/FINAL)==54 and not (d/FINAL).exists(),name+" block")
                row(name,exit=54,recovery_blocked=True)
            d,fd=folder("owner_restrictions");file(d/M,b"partial");file(d/"other",b"partial");file(d/(M+".quarantine"),b"older")
            need(recover(d,"intent",ack="owner-quiescent")==1 and recover(d,"intent",d/"other")==2 and recover(d,"intent")==3 and (d/M).read_bytes()==b"partial" and (d/(M+".quarantine")).read_bytes()==b"older","owner restrictions")
            row("owner_restrictions",wrong_ack=1,wrong_inode=2,collision=3,preserved=True)
            for lab in (False,True):
                name="lab_guardian_loss" if lab else "real_guardian_loss";d,fd=folder(name)
                if lab:file(d/CAP,b"stale")
                job=ci.start(base,L if lab else G,fd,"lab-hold" if lab else "build-v2");g=job[0];hold=os.dup(job[2][1]);pids=[]
                try:
                    w=ci.poll(lambda:ci.child_of(g,"memfd:pz-guardian-lab-orphan" if lab else "memfd:pz-guardian-frozen-writer"),2);pids.append(w)
                    ci.exact_memfd(w,ci.WORK if lab else ci.FROZEN)
                    o=ci.poll(lambda:ci.child_of(w,None if lab else "memfd:pz-integrated-supervisor"),2);pids.append(o)
                    if not lab:pids.append(ci.poll(lambda:ci.child_of(o,"memfd:pz-control-sealed-tool"),2))
                    before,inode=marker(d,g,fd,lab)
                    need(ci.busy(fd) and run(fd)==40 and recover(d,"intent")==40,"live admission")
                    os.kill(g,signal.SIGKILL);need(ci.collect(job)==-9,"guardian death")
                    if lab:
                        ci.poll(lambda:ci.parent_of(o)==os.getpid(),3)
                        need(reap(w)==-9 and ci.parent_of(o)==os.getpid(),"surviving orphan")
                    else:
                        end=time.monotonic()+5
                        while time.monotonic()<end:
                            try:
                                got,_=os.waitpid(-1,os.WNOHANG)
                                if not got:time.sleep(.005)
                            except ChildProcessError:break
                        need(all(not Path("/proc",str(p)).exists() for p in pids),"real descendants not gone")
                    need(not ci.busy(fd) and (d/M).read_bytes()==before and (d/M).stat().st_ino==inode,"persistent marker")
                    need(run(fd)==54 and recover(d,"capture")==54 and confirmed(d,normal/FINAL)==54,"postloss exclusion")
                    if lab:
                        need(ci.parent_of(o)==os.getpid(),"orphan survived refusal");os.write(hold,b"x");need(reap(o)==0,"orphan release")
                    need(recover(d,"intent")==0 and not (d/M).exists() and (d/(M+".quarantine")).read_bytes()==before and (d/(M+".quarantine")).stat().st_ino==inode,"marker quarantine")
                    need(recover(d,"capture")==0 and run(fd)==0 and ci.verify(d/FINAL,"build-v2",0)==clean,"owner retry")
                    row(name,guardian_exit=-9,lease_released=True,marker_retained=True,writer_blocked=True,recovery_blocked=True,owner_quarantine=True,retry_exact=True,live_orphan_observed=lab)
                finally:
                    os.close(hold)
                    for p in [g,*pids]:
                        if ci.parent_of(p)==os.getpid():
                            try:os.kill(p,signal.SIGKILL);os.waitpid(p,0)
                            except (OSError,ChildProcessError):pass
            _,a=good("final_authority","authority-snapshot");need(a==auth,"authority drift")
        finally:
            for f in fds:os.close(f)
    out.write_text(json.dumps(dict(schema="PZDBES-MARKED-GUARDIAN-LAB-1",artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in (G,L,Q,C)},cases=rows,authority_unchanged=True,production="NOT_ACCEPTED",gate_promoted=False),indent=2,sort_keys=True)+"\n")
    print(len(rows),"actual marked guardian case groups",flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
