"""External isolated native installation, transition, rollback and installed execution."""
import fcntl,hashlib,importlib.util,json,os,signal,struct,sys,tempfile,time
from pathlib import Path
from layout import PINS,STATES,ACK
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28cl"
spec=importlib.util.spec_from_file_location("prior_ci",ROOT/"r28ci/test.py");ci=importlib.util.module_from_spec(spec);spec.loader.exec_module(ci)
from test import invoke,large_request,recovery,file
R=HERE/"dbes-marked-release-candidate";S,D,A=STATES
NAMES=[Path(p).name for p,_,_ in PINS]
need=ci.need;sha=ci.sha
def exact(d):
    need(d.stat().st_mode==0o40700 and d.stat().st_uid==os.geteuid(),"directory metadata")
    need(sorted(x.name for x in d.iterdir())==sorted(NAMES),"exact inventory")
    for p,n,digest in PINS:
        f=d/Path(p).name;st=f.lstat()
        need(st.st_mode==0o100500 and st.st_uid==os.geteuid() and st.st_nlink==1 and st.st_size==n and sha(f.read_bytes())==digest and f.read_bytes()==(ROOT/p).read_bytes(),"exact "+f.name)
    return {x.name:(x.stat().st_ino,sha(x.read_bytes())) for x in d.iterdir()}
def snap(base,exe,fd):
    pipe=os.pipe2(os.O_CLOEXEC);f=fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,20)
    try:
        p=os.posix_spawn(str(exe),[str(exe),"snapshot"],{},file_actions=[(os.POSIX_SPAWN_DUP2,f,3),(os.POSIX_SPAWN_DUP2,pipe[1],1)])
        os.close(pipe[1]);pipe=(pipe[0],)
        end=time.monotonic()+10
        while True:
            got,s=os.waitpid(p,os.WNOHANG)
            if got:break
            if time.monotonic()>end:os.kill(p,signal.SIGKILL);os.waitpid(p,0);raise TimeoutError("snapshot")
            time.sleep(.002)
        b=os.read(pipe[0],625);need(os.waitstatus_to_exitcode(s)==0 and len(b)==624 and b[:8]==b"PZRECST1","installed state reporter")
        return struct.unpack_from("<III",b,20)
    finally:
        os.close(f)
        for x in pipe:os.close(x)
