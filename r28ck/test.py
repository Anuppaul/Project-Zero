"""Isolated evidence; external site-specific seccomp faults, no native runtime changes."""
import ctypes,errno,fcntl,hashlib,importlib.util,json,os,signal,stat,struct,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28ck"
spec=importlib.util.spec_from_file_location("prior_ci",ROOT/"r28ci/test.py");ci=importlib.util.module_from_spec(spec);spec.loader.exec_module(ci)
from test import invoke,large_request,recovery,file,fault
from layout import NAMES,SIZE
G=ROOT/"r28cj/dbes-marked-lifecycle-guardian";Q=ROOT/"r28cj/dbes-marked-receipt-quarantine";C=ROOT/"r28cj/dbes-marked-receipt-confirm";R=HERE/"dbes-recovery-state"
M,CAP,STAGE,FINAL,*ARCH=NAMES
need=ci.need;sha=ci.sha
def wait(pid,end):
    while time.monotonic()<end:
        got,s=os.waitpid(pid,os.WNOHANG)
        if got:return s
        time.sleep(.001)
    raise TimeoutError("external watchdog")
def site_fault(n,fd,ip,err):
    # Seccomp_data.instruction_pointer is the post-syscall RIP on x86-64.
    class Filter(ctypes.Structure):_fields_=[("code",ctypes.c_ushort),("jt",ctypes.c_ubyte),("jf",ctypes.c_ubyte),("k",ctypes.c_uint)]
    class Prog(ctypes.Structure):_fields_=[("len",ctypes.c_ushort),("filter",ctypes.POINTER(Filter))]
    a=(Filter*10)(Filter(0x20,0,0,0),Filter(0x15,0,7,n),Filter(0x20,0,0,16),Filter(0x15,0,5,fd),Filter(0x20,0,0,8),Filter(0x15,0,3,ip&0xffffffff),Filter(0x20,0,0,12),Filter(0x15,0,1,ip>>32),Filter(0x06,0,0,0x50000|err),Filter(0x06,0,0,0x7fff0000))
    p=Prog(len(a),a);lib=ctypes.CDLL(None,use_errno=True)
    if lib.prctl(38,1,0,0,0)!=0 or lib.prctl(22,2,ctypes.byref(p),0,0)!=0:os._exit(125)
def sites(p,pat):
    b=p.read_bytes();sig=bytes.fromhex(pat)
    return [0x400000+i+len(sig) for i in range(len(b)) if b.startswith(sig,i)]
def execute(base,exe,args,bindings,*,inject=None,site=None,pipe=True):
    fds=[];pid=None
    with tempfile.TemporaryFile(dir=base) as out,tempfile.TemporaryFile(dir=base) as err:
        pair=os.pipe2(os.O_CLOEXEC) if pipe else ()
        try:
            for dest,src in {**bindings,1:pair[1] if pipe else out.fileno(),2:err.fileno()}.items():fds.append((dest,fcntl.fcntl(src,fcntl.F_DUPFD_CLOEXEC,20)))
            pid=os.fork()
            if pid==0:
                try:
                    for dest,src in fds:os.dup2(src,dest,inheritable=True)
                    if inject:fault(*inject)
                    if site:site_fault(*site)
                    os.execve(exe,[str(exe),*args],{})
                except BaseException:os._exit(125)
            for _,fd in fds:os.close(fd)
            fds=[]
            if pipe:os.close(pair[1]);pair=(pair[0],)
            code=os.waitstatus_to_exitcode(wait(pid,time.monotonic()+24))
            pid=None;err.seek(0);need(not err.read(65537),"stderr")
            if pipe:
                data=os.read(pair[0],65537);need(not os.read(pair[0],1),"oversize pipe")
            else:out.seek(0);data=out.read(65537)
            return code,data
        finally:
            if pid is not None:
                try:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
                except (OSError,ChildProcessError):pass
            for _,fd in fds:os.close(fd)
            for fd in pair:os.close(fd)
def report(data,d,action,cls,present,suspect):
    need(len(data)==SIZE and data[:8]==b"PZRECST1","header")
    st=d.stat();need(struct.unpack_from("<IIIIIIQQII",data,8)==(1,SIZE,action,cls,present,suspect,st.st_dev,st.st_ino,os.geteuid(),7) and data[56:64]==bytes(8),"header fields")
    for i,n in enumerate(NAMES):
        b=data[64+80*i:64+80*(i+1)]
        try:s=(d/n).lstat()
        except FileNotFoundError:need(b==bytes(80) and not present&(1<<i),"absence");continue
        need(present&(1<<i),"presence")
        want=(2 if suspect&(1<<i) else 1,s.st_mode,s.st_dev,s.st_ino,s.st_nlink,s.st_uid,s.st_gid,s.st_size,*divmod(s.st_mtime_ns,10**9),*divmod(s.st_ctime_ns,10**9))
        need(struct.unpack("<IIQQQIIQqqqq",b)==want,"metadata "+n)
