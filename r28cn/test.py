"""External isolated qualification of native bootstrap and dual-tree handoff."""
import fcntl,hashlib,importlib.util,json,os,signal,struct,sys,tempfile,time
from pathlib import Path
from layout import PINS,RUNTIME
from decode_handoff import decode
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28cn"
spec=importlib.util.spec_from_file_location("prior_cm",ROOT/"r28cm/test.py");cm=importlib.util.module_from_spec(spec);spec.loader.exec_module(cm)
ci=cm.ci
from test import invoke,large_request,recovery,file,fault
B=HERE/"dbes-compatible-release-bootstrap";S=".pz-control.stage";C="control.ready"
ACK="owner-verified-quiescent";A="candidate.active";D="candidate.disabled";RINT=".pz-release.intent"
need=ci.need;sha=ci.sha
def exact(d,pins):
    need(d.stat().st_mode==0o40700 and d.stat().st_uid==os.geteuid(),"tree metadata")
    need(sorted(p.name for p in d.iterdir())==sorted(Path(p).name for p,_,_ in pins),"exact inventory")
    for p,n,digest in pins:
        f=d/Path(p).name;st=f.lstat()
        need(st.st_mode==0o100500 and st.st_uid==os.geteuid() and st.st_nlink==1 and st.st_size==n and f.read_bytes()==(ROOT/p).read_bytes() and sha(f.read_bytes())==digest,"exact "+f.name)
    return (d.stat().st_ino,{p.name:(p.stat().st_ino,sha(p.read_bytes())) for p in d.iterdir()})
def execute(base,cf,rf,args,inject=None,pipe=True):
    pair=os.pipe2(os.O_CLOEXEC) if pipe else ();fds=[];pid=None
    with tempfile.TemporaryFile(dir=base) as out,tempfile.TemporaryFile(dir=base) as err:
        try:
            for dst,src in {3:cf,4:rf,1:pair[1] if pipe else out.fileno(),2:err.fileno()}.items():fds.append((dst,fcntl.fcntl(src,fcntl.F_DUPFD_CLOEXEC,20)))
            pid=os.fork()
            if pid==0:
                try:
                    for dst,src in fds:os.dup2(src,dst,inheritable=True)
                    if inject:fault(*inject)
                    os.execve(B,[str(B),*args],{})
                except BaseException:os._exit(125)
            for _,fd in fds:os.close(fd)
            fds=[]
            if pipe:os.close(pair[1]);pair=(pair[0],)
            end=time.monotonic()+24
            while True:
                got,s=os.waitpid(pid,os.WNOHANG)
                if got:break
                if time.monotonic()>end:raise TimeoutError("bootstrap")
                time.sleep(.002)
            pid=None;err.seek(0);need(not err.read(65537),"stderr")
            if pipe:b=os.read(pair[0],65537);need(not os.read(pair[0],1),"output bound")
            else:out.seek(0);b=out.read(65537)
            return os.waitstatus_to_exitcode(s),b
        finally:
            if pid is not None:
                try:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
                except (OSError,ChildProcessError):pass
            for _,fd in fds:os.close(fd)
            for fd in pair:os.close(fd)
def record(c,r,state):
    cs=(c/C).stat();rs=(r/(A if state==2 else D)).stat();cp=c.stat();rp=r.stat()
    return b"PZCNHAND"+struct.pack("<IIIIIIQQQQQQQQII",1,384,state,3,4,0,cp.st_dev,cp.st_ino,cs.st_dev,cs.st_ino,rp.st_dev,rp.st_ino,rs.st_dev,rs.st_ino,os.geteuid(),0)+b"".join(struct.pack("<Q",n)+bytes.fromhex(d) for _,n,d in (*PINS,*RUNTIME))