def main(base,out):
    req,lit=large_request(base);rows=[]
    def row(n,**kw):rows.append(dict(case=n,**kw))
    with tempfile.TemporaryDirectory(dir=base) as t:
        root=Path(t);fds=[]
        def folder(n):
            d=root/n;d.mkdir(mode=0o700);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);fds.append(fd);return d,fd
        def run(fd,m,ack=None,**kw):return invoke(base,R,[m,*([ack] if ack is not None else [])],{3:fd},**kw)
        def expect(n,fd,m,c,ack=None,**kw):
            got=run(fd,m,ack,**kw);need(got==c,n+" "+str(got));row(n,exit=got)
        def state(d,name):
            need([n for n in STATES if (d/n).exists() or (d/n).is_symlink()]==[name],"state inventory "+str(d))
            return exact(d/name)
        def initialized(name):
            d,fd=folder(name);need(run(fd,"install")==0,"fixture install");state(d,D);return d,fd
        def datafolder(name):
            return folder("data_"+name)
        def guard(d,fd,m="build-v2",raw=req,inject=None):return ci.run(base,d/NAMES[0],fd,m,raw,inject=inject)
        try:
            d,fd=folder("empty")
            for n,m in (("empty_verify","verify-active"),("empty_activate","activate"),("empty_rollback","rollback")):expect(n,fd,m,3,ACK if m in ("activate","rollback") else None)
            expect("unknown_selector",fd,"unknown",1)
            expect("missing_ack",fd,"activate",1)
            expect("wrong_ack",fd,"activate",1,"owner-quiescent")
            expect("extra_arg",fd,"install",1,ACK)
            bad=os.open(d,os.O_PATH|os.O_DIRECTORY)
            try:expect("opath",bad,"install",1)
            finally:os.close(bad)
            d.chmod(0o755);expect("wrong_parent_mode",fd,"install",1);d.chmod(0o700)
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:expect("shared_ofd_busy",fd,"install",40)
            finally:fcntl.flock(fd,fcntl.LOCK_UN)
            expect("flock_fault",fd,"install",41,inject=(73,4));need(not list(d.iterdir()),"preinstall mutation")
            expect("install",fd,"install",0);initial=state(d,D);inode=(d/D).stat().st_ino
            expect("verify_disabled",fd,"verify-disabled",0)
            expect("duplicate_install",fd,"install",2);need(state(d,D)==initial,"duplicate overwrite")
            expect("activate",fd,"activate",0,ACK);need(state(d,A)==initial and (d/A).stat().st_ino==inode,"activate identity")
            expect("verify_active",fd,"verify-active",0)
            expect("duplicate_activate",fd,"activate",2,ACK)
            expect("wrong_state_verify",fd,"verify-disabled",2)
            # Execute the four installed binaries, not source binaries.
            dd,df=datafolder("installed_authority");need(guard(d/A,df,"authority-snapshot",b"")==0,"authority");auth=ci.verify(dd/ci.FINAL,"authority-snapshot",0)
            dd,df=datafolder("installed_build");need(guard(d/A,df)==0,"build");image=ci.verify(dd/ci.FINAL,"build-v2",0);need(len(image)==1048576 and image[288:]==lit,"image")
            need(recovery(base,d/A/NAMES[2],["build-v2","0","owner-quiescent"],dd,dd/ci.FINAL)==0 and snap(base,d/A/NAMES[3],df)==(1,8,0),"installed confirm/state")
            row("installed_build_confirm_state",verified=True,payload_sha256=sha(image))
            dd,df=datafolder("installed_inspect");need(guard(d/A,df,"inspect",image)==0,"inspect");report=ci.verify(dd/ci.FINAL,"inspect",0);need(report[:8]==b"PZINSP01","inspect")
            row("installed_inspect",verified=True,payload_sha256=sha(report))
            dd,df=datafolder("installed_fault");need(guard(d/A,df,inject=(74,6))==55 and snap(base,d/A/NAMES[3],df)==(3,1,0),"installed failure marker")
            mark=(dd/".pz-guardian.intent").read_bytes()
            need(recovery(base,d/A/NAMES[1],["intent",ACK],dd,dd/".pz-guardian.intent")==0 and (dd/".pz-guardian.intent.quarantine").read_bytes()==mark and guard(d/A,df)==0 and ci.verify(dd/ci.FINAL,"build-v2",0)==image,"installed recovery")
            row("installed_quarantine_retry",verified=True,marker_preserved=True,retry_exact=True)
            expect("rollback",fd,"rollback",0,ACK);need(state(d,D)==initial and (d/D).stat().st_ino==inode and not (d/A).exists(),"rollback identity")
            expect("verify_rollback",fd,"verify-disabled",0)
            expect("reactivate",fd,"activate",0,ACK);need(state(d,A)==initial,"reactivate")
            dd,df=datafolder("reactivated_build");need(guard(d/A,df)==0 and ci.verify(dd/ci.FINAL,"build-v2",0)==image,"reactivated")
            dd,df=datafolder("authority_final");need(guard(d/A,df,"authority-snapshot",b"")==0 and ci.verify(dd/ci.FINAL,"authority-snapshot",0)==auth,"authority drift")
            row("reactivated_exact",verified=True,authority_unchanged=True)
            # Actual installed-byte and exact inventory refusal.
            for n,mutate in (
              ("mixed_unmarked",lambda p:(p/NAMES[0]).write_bytes(ci.GUARD.read_bytes())),
              ("same_size_tamper",lambda p:(p/NAMES[0]).write_bytes(b"\x00"+(p/NAMES[0]).read_bytes()[1:])),
              ("extra_file",lambda p:file(p/"extra",b"x")),
              ("missing_file",lambda p:(p/NAMES[1]).unlink()),
              ("symlink_file",lambda p:((p/NAMES[1]).unlink(),(p/NAMES[1]).symlink_to(ROOT/PINS[1][0]))),
              ("hardlink_file",lambda p:os.link(p/NAMES[1],p.parent/"alias")),
              ("wrong_file_mode",lambda p:(p/NAMES[2]).chmod(0o700)),
            ):
                dd,df=initialized(n);p=dd/D
                if n in ("mixed_unmarked","same_size_tamper"):(p/NAMES[0]).chmod(0o700)
                mutate(p)
                if n in ("mixed_unmarked","same_size_tamper"):(p/NAMES[0]).chmod(0o500)
                need(run(df,"verify-disabled")==3 and run(df,"activate",ACK)==3 and p.is_dir() and not (dd/A).exists(),"tamper "+n)
                row(n,verify_exit=3,activate_exit=3,unchanged_state=True)
            dd,df=initialized("tampered_active");need(run(df,"activate",ACK)==0,"active")
            (dd/A/NAMES[3]).chmod(0o700);expect("tampered_rollback",df,"rollback",3,ACK);need((dd/A).exists() and not (dd/D).exists(),"rollback altered")
            for n,target in (("stage_existing",S),("disabled_symlink",D),("active_directory",A)):
                dd,df=folder(n)
                if n=="disabled_symlink":(dd/target).symlink_to("missing")
                else:(dd/target).mkdir()
                expect(n,df,"install",2);need(len(list(dd.iterdir()))==1,"collision mutation")
            # Prepublication failures retain named stage and never expose active/disabled.
            for n,kw,expected in (("file_sync_fault",dict(inject=(74,6)),4),("stage_sync_fault",dict(inject=(74,5)),4),("rename_install_fault",dict(inject=(316,3)),4),("partial_write_signal",dict(fsize=100),-signal.SIGXFSZ)):
                dd,df=folder(n);c=run(df,"install",**kw);need(c==expected and (dd/S).is_dir() and not (dd/D).exists() and not (dd/A).exists(),n+" "+str(c))
                need(run(df,"install")==2 and run(df,"verify-disabled")==2 and run(df,"activate",ACK)==2,"stale stage refusal")
                if n=="partial_write_signal":need((dd/S/NAMES[0]).stat().st_size==100,"actual partial")
                row(n,exit=c,stage_retained=True,subsequent_refusal=True)
            for n,m,src,dst in (("activation_rename_fault","activate",D,A),("rollback_rename_fault","rollback",A,D)):
                dd,df=initialized(n)
                if src==A:need(run(df,"activate",ACK)==0,"activate")
                before=state(dd,src);c=run(df,m,ACK,inject=(316,3));need(c==4 and state(dd,src)==before,"precommit rename "+n)
                row(n,exit=4,source_preserved=True)
            # Parent fsync only after atomic rename, actual committed-name uncertainty.
            for n,m,src,dst in (("install_parent_sync","install",None,D),("activate_parent_sync","activate",D,A),("rollback_parent_sync","rollback",A,D)):
                if src is None:dd,df=folder(n);before=None
                else:
                    dd,df=initialized(n)
                    if src==A:need(run(df,"activate",ACK)==0,"activate")
                    before=state(dd,src)
                c=run(df,m,ACK if src else None,inject=(74,3));need(c==5,n+" "+str(c));after=state(dd,dst);need(before is None or before==after,"identity")
                verify="verify-active" if dst==A else "verify-disabled";resync="resync-active" if dst==A else "resync-disabled"
                need(run(df,verify)==0 and run(df,resync,ACK,inject=(74,3))==4 and run(df,resync,ACK)==0 and state(dd,dst)==after,"resync "+n)
                row(n,exit=5,destination_exact=True,resync_fault=4,resync_success=0)
        finally:
            for fd in fds:os.close(fd)
    b=R.read_bytes();need(b.endswith(b"".join((ROOT/p).read_bytes() for p,_,_ in PINS)),"embedded pins")
    out.write_text(json.dumps(dict(schema="PZDBES-MARKED-RELEASE-LAB-1",artifact=dict(bytes=len(b),sha256=sha(b)),payload=[dict(name=Path(p).name,bytes=n,sha256=d) for p,n,d in PINS],cases=rows,production="NOT_ACCEPTED",gate_promoted=False),indent=2,sort_keys=True)+"\n")
    print(len(rows),"actual native candidate case groups")
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
