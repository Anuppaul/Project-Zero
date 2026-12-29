"""Native authenticated lifecycle and isolated race/corruption probes."""
import hashlib,importlib.util,json,os,signal,stat,struct,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
HERE=ROOT/"r29n"
sys.path.insert(0,str(ROOT/"r29m"))
from manifest import RELEASE,MANIFEST
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
M=load(ROOT/"r29m/test.py","frozen_m")
F,E,O=M.F,M.L.E,M.L.O
require=M.require
B=HERE/"dbes-auth-run"
def main():
    M.B=B
    inherited=M.main()
    require(inherited==json.loads((ROOT/"r29m/observation.json").read_text()),"offline regression drift")
    rows=[]
    def ok(n):rows.append(n);print("PASS authenticated execution",n,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29n-",dir=ROOT) as td:
        base=Path(td);iso=base/"isolated";iso.mkdir(mode=0o700)
        gate=iso/B.name;gate.write_bytes(B.read_bytes());gate.chmod(0o500)
        artifact=iso/"candidate";original=RELEASE.read_bytes();artifact.write_bytes(original)
        mf=iso/"manifest";valid=(ROOT/"r29m/release.manifest").read_bytes();mf.write_bytes(valid)
        c,m,a=(base/x for x in ("control","managed","anchor"))
        for d in (c,m,a):d.mkdir(mode=0o700)
        def newroot(name):d=base/name;d.mkdir(mode=0o700);return d
        def run(args,raw=b"",code=0,dirs=(m,),inj=None,env=None,extra=False,replace=False,offset=False,opath=False,exe=gate):
            fds=[]
            try:
                fds=[os.open(artifact,os.O_RDONLY|os.O_NOFOLLOW),os.open(mf,os.O_RDONLY|os.O_NOFOLLOW)]
                if offset:
                    for fd in fds:os.lseek(fd,17,os.SEEK_SET)
                for i,d in enumerate(dirs):fds.append(os.open(d,(os.O_PATH if i==0 and opath else os.O_RDONLY)|os.O_NOFOLLOW|os.O_DIRECTORY))
                if extra:fds.append(os.open("/dev/null",os.O_RDONLY))
                require(fds==list(range(3,3+len(fds))),"caller ABI")
                if replace:
                    artifact.rename(iso/"original-open");artifact.write_bytes(b"not executable")
                p=subprocess.run([str(exe),*args],input=raw,pass_fds=tuple(fds),cwd=iso,
                    capture_output=True,env={} if env is None else env,timeout=45,
                    preexec_fn=(lambda:F.fault(*inj)) if inj else None)
                require(p.returncode==code and not p.stderr,f"{args}/{inj}: {p.returncode} {p.stderr!r}")
                if code:require(not p.stdout,"refusal acknowledged")
                if offset:require(all(os.lseek(fd,0,os.SEEK_CUR)==17 for fd in fds[:2]),"offset changed")
                return p.stdout
            finally:
                for fd in reversed(fds):os.close(fd)
                if replace:
                    require(artifact.read_bytes()==b"not executable","replacement path was modified")
                    artifact.unlink();(iso/"original-open").rename(artifact)
        def release(i,cmd,raw=b"",**kw):return run(["run","rc"+str(i),cmd],raw,**kw)
        def boot(cmd,*args,**kw):return run(["run","bootstrap",cmd,*args],dirs=(c,),**kw)
        def launch(cmd,raw=b"",**kw):return run(["run","bootstrap","launch",cmd],raw,dirs=(c,m,a),**kw)
        def inv(d):
            return sorted((str(p.relative_to(d)),p.lstat().st_ino,p.lstat().st_mode,p.lstat().st_size,p.lstat().st_mtime_ns,
                           hashlib.sha256(p.read_bytes()).hexdigest() if stat.S_ISREG(p.lstat().st_mode) else "")
                          for p in d.rglob("*"))
        def refuse(name,args,code=1,**kw):
            before=tuple(inv(d) for d in (c,m,a))
            run(args,code=code,**kw)
            require(tuple(inv(d) for d in (c,m,a))==before,"refusal mutated authority")
            ok(name)
        for args in (["run"],["run","rc3","stage"],["run","rc1","wrong"],["run","rc1","stage","extra"],
                     ["run","bootstrap","launch"],["run","bootstrap","install","extra"],
                     ["run","bootstrap","resync","wrong"]):
            refuse("exact authenticated selector "+repr(args),args)
        refuse("missing managed directory FD5",["run","rc1","stage"],dirs=())
        refuse("O_PATH managed authority",["run","rc1","stage"],opath=True)
        refuse("missing launch authority FD7",["run","bootstrap","launch","snapshot"],dirs=(c,m))
        refuse("control/managed/anchor aliases refused",["run","bootstrap","launch","snapshot"],dirs=(c,c,a))
        for label,inj,code in (("manifest pread",(17,4),1),("release pread",(17,3),1),
                               ("checker memfd",(319,None),4),("checker seal",(72,6),4),
                               ("checker exec",(322,6),4),("candidate relocation",(292,6),4),
                               ("candidate write",(1,10),4),("candidate chmod",(91,10),4),
                               ("candidate seal",(72,10),4),("sealed candidate pread",(17,10),1),
                               ("authority remap",(292,5),4),("sealed candidate exec",(322,10),4)):
            refuse(label+" EIO fails closed",["run","rc1","stage"],code,inj=inj)
        artifact.write_bytes(original[:-1]+bytes([original[-1]^1]))
        refuse("tampered artifact cannot stage",["run","rc1","stage"])
        artifact.write_bytes(original)
        mf.write_bytes(valid[:-1]+bytes([valid[-1]^1]))
        refuse("tampered manifest cannot stage",["run","rc1","stage"])
        mf.write_bytes(valid)
        # Exact original FD remains valid after pathname replacement, whereas
        # opening the replacement itself before authentication refuses.
        require(release(1,"inspect",replace=True,offset=True)==b"EMPTY\n","FD-not-path")
        ok("production gate executes from valid original descriptor after pathname replacement")
        artifact.write_bytes(b"replacement")
        refuse("production gate refuses newly opened replacement",["run","rc1","stage"])
        artifact.write_bytes(original)
        require(release(1,"admit",b"untrusted stdin",env={"LD_PRELOAD":"/no/such.so","LD_LIBRARY_PATH":"/invalid"},extra=True)
                ==b"ADMITTED "+E.PIN[1].encode()+b"\n","admit")
        ok("authenticated release clears loader environment and ignores external archive input")
        for i in (1,2):
            tag=f"1.0.0-rc.{i}-lab";s=f".pz-dbes-stage-{tag}";dest=E.DEST[i]
            require(release(i,"stage")==("STAGED "+s+"\n").encode(),"stage")
            b=release(i,"inventory");require(len(b)==104 and struct.unpack_from("<I",b,8)==(1,),"inventory")
            t=b[16:32]
            require(release(i,"retain",t)==b"RETAINED\n" and release(i,"sync-retained")==b"SYNCED\n","retain")
            require(release(i,"restore",t)==b"RESTORED\n","restore")
            require(release(i,"publish")==("PUBLISHED "+dest+"\n").encode() and release(i,"sync-published")==b"SYNCED\n","publish")
            require(struct.pack("<QQ",(m/dest).stat().st_dev,(m/dest).stat().st_ino)==t,"identity")
            ok(f"authenticated RC{i} stage retain restore publish resync exact identity")
        boot("install",code=4,inj=(316,3));ident=(c/".pz-transition.stage").stat().st_ino
        boot("recover-stage","owner-verified-quiescent");boot("verify")
        require((c/"transition.ready").stat().st_ino==ident,"bootstrap recovery")
        ok("authenticated bootstrap interrupted install recovery")
        empty=struct.pack("<8sIIII",b"PZDBSN01",1,736,0,0)+bytes(712)
        require(launch("snapshot",extra=True,env={"LD_AUDIT":"/no/audit.so"})==empty,"empty snapshot")
        ok("authenticated nested manager launch and exact FD remap")
        def ring(g,entries):return O.keyring_record(m,a,g,[(i,s,O.release_public(k)) for i,s,k in entries])
        def anch(seq,kr,st=None):return O.anchor_record(m,a,seq,kr,state=st)
        def slot(i):
            if not i:return bytes(56)
            st=(m/E.DEST[i]).stat()
            return struct.pack("<QQQ",i,st.st_dev,st.st_ino)+bytes.fromhex(E.PIN[i])
        def state(g,cur,prev=0,ident=1,key="A"):
            return O.state_record(m,g,ident,O.release_signer(key),slot(cur),slot(prev))
        def snap(kr,st,an,pending=False):
            flag=1|(2 if st else 0)|(4 if pending else 0)
            require(launch("snapshot")==struct.pack("<8sIIII",b"PZDBSN01",1,736,flag,0)+kr+(st or bytes(216))+an,"snapshot")
            require(O.verify_keyring(kr) and O.verify_anchor(an,kr,st),"oracle records")
            if st:require(O.verify_state(st,kr),"oracle state")
        kr=ring(1,[(1,1,"A")]);an=anch(1,kr)
        require(launch("keyring-bootstrap",kr+an)==kr,"keyring");snap(kr,None,an);ok("authenticated signed keyring")
        st=state(1,1);an2=anch(2,kr,st)
        require(launch("activate",st+an2)==st,"activate");snap(kr,st,an2);ok("authenticated RC1 signed activation")
        st2=state(2,2,1);an3=anch(3,kr,st2)
        require(launch("upgrade",st2+an3)==st2,"upgrade");snap(kr,st2,an3);ok("authenticated RC2 signed upgrade")
        d=m/E.DEST[2]
        require(launch("core-version")==b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n","version")
        require(launch("core-build",(d/"r25g/fixtures/forward.pzir").read_bytes())==
                (d/"r25g/fixtures/streamdigest-v2.elf").read_bytes(),"native build")
        require(launch("core-catalog")==(d/"r25g/manifest.json").read_bytes(),"catalog")
        ok("authenticated actual installed Core version/build/catalog")
        kr2=ring(2,[(1,1,"A"),(2,1,"B")]);an4=anch(4,kr2,st2)
        require(launch("keyring-update-safe",kr2+an4)==kr2,"add");snap(kr2,st2,an4);ok("authenticated safe key update")
        st3=state(3,2,1,2,"B");an5=anch(5,kr2,st3)
        launch("rekey-state",st3+an5,code=1,inj=(316,6));snap(kr2,st3,an5,True)
        require(launch("recover-anchor",an5)==an5,"recover");snap(kr2,st3,an5);ok("authenticated interrupted rekey and recovery")
        kr3=ring(3,[(1,2,"A"),(2,1,"B")]);an6=anch(6,kr3,st3)
        require(launch("keyring-update-safe",kr3+an6)==kr3,"revoke");snap(kr3,st3,an6);ok("authenticated safe revoke")
        st4=state(4,1,0,2,"B");an7=anch(7,kr3,st4)
        require(launch("rollback",st4+an7)==st4,"rollback");snap(kr3,st4,an7);ok("authenticated signed rollback")
        # Trace facilities are not required. Build isolated native probe variants
        # only here, preserving exact released bytes without any hook.
        sys.path.insert(0,str(HERE))
        C=load(HERE/"checker_layout.py","test_n_checker")
        G=load(HERE/"layout.py","test_n_outer")
        require(G.layout()==B.read_bytes() and C.layout()==(HERE/"dbes-auth-run-checker").read_bytes(),"production rebuild")
        def probe(name):
            p=base/name;p.write_bytes(G.layout(C.layout(name),name));p.chmod(0o500);return p
        stop=probe("stop-after-auth");d=newroot("race-authority")
        fds=[os.open(p,os.O_RDONLY) for p in (artifact,mf,d)]
        proc=None
        try:
            proc=subprocess.Popen([str(stop),"run","rc1","stage"],pass_fds=tuple(fds),env={},cwd=iso,
                                   stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            deadline=time.monotonic()+15
            while True:
                pid,status=os.waitpid(proc.pid,os.WUNTRACED|os.WNOHANG)
                if pid:
                    if not os.WIFSTOPPED(status):proc.returncode=os.waitstatus_to_exitcode(status);raise RuntimeError("probe exited")
                    require(os.WSTOPSIG(status)==signal.SIGSTOP,"expected boundary");break
                require(time.monotonic()<deadline,"probe stop bounded");time.sleep(.005)
            # Change same opened source in place after snapshot and signature
            # checks. The probe resumes exactly the common production path.
            artifact.write_bytes(b"replacement after auth");mf.write_bytes(b"replacement manifest")
            os.kill(proc.pid,signal.SIGCONT);out,err=proc.communicate(timeout=45)
            require(proc.returncode==0 and out.startswith(b"STAGED ") and not err,"captured bytes must execute")
            require(artifact.read_bytes()==b"replacement after auth" and mf.read_bytes()==b"replacement manifest","replacement unchanged")
            ok("test-only pause after authentication: overwrite both sources, captured release stages")
        finally:
            if proc is not None and proc.returncode is None:proc.kill();proc.communicate()
            for fd in reversed(fds):os.close(fd)
            artifact.write_bytes(original);mf.write_bytes(valid)
        corrupt=probe("corrupt-before-seal");d=newroot("corrupt-authority")
        require(run(["run","rc1","stage"],code=1,dirs=(d,),exe=corrupt)==b"" and not list(d.iterdir()),"sealed rehash must refuse")
        ok("test-only pre-seal memfd corruption rejected by sealed-image rehash")
        with tempfile.TemporaryDirectory(prefix="pz-r29n-",dir="/dev/shm") as ram:
            d=Path(ram);require(d.stat().st_dev!=m.stat().st_dev,"tmpfs")
            require(release(2,"stage",dirs=(d,)).startswith(b"STAGED ") and release(2,"publish",dirs=(d,)).startswith(b"PUBLISHED "),"tmpfs")
            require(release(2,"sync-published",dirs=(d,))==b"SYNCED\n","tmpfs sync")
            ok("authenticated native tmpfs deployment")
        require(gate.read_bytes()==B.read_bytes() and artifact.read_bytes()==original and mf.read_bytes()==valid,"exact artifacts")
        ok("production gate and inputs retained exact")
    return dict(schema="PZDBES-AUTHENTICATED-EXECUTION-1",status="PASS",scope="public lab; exact authenticated capture and sealed exec; probes test-only",
                inherited_checks=inherited["inherited_checks"]+len(inherited["auth_checks"]),execution_checks=rows)
if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(result,f,indent=2);f.write("\n")