def main(base,out):
    req,lit=large_request(base);rows=[]
    def row(n,**kw):rows.append(dict(case=n,**kw))
    with tempfile.TemporaryDirectory(dir=base) as t:
        root=Path(t);fds=[]
        def folder(n):
            d=root/n;d.mkdir(mode=0o700);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);fds.append(fd);return d,fd
        def boot(fd,cmd,ack=None,**kw):return invoke(base,B,[cmd,*([ack] if ack else [])],{3:fd},**kw)
        def control(n):
            d,fd=folder(n);need(boot(fd,"install")==0,"control setup");exact(d/C,PINS);return d,fd
        def select(c):
            cm.M=c/C/Path(PINS[0][0]).name;cm.D=c/C/Path(PINS[1][0]).name;cm.Q=c/C/Path(PINS[2][0]).name
        def mgr(rfd,cmd,ack=None,**kw):return invoke(base,cm.M,[cmd,*([ack] if ack else [])],{3:rfd},**kw)
        def runtime(n,active=True):
            d,fd=folder(n);need(mgr(fd,"install")==0,"runtime install")
            if active:need(mgr(fd,"activate",ACK)==0,"runtime activate")
            exact(d/(A if active else D),RUNTIME);return d,fd
        def hand(n,c,cf,r,rf,s,expected=0,**kw):
            code,b=execute(base,cf,rf,["handoff-active" if s==2 else "handoff-disabled"],**kw)
            need(code==expected,n+" "+str(code))
            if code==0:
                need(b==record(c,r,s) and len(b)==384,"exact handoff record")
                decoded=decode(b);need(decoded["production"]=="NOT_ACCEPTED" and decoded["authenticity"]=="NOT_ESTABLISHED" and decoded["state"]==("active" if s==2 else "disabled"),"decoder scope")
                row(n,exit=0,state=s,record_exact=True)
            else:need(not b,n+" unexpected report");row(n,exit=code,no_report=True)
        def expect(n,fd,cmd,code,ack=None,**kw):
            c=boot(fd,cmd,ack,**kw);need(c==code,n+" "+str(c));row(n,exit=c)
        try:
            c,cf=folder("control");r,rf=folder("runtime")
            expect("empty_verify",cf,"verify",3)
            expect("unknown_selector",cf,"wrong",1)
            expect("resync_missing_ack",cf,"resync",1)
            expect("resync_wrong_ack",cf,"resync",1,"owner-quiescent")
            expect("install_extra",cf,"install",1,ACK)
            c.chmod(0o755);expect("wrong_control_mode",cf,"install",1);c.chmod(0o700)
            opath=os.open(c,os.O_PATH|os.O_DIRECTORY)
            try:expect("opath_control",opath,"install",1)
            finally:os.close(opath)
            fcntl.flock(cf,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:expect("shared_control_lock",cf,"install",40)
            finally:fcntl.flock(cf,fcntl.LOCK_UN)
            expect("control_flock_fault",cf,"install",41,inject=(73,4))
            expect("install",cf,"install",0);control_identity=exact(c/C,PINS);select(c)
            expect("verify",cf,"verify",0);expect("duplicate_install",cf,"install",2);expect("resync",cf,"resync",0,ACK)
            need(exact(c/C,PINS)==control_identity,"control inode drift")
            hand("runtime_missing",c,cf,r,rf,1,3)
            need(mgr(rf,"install")==0,"installed manager install");runtime_identity=exact(r/D,RUNTIME)
            hand("handoff_disabled",c,cf,r,rf,1)
            hand("active_missing",c,cf,r,rf,2,2)
            hand("aliased_parents",c,cf,c,cf,1,1)
            afd=os.open(c/C,os.O_RDONLY|os.O_DIRECTORY)
            try:hand("runtime_is_control_tree",c,cf,c/C,afd,1,1)
            finally:os.close(afd)
            hand("regular_stdout",c,cf,r,rf,1,1,pipe=False)
            r.chmod(0o755);hand("wrong_runtime_mode",c,cf,r,rf,1,1);r.chmod(0o700)
            bad=os.open(r,os.O_PATH|os.O_DIRECTORY)
            try:hand("opath_runtime",c,cf,r,bad,1,1)
            finally:os.close(bad)
            fcntl.flock(rf,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:hand("shared_runtime_lock",c,cf,r,rf,1,40)
            finally:fcntl.flock(rf,fcntl.LOCK_UN)
            # FD5 control lock, FD6 control tree, FD7 runtime lock.
            hand("runtime_flock_fault",c,cf,r,rf,1,41,inject=(73,7))
            need(mgr(rf,"activate",ACK)==0 and exact(r/A,RUNTIME)==runtime_identity,"activate");hand("handoff_active",c,cf,r,rf,2)
            raw=record(c,r,2)
            for name,invalid in (("truncated",raw[:-1]),("magic",b"BADMAGIC"+raw[8:]),("scope",raw[:28]+struct.pack("<I",1)+raw[32:]),("pin",raw[:112]+bytes([raw[112]^1])+raw[113:])):
                try:decode(invalid)
                except ValueError:pass
                else:raise ValueError("decoder accepted "+name)
                row("decoder_"+name,rejected=True)
            # Run exact tools from installed control plane, not repository paths.
            d,df=folder("data_authority");code,b=cm.run(base,rf,df,["guard","authority-snapshot"]);need(code==0 and not b,"authority");auth=ci.verify(d/ci.FINAL,"authority-snapshot",0)
            d,df=folder("data_build");need(cm.run(base,rf,df,["guard","build-v2"],req)==(0,b""),"actual build");image=ci.verify(d/ci.FINAL,"build-v2",0);need(len(image)==1048576 and image[288:]==lit,"exact image")
            need(cm.run(base,rf,df,["confirm","build-v2","0","owner-quiescent"],source=d/ci.FINAL)==(0,b""),"confirm")
            code,b=cm.run(base,rf,df,["state","snapshot"]);need(code==0 and len(b)==624 and struct.unpack_from("<III",b,20)==(1,8,0),"state")
            row("installed_control_dispatch",verified=True,payload_sha256=sha(image))
            d,df=folder("data_inspect");need(cm.run(base,rf,df,["guard","inspect"],image)==(0,b""),"inspect");payload=ci.verify(d/ci.FINAL,"inspect",0);need(payload[:8]==b"PZINSP01","inspect payload")
            row("installed_inspect",verified=True,payload_sha256=sha(payload))
            # Live actual installed dispatcher retains runtime lease; handoff refuses.
            d,df=folder("live");job=cm.guard_job(base,rf,df);pid=job[0];pids=[]
            try:
                g=ci.poll(lambda:ci.child_of(pid,"memfd:pz-active-release-tool"),3);pids.append(g)
                w=ci.poll(lambda:ci.child_of(g,"memfd:pz-guardian-frozen-writer"),2);pids.append(w)
                sup=ci.poll(lambda:ci.child_of(w,"memfd:pz-integrated-supervisor"),2);pids.append(sup)
                tool=ci.poll(lambda:ci.child_of(sup,"memfd:pz-control-sealed-tool"),2);pids.append(tool)
                hand("live_runtime_busy",c,cf,r,rf,2,40);need(mgr(rf,"rollback",ACK)==40,"rollback busy")
                os.kill(w,signal.SIGKILL);code,b=cm.collect(job);need(code==50 and not b and all(not Path("/proc",str(x)).exists() for x in pids),"drain")
            finally:
                for p in [pid,*pids]:
                    if ci.parent_of(p)==os.getpid():
                        try:os.kill(p,signal.SIGKILL);os.waitpid(p,0)
                        except (OSError,ChildProcessError):pass
            need(cm.run(base,rf,df,["quarantine","capture","owner-quiescent"],source=d/ci.CAP)==(0,b"") and cm.run(base,rf,df,["guard","build-v2"],req)==(0,b"") and ci.verify(d/ci.FINAL,"build-v2",0)==image,"live recovery")
            row("installed_root_crash_recovery",exit=50,retry_exact=True)
            # Real release prelaunch fsync fault, installed owner quarantine, exact handoff.
            d,df=folder("release_fault");need(cm.run(base,rf,df,["guard","build-v2"],req,inject=(74,7))==(67,b"") and (r/RINT).exists(),"actual release fault")
            hand("real_release_intent_block",c,cf,r,rf,2,54)
            old=(r/RINT).read_bytes();need(recovery(base,cm.Q,["intent",ACK],r,r/RINT)==0 and (r/(RINT+".quarantine")).read_bytes()==old,"installed release quarantine")
            hand("after_owner_release_quarantine",c,cf,r,rf,2)
            need(cm.run(base,rf,df,["guard","build-v2"],req)==(0,b"") and ci.verify(d/ci.FINAL,"build-v2",0)==image,"release retry")
            row("installed_release_recovery",retry_exact=True)
            need(mgr(rf,"rollback",ACK)==0 and exact(r/D,RUNTIME)==runtime_identity,"rollback");hand("postrollback_disabled",c,cf,r,rf,1);hand("postrollback_active_refusal",c,cf,r,rf,2,2)
            need(mgr(rf,"activate",ACK)==0 and exact(r/A,RUNTIME)==runtime_identity and exact(c/C,PINS)==control_identity,"reactivation")
            d,df=folder("data_authority_end");need(cm.run(base,rf,df,["guard","authority-snapshot"])==(0,b"") and ci.verify(d/ci.FINAL,"authority-snapshot",0)==auth,"authority drift");row("authority_unchanged",verified=True)
            # Both control and runtime full compatibility checks, no output on failure.
            for n,mut in (("old_manager",lambda p:(p/Path(PINS[0][0]).name).write_bytes((ROOT/"r28cl/dbes-marked-release-candidate").read_bytes())),("same_size_dispatch",lambda p:(p/Path(PINS[1][0]).name).write_bytes(b"\0"+(p/Path(PINS[1][0]).name).read_bytes()[1:])),("extra_control",lambda p:file(p/"extra",b"x")),("missing_helper",lambda p:(p/Path(PINS[2][0]).name).unlink())):
                cc,ccf=control(n);p=cc/C
                if n in ("old_manager","same_size_dispatch"):
                    f=p/Path(PINS[int(n=="same_size_dispatch")][0]).name;f.chmod(0o700);mut(p);f.chmod(0o500)
                else:mut(p)
                hand(n,cc,ccf,r,rf,2,3);need(boot(ccf,"verify")==3,"control verify tamper")
            for n,mut in (("runtime_mixed_unmarked",lambda p:(p/Path(RUNTIME[0][0]).name).write_bytes(ci.GUARD.read_bytes())),("runtime_extra",lambda p:file(p/"extra",b"x")),("runtime_symlink",lambda p:((p/Path(RUNTIME[1][0]).name).unlink(),(p/Path(RUNTIME[1][0]).name).symlink_to(ROOT/RUNTIME[1][0])))):
                rr,rrf=runtime(n);p=rr/A
                if n=="runtime_mixed_unmarked":f=p/Path(RUNTIME[0][0]).name;f.chmod(0o700);mut(p);f.chmod(0o500)
                else:mut(p)
                hand(n,c,cf,rr,rrf,2,3)
            for n,path,kind,expected in (("runtime_other_state",D,"dir",2),("runtime_stage",".pz-candidate.stage","dir",2),("runtime_marker_symlink",RINT,"sym",54),("runtime_marker_empty",RINT,"empty",54)):
                rr,rrf=runtime(n)
                if kind=="dir":(rr/path).mkdir()
                elif kind=="sym":(rr/path).symlink_to("missing")
                else:file(rr/path,b"")
                hand(n,c,cf,rr,rrf,2,expected)
            cc,ccf=control("stale_control");(cc/S).mkdir();hand("stale_control_stage",cc,ccf,r,rf,2,2)
            # Install fault and no-replace state publication evidence.
            for n,kw,expected in (("control_file_sync",dict(inject=(74,6)),4),("control_rename_fault",dict(inject=(316,3)),4),("control_partial_signal",dict(fsize=100),-signal.SIGXFSZ)):
                cc,ccf=folder(n);code=boot(ccf,"install",**kw)
                need(code==expected and (cc/S).exists() and not (cc/C).exists() and boot(ccf,"install")==2 and boot(ccf,"verify")==2,n+" "+str(code))
                row(n,exit=code,stage_preserved=True)
            cc,ccf=folder("control_postcommit");need(boot(ccf,"install",inject=(74,3))==5,"postcommit")
            before=exact(cc/C,PINS);need(boot(ccf,"verify")==0 and boot(ccf,"resync",ACK,inject=(74,3))==4 and boot(ccf,"resync",ACK)==0 and exact(cc/C,PINS)==before,"resync")
            row("control_postcommit_sync",exit=5,exact_preserved=True,resync_success=True)
            hand("resynced_control_handoff",cc,ccf,r,rf,2)
        finally:
            for fd in fds:os.close(fd)
    b=B.read_bytes();out.write_text(json.dumps(dict(schema="PZDBES-COMPATIBLE-HANDOFF-LAB-1",artifact=dict(bytes=len(b),sha256=sha(b)),cases=rows,production="NOT_ACCEPTED",gate_promoted=False,owner_physical_acceptance=False),indent=2,sort_keys=True)+"\n")
    print(len(rows),"actual compatibility handoff groups")
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