def main(base,out):
    req,lit=large_request(base);rows=[]
    def row(n,**kw):rows.append(dict(case=n,**kw))
    with tempfile.TemporaryDirectory(dir=base) as t:
        root=Path(t);fds=[]
        def folder(n):
            d=root/n;d.mkdir(mode=0o700);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);fds.append(fd);return d,fd
        def snap(d,fd,name,cls,present,suspect=0,action=0):
            args=["snapshot"] if not action else ["reconcile","owner-verified-quiescent"]
            c,b=execute(base,R,args,{3:fd});need(c==0,name+" "+str(c));report(b,d,action,cls,present,suspect)
            row(name,exit=c,action=action,classification=cls,present=present,suspect=suspect)
        def error(n,fd,expected,args=("snapshot",),**kw):
            c,b=execute(base,R,list(args),{3:fd},**kw);need(c==expected and not b,n+" "+str(c));row(n,exit=c,no_report=True)
        def guard(fd,m="build-v2",raw=req):return ci.run(base,G,fd,m,raw)
        try:
            d,fd=folder("empty");snap(d,fd,"empty",0,0);snap(d,fd,"empty_sync",0,0,action=1)
            for name,args in (("wrong_ack",("reconcile","owner-quiescent")),("missing_ack",("reconcile",)),("extra",("snapshot","extra")),("wrong_selector",("unknown",))):error(name,fd,1,args)
            error("regular_stdout",fd,1,pipe=False)
            bad=os.open(d,os.O_PATH|os.O_DIRECTORY)
            try:error("opath",bad,1)
            finally:os.close(bad)
            d.chmod(0o755);error("wrong_mode",fd,1);d.chmod(0o700)
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:error("shared_ofd_busy",fd,40)
            finally:fcntl.flock(fd,fcntl.LOCK_UN)
            error("flock_fault",fd,41,inject=(73,4));error("lookup_fault",fd,43,inject=(262,3))
            error("sync_fault",fd,44,("reconcile","owner-verified-quiescent"),inject=(74,3))
            for name,setup,cls,present,suspect in (
                ("intent",lambda d:file(d/M,b"x"*128),3,1,0),
                ("partial_intent",lambda d:file(d/M,b"x"),4,1,1),
                ("symlink",lambda d:(d/M).symlink_to("missing"),4,1,1),
                ("directory",lambda d:(d/STAGE).mkdir(),4,4,4),
                ("hardlink",lambda d:(file(d/CAP,b"x"),os.link(d/CAP,d/"other")),4,2,2),
                ("wrong_file_mode",lambda d:(file(d/CAP,b"x"),(d/CAP).chmod(0o644)),4,2,2),
                ("oversize",lambda d:file(d/STAGE,b"x"*1048737),4,4,4),
                ("short_final",lambda d:file(d/FINAL,b"x"),4,8,8),
                ("capture_stage",lambda d:(file(d/CAP,b"x"),file(d/STAGE,b"x")),2,6,0),
                ("archives_only",lambda d:[file(d/n,b"x") for n in ARCH],0,112,0),
            ):
                d,fd=folder(name);setup(d);snap(d,fd,name,cls,present,suspect)
            d,fd=folder("second_sample");file(d/CAP,b"before")
            ips=sites(R,"41ba00010000b8060100000f05");need(len(ips)==14,"lookup site inventory")
            c,b=execute(base,R,["snapshot"],{3:fd},site=(262,3,ips[8],errno.ENOENT))
            need(c==45 and not b and (d/CAP).read_bytes()==b"before","injected second sample disagreement "+str(c))
            row("second_sample_disagreement",exit=45,no_report=True,site_injected=True)
            # Actual ordinary marked publication and owned confirmation.
            a,afd=folder("authority");need(guard(afd,"authority-snapshot",b"")==0,"authority");auth=ci.verify(a/FINAL,"authority-snapshot",0)
            d,fd=folder("build");need(guard(fd)==0,"actual build");image=ci.verify(d/FINAL,"build-v2",0);need(len(image)==1048576 and image[288:]==lit,"image")
            snap(d,fd,"actual_final",1,8,action=1)
            need(recovery(base,C,["build-v2","0","owner-quiescent"],d,d/FINAL)==0,"known confirmation")
            file(d/CAP,b"stale");snap(d,fd,"mixed_final_capture",2,10,action=1)
            need(recovery(base,Q,["capture","owner-quiescent"],d,d/CAP)==0,"capture quarantine");snap(d,fd,"final_with_archive",1,40)
            d,fd=folder("live");job=ci.start(base,G,fd,"build-v2");g=job[0]
            try:
                w=ci.poll(lambda:ci.child_of(g,"memfd:pz-guardian-frozen-writer"),2)
                sup=ci.poll(lambda:ci.child_of(w,"memfd:pz-integrated-supervisor"),2)
                delegate=ci.poll(lambda:ci.child_of(sup,"memfd:pz-control-sealed-tool"),2)
                need((d/M).is_file() and ci.lease_seen(g,fd),"live marked guardian")
                error("actual_live_lease",fd,40,("reconcile","owner-verified-quiescent"))
                os.kill(w,signal.SIGKILL);code=ci.collect(job)
                need(code==50 and all(not Path("/proc",str(x)).exists() for x in (w,sup,delegate)) and not (d/M).exists() and (d/CAP).is_file(),"root crash drain")
            except BaseException:
                try:os.kill(g,signal.SIGKILL);os.waitpid(g,0)
                except (OSError,ChildProcessError):pass
                raise
            snap(d,fd,"actual_root_crash_inventory",2,2,action=1)
            need(recovery(base,Q,["capture","owner-quiescent"],d,d/CAP)==0 and guard(fd)==0 and ci.verify(d/FINAL,"build-v2",0)==image,"root crash retry")
            row("actual_root_crash_retry",root_exit=50,retry_exact=True)
            # Actual CJ exit56: fault ONLY the second guardian fsync(FD6)
            # instruction address, not the first or embedded child syscalls.
            d,fd=folder("postunlink");ips=sites(G,"bf06000000b84a0000000f05")
            need(sha(G.read_bytes())=="f49d9346130b8988ddf9b28e4a53e346088bc95cddbba31c33e14c1394b8be49" and ips[:2]==[0x4009c6,0x400b96],"frozen guard site pins")
            ds=ci.dirs(base)
            try:
                with tempfile.TemporaryFile(dir=base) as f:
                    f.write(req);f.seek(0);c,b=execute(base,G,["build-v2"],{0:f.fileno(),**{i+3:x for i,x in enumerate(ds)},6:fd},site=(74,6,ips[1],errno.EIO))
            finally:
                for x in ds:os.close(x)
            need(c==56 and not (d/M).exists() and not b and not ci.busy(fd) and ci.verify(d/FINAL,"build-v2",0)==image,"actual exit56 "+str(c))
            before=(d/FINAL).read_bytes();snap(d,fd,"postunlink_reconciled",1,8,action=1)
            need(recovery(base,C,["build-v2","unknown-exit","owner-quiescent"],d,d/FINAL)==8 and guard(fd)==24 and (d/FINAL).read_bytes()==before,"postunlink outcome")
            row("actual_postunlink_fault",exit=56,site_injected=True,site_rip=ips[1],unknown_confirm=8,retry_collision=24,final_preserved=True)
            # Actual CJ prelaunch marker sync failure: reporter never retires marker.
            d,fd=folder("prelaunch");need(ci.run(base,G,fd,"build-v2",req,inject=(74,6))==55,"prelaunch");m=(d/M).read_bytes();snap(d,fd,"actual_stale_intent",3,1,action=1)
            need((d/M).read_bytes()==m and guard(fd)==54,"marker not cleared")
            need(recovery(base,Q,["intent","owner-verified-quiescent"],d,d/M)==0,"intent quarantine");snap(d,fd,"actual_intent_archive",0,16,action=1)
            need(guard(fd)==0 and ci.verify(d/FINAL,"build-v2",0)==image,"retry");snap(d,fd,"actual_recovered_final",1,24)
            a,afd=folder("authority_end");need(guard(afd,"authority-snapshot",b"")==0 and ci.verify(a/FINAL,"authority-snapshot",0)==auth,"authority drift")
            row("authority_unchanged",verified=True)
        finally:
            for fd in fds:os.close(fd)
    out.write_text(json.dumps(dict(schema="PZDBES-RECOVERY-STATE-LAB-1",artifact=dict(bytes=R.stat().st_size,sha256=sha(R.read_bytes())),cases=rows,production="NOT_ACCEPTED",gate_promoted=False),sort_keys=True,indent=2)+"\n")
    print(len(rows),"actual recovery-state groups")
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
