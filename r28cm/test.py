"""External isolated actual installed-byte dispatch, leases and release marker recovery."""
import ctypes,fcntl,hashlib,importlib.util,json,os,signal,struct,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28cm"
spec=importlib.util.spec_from_file_location("prior_ci",ROOT/"r28ci/test.py");ci=importlib.util.module_from_spec(spec);spec.loader.exec_module(ci)
from test import invoke,large_request,recovery,file,fault
M=HERE/"dbes-lifetime-release-manager";D=HERE/"dbes-active-release-dispatch";Q=HERE/"dbes-release-intent-quarantine"
G=ROOT/"r28cj/dbes-marked-lifecycle-guardian";CAP=ci.CAP;FINAL=ci.FINAL;INTENT=".pz-release.intent";DATAINT=".pz-guardian.intent";ACK="owner-verified-quiescent"
need=ci.need;sha=ci.sha
def site_fault(n,fd,ip,err):
    class Filter(ctypes.Structure):_fields_=[("code",ctypes.c_ushort),("jt",ctypes.c_ubyte),("jf",ctypes.c_ubyte),("k",ctypes.c_uint)]
    class Prog(ctypes.Structure):_fields_=[("len",ctypes.c_ushort),("filter",ctypes.POINTER(Filter))]
    a=(Filter*10)(Filter(0x20,0,0,0),Filter(0x15,0,7,n),Filter(0x20,0,0,16),Filter(0x15,0,5,fd),Filter(0x20,0,0,8),Filter(0x15,0,3,ip&0xffffffff),Filter(0x20,0,0,12),Filter(0x15,0,1,ip>>32),Filter(0x06,0,0,0x50000|err),Filter(0x06,0,0,0x7fff0000))
    p=Prog(len(a),a);lib=ctypes.CDLL(None,use_errno=True)
    if lib.prctl(38,1,0,0,0)!=0 or lib.prctl(22,2,ctypes.byref(p),0,0)!=0:os._exit(125)
def start(base,args,bindings,*,pipe_input=False,inject=None,site=None):
    fds=[];handles=[];inp=os.pipe2(os.O_CLOEXEC) if pipe_input else ();out=os.pipe2(os.O_CLOEXEC)
    try:
        err=tempfile.TemporaryFile(dir=base);handles.append(err)
        mapping={**bindings,1:out[1],2:err.fileno()}
        if pipe_input:mapping[0]=inp[0]
        for dest,src in mapping.items():fds.append((dest,fcntl.fcntl(src,fcntl.F_DUPFD_CLOEXEC,20)))
        pid=os.fork()
        if pid==0:
            try:
                for dest,src in fds:os.dup2(src,dest,inheritable=True)
                if inject:fault(*inject)
                if site:site_fault(*site)
                os.execve(D,[str(D),*args],{})
            except BaseException:os._exit(125)
        os.close(out[1]);out=(out[0],)
        if pipe_input:os.close(inp[0]);inp=(inp[1],)
        return pid,out[0],err,inp
    except BaseException:
        for f in handles:f.close()
        for fd in (*out,*inp):os.close(fd)
        raise
    finally:
        for _,fd in fds:os.close(fd)
def collect(job,limit=24):
    pid,fd,err,inp=job
    try:
        end=time.monotonic()+limit
        while True:
            got,s=os.waitpid(pid,os.WNOHANG)
            if got:break
            if time.monotonic()>=end:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0);raise TimeoutError("dispatcher watchdog")
            time.sleep(.002)
        b=os.read(fd,65537);need(not os.read(fd,1),"overflow")
        err.seek(0);need(not err.read(65537),"stderr")
        return os.waitstatus_to_exitcode(s),b
    finally:
        os.close(fd);err.close()
        for f in inp:os.close(f)
def run(base,rfd,dfd,args,raw=b"",inject=None,source=None,site=None):
    ds=[]
    with tempfile.TemporaryFile(dir=base) as f:
        f.write(raw);f.seek(0)
        try:
            if args and args[0]=="guard":
                ds=ci.dirs(base);bindings={0:f.fileno(),**{i+3:x for i,x in enumerate(ds)},6:dfd,7:rfd}
            else:
                if source is not None:ds=[os.open(source,os.O_RDONLY|os.O_NOFOLLOW)]
                bindings={0:ds[0] if ds else f.fileno(),3:dfd,7:rfd}
            return collect(start(base,args,bindings,inject=inject,site=site))
        finally:
            for x in ds:os.close(x)
def guard_job(base,rfd,dfd,mode="build-v2"):
    ds=ci.dirs(base)
    try:return start(base,["guard",mode],{**{i+3:x for i,x in enumerate(ds)},6:dfd,7:rfd},pipe_input=True)
    finally:
        for x in ds:os.close(x)
def mark(d,pid,rfd):
    b=(d/INTENT).read_bytes();st=(d/INTENT).stat();di=os.fstat(rfd)
    need(len(b)==128 and b[:8]==b"PZRELINT" and struct.unpack_from("<IIIIIIQQ",b,8)==(1,128,0,0,pid,os.geteuid(),di.st_dev,di.st_ino) and b[56:88].hex()==sha(G.read_bytes()) and b[88:104]!=bytes(16) and b[104:]==bytes(24) and st.st_mode==0o100600 and st.st_nlink==1,"release marker")
    return b,st.st_ino
def main(base,out):
    lib=ctypes.CDLL(None,use_errno=True);need(lib.prctl(36,1,0,0,0)==0,"harness subreaper")
    req,lit=large_request(base);rows=[]
    def row(n,**kw):rows.append(dict(case=n,**kw))
    with tempfile.TemporaryDirectory(dir=base) as t:
        root=Path(t);fds=[]
        def folder(n):
            d=root/n;d.mkdir(mode=0o700);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);fds.append(fd);return d,fd
        def mgr(rfd,cmd,ack=None,**kw):return invoke(base,M,[cmd,*([ack] if ack else [])],{3:rfd},**kw)
        def release(n,active=True):
            r,fd=folder(n);need(mgr(fd,"install")==0,"install")
            if active:need(mgr(fd,"activate",ACK)==0,"activate")
            return r,fd
        def qrel(r,source=None,ack=ACK):return recovery(base,Q,["intent",ack],r,source or r/INTENT)
        def expect(n,rfd,dfd,args,c,**kw):
            got,b=run(base,rfd,dfd,args,**kw);need(got==c and not b,n+" "+str(got));row(n,exit=got)
        def guarded(n,r,rfd,m,raw=b"",code=0):
            d,fd=folder(n);c,b=run(base,rfd,fd,["guard",m],raw)
            need(c==code and not b and not (r/INTENT).exists() and not ci.busy(rfd),n+" "+str(c))
            p=ci.verify(d/FINAL,m,code);row(n,exit=c,verified=True,payload_sha256=sha(p));return d,fd,p
        try:
            r,rfd=release("primary",False);d,dfd=folder("empty")
            expect("disabled_refusal",rfd,dfd,["guard","build-v2"],61,raw=req)
            need(mgr(rfd,"activate",ACK)==0,"activate")
            for n,args in (("unknown",["unknown"]),("guard_extra",["guard","build-v2","extra"]),("guard_bad",["guard","wrong"]),("confirm_bad_exit",["confirm","build-v2","9","owner-quiescent"]),("quarantine_bad_ack",["quarantine","intent","owner-quiescent"]),("state_wrong_ack",["state","reconcile","owner-quiescent"]),("no_selector",[])):
                expect(n,rfd,dfd,args,60)
            expect("parent_alias",rfd,rfd,["state","snapshot"],60)
            afd=os.open(r/"candidate.active",os.O_RDONLY|os.O_DIRECTORY)
            try:expect("active_alias",rfd,afd,["state","snapshot"],60)
            finally:os.close(afd)
            fcntl.flock(rfd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:expect("shared_ofd_busy",rfd,dfd,["guard","build-v2"],64,raw=req)
            finally:fcntl.flock(rfd,fcntl.LOCK_UN)
            expect("lease_fault",rfd,dfd,["guard","build-v2"],65,raw=req,inject=(73,8))
            expect("seal_fault",rfd,dfd,["guard","build-v2"],63,raw=req,inject=(72,10))
            _,_,auth=guarded("initial_authority",r,rfd,"authority-snapshot")
            d,dfd,image=guarded("initial_build",r,rfd,"build-v2",req);need(len(image)==1048576 and image[288:]==lit,"exact image")
            _,_,report=guarded("initial_inspect",r,rfd,"inspect",image)
            expect("installed_confirm",rfd,dfd,["confirm","build-v2","0","owner-quiescent"],0,source=d/FINAL)
            expect("unknown_exit_confirm",rfd,dfd,["confirm","build-v2","unknown-exit","owner-quiescent"],8,source=d/FINAL)
            for name,args,action in (("installed_snapshot",["state","snapshot"],0),("installed_reconcile",["state","reconcile",ACK],1)):
                c,b=run(base,rfd,dfd,args);need(c==0 and len(b)==624 and b[:8]==b"PZRECST1" and struct.unpack_from("<IIII",b,16)==(action,1,8,0) and not (r/INTENT).exists(),name)
                ds=d.stat();fs=(d/FINAL).stat()
                expected=b"PZRECST1"+struct.pack("<IIIIIIQQII",1,624,action,1,8,0,ds.st_dev,ds.st_ino,os.geteuid(),7)+bytes(8)+bytes(240)+struct.pack("<IIQQQIIQqqqq",1,fs.st_mode,fs.st_dev,fs.st_ino,fs.st_nlink,fs.st_uid,fs.st_gid,fs.st_size,*divmod(fs.st_mtime_ns,10**9),*divmod(fs.st_ctime_ns,10**9))+bytes(240)
                need(b==expected,"exact report metadata")
                row(name,exit=0,report_exact=True)
            for n,m in (("as","lab-as2m"),("fsize","lab-fsize512k"),("nofile","lab-nofile128")):
                _,_,p=guarded("negative_"+n,r,rfd,m,req,10);need(not p,"negative")
            dd,df=folder("timeout");c,b=collect(guard_job(base,rfd,df,"lab-timeout"))
            need(c==11 and not b and not ci.verify(dd/FINAL,"lab-timeout",11) and not (r/INTENT).exists() and not ci.busy(rfd),"timeout")
            row("negative_timeout",exit=11,verified=True,payload_sha256=sha(b""))
            # True data marker failure while outer dispatcher completes and retires release marker.
            dd,df=folder("data_fault");c,b=run(base,rfd,df,["guard","build-v2"],req,inject=(74,6))
            need(c==55 and not b and (dd/DATAINT).exists() and not (r/INTENT).exists(),"data marker failure")
            expect("data_intent_quarantine",rfd,df,["quarantine","intent",ACK],0,source=dd/DATAINT)
            need(run(base,rfd,df,["guard","build-v2"],req)==(0,b"") and ci.verify(dd/FINAL,"build-v2",0)==image,"data retry")
            row("data_recovery_exact",verified=True)
            # Installed entire tree refusal even if unselected member changed.
            for n,mut in (("mixed_unselected",lambda p:((p/"dbes-recovery-state").chmod(0o700),(p/"dbes-recovery-state").write_bytes(b"other"),(p/"dbes-recovery-state").chmod(0o500))),("extra",lambda p:file(p/"extra",b"x")),("symlink",lambda p:((p/"dbes-marked-receipt-confirm").unlink(),(p/"dbes-marked-receipt-confirm").symlink_to(ROOT/"r28cj/dbes-marked-receipt-confirm")))):
                rr,rf=release("tamper_"+n);mut(rr/"candidate.active")
                expect("tree_"+n,rf,df,["guard","build-v2"],62,raw=req);need(not (rr/INTENT).exists(),"prelaunch marker")
            rr,rf=release("collision");(rr/"candidate.disabled").mkdir()
            expect("mixed_state",rf,df,["guard","build-v2"],61,raw=req)
            for name,kind in (("empty_marker","empty"),("symlink_marker","symlink"),("directory_marker","directory")):
                rr,rf=release(name)
                if kind=="empty":file(rr/INTENT,b"")
                elif kind=="symlink":(rr/INTENT).symlink_to("missing")
                else:(rr/INTENT).mkdir()
                expect(name,rf,df,["guard","build-v2"],66,raw=req);need(mgr(rf,"rollback",ACK)==54 and mgr(rf,"verify-active")==54,"manager marker refusal")
            # Sync fault only release parent FD7 before child; preserve release intent.
            rr,rf=release("release_sync");dd,df=folder("release_sync_data")
            c,b=run(base,rf,df,["guard","build-v2"],req,inject=(74,7));need(c==67 and not b and (rr/INTENT).stat().st_size==128 and not (dd/CAP).exists(),"release prelaunch")
            need(mgr(rf,"rollback",ACK)==54 and run(base,rf,df,["guard","build-v2"],req)==(66,b"") and qrel(rr)==0 and mgr(rf,"rollback",ACK)==0,"release sync recovery")
            row("release_sync_fault",exit=67,blocked=True,owner_quarantine=True)
            for name,inj in (("release_file_sync",(74,11)),("release_unlink_fault",(263,7))):
                rr,rf=release(name);dd,df=folder(name+"_data")
                c,b=run(base,rf,df,["guard","build-v2"],req,inject=inj)
                need(c==67 and not b and (rr/INTENT).stat().st_size==128 and mgr(rf,"rollback",ACK)==54 and run(base,rf,df,["state","snapshot"])==(66,b""),name+" "+str(c))
                if name=="release_unlink_fault":need(ci.verify(dd/FINAL,"build-v2",0)==image,"committed before failed marker unlink")
                else:need(not (dd/FINAL).exists() and not (dd/CAP).exists(),"prelaunch")
                need(qrel(rr)==0 and mgr(rf,"rollback",ACK)==0,"owner recovery")
                row(name,exit=67,blocked=True,owner_quarantine=True)
            rr,rf=release("release_postunlink");dd,df=folder("release_postunlink_data")
            binary=D.read_bytes();sig=bytes.fromhex("bf07000000b84a0000000f05");ips=[0x400000+i+len(sig) for i in range(len(binary)) if binary.startswith(sig,i)]
            need(len(ips)==2,"release sync sites")
            c,b=run(base,rf,df,["guard","build-v2"],req,site=(74,7,ips[1],5))
            need(c==68 and not b and not (rr/INTENT).exists() and ci.verify(dd/FINAL,"build-v2",0)==image and mgr(rf,"resync-active",ACK)==0,"postunlink "+str(c))
            need(run(base,rf,df,["confirm","build-v2","unknown-exit","owner-quiescent"],source=dd/FINAL)==(8,b"") and mgr(rf,"rollback",ACK)==0,"unknown exit")
            row("release_postunlink",exit=68,site_injected=True,final_preserved=True,unknown_confirm=8,owner_resync=True)
            rr,rf=release("owner_refusals");file(rr/INTENT,b"partial");file(rr/"other",b"partial");file(rr/(INTENT+".quarantine"),b"old")
            need(qrel(rr,ack="owner-quiescent")==1 and qrel(rr,rr/"other")==2 and qrel(rr)==3 and (rr/INTENT).read_bytes()==b"partial" and (rr/(INTENT+".quarantine")).read_bytes()==b"old","owner refusal")
            row("release_quarantine_refusals",wrong_ack=1,wrong_inode=2,collision=3,preserved=True)
            # Actual live dispatched sealed guardian and nested CF chain.
            for loss in (False,True):
                name="dispatcher_loss" if loss else "live_runtime";rr,rf=release(name);dd,df=folder(name+"_data");job=guard_job(base,rf,df);pid=job[0];pids=[]
                try:
                    g=ci.poll(lambda:ci.child_of(pid,"memfd:pz-active-release-tool"),3);pids.append(g);ci.exact_memfd(g,G)
                    w=ci.poll(lambda:ci.child_of(g,"memfd:pz-guardian-frozen-writer"),2);pids.append(w)
                    sup=ci.poll(lambda:ci.child_of(w,"memfd:pz-integrated-supervisor"),2);pids.append(sup)
                    delegate=ci.poll(lambda:ci.child_of(sup,"memfd:pz-control-sealed-tool"),2);pids.append(delegate)
                    before,ino=mark(rr,pid,rf)
                    need(ci.busy(rf) and mgr(rf,"rollback",ACK)==40 and mgr(rf,"activate",ACK)==40 and qrel(rr)==40 and run(base,rf,df,["state","snapshot"])==(64,b""),"runtime lease exclusion")
                    if loss:
                        os.kill(pid,signal.SIGKILL);c,b=collect(job);need(c==-9 and not b,"dispatcher kill")
                        end=time.monotonic()+5
                        while time.monotonic()<end:
                            try:
                                got,_=os.waitpid(-1,os.WNOHANG)
                                if not got:time.sleep(.005)
                            except ChildProcessError:break
                        need(all(not Path("/proc",str(x)).exists() for x in pids) and not ci.busy(rf) and (rr/INTENT).read_bytes()==before and (rr/INTENT).stat().st_ino==ino,"persistent release marker")
                        need(mgr(rf,"rollback",ACK)==54 and run(base,rf,df,["guard","build-v2"],req)==(66,b""),"postloss block")
                        need(qrel(rr)==0 and (rr/(INTENT+".quarantine")).read_bytes()==before and (rr/(INTENT+".quarantine")).stat().st_ino==ino,"exact release quarantine")
                        need((dd/DATAINT).exists() and run(base,rf,df,["quarantine","intent",ACK],source=dd/DATAINT)==(0,b""),"data owner quarantine")
                    else:
                        # Real inner root SIGKILL; outer dispatcher stays through guardian drain.
                        os.kill(w,signal.SIGKILL);c,b=collect(job)
                        need(c==50 and not b and all(not Path("/proc",str(x)).exists() for x in pids) and not ci.busy(rf) and not (rr/INTENT).exists(),"normal dispatcher drain")
                    need((dd/CAP).exists() and run(base,rf,df,["quarantine","capture","owner-quiescent"],source=dd/CAP)==(0,b""),"capture recovery")
                    need(mgr(rf,"rollback",ACK)==0 and run(base,rf,df,["guard","build-v2"],req)==(61,b"") and mgr(rf,"activate",ACK)==0 and run(base,rf,df,["guard","build-v2"],req)==(0,b"") and ci.verify(dd/FINAL,"build-v2",0)==image,"rollback/retry")
                    row(name,exit=-9 if loss else 50,verified_sealed_installed=True,live_transition_blocked=True,descendants_gone=True,release_marker_retained=loss,exact_retry=True)
                finally:
                    for p in [pid,*pids]:
                        if ci.parent_of(p)==os.getpid():
                            try:os.kill(p,signal.SIGKILL);os.waitpid(p,0)
                            except (OSError,ChildProcessError):pass
            _,_,a=guarded("final_authority",r,rfd,"authority-snapshot");need(a==auth,"authority drift")
        finally:
            for f in fds:os.close(f)
    out.write_text(json.dumps(dict(schema="PZDBES-ACTIVE-DISPATCH-LAB-1",artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in (D,M,Q)},cases=rows,authority_unchanged=True,production="NOT_ACCEPTED",gate_promoted=False),sort_keys=True,indent=2)+"\n")
    print(len(rows),"actual release-dispatch groups")
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
