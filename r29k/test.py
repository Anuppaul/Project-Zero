"""Actual isolated unified release and native signed lifecycle qualification."""
import fcntl,hashlib,importlib.util,json,os,stat,struct,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
HERE=ROOT/"r29k"
spec=importlib.util.spec_from_file_location("frozen_j",ROOT/"r29j/test.py")
J=importlib.util.module_from_spec(spec);spec.loader.exec_module(J)
I=J.I
F,E,O=I.F,I.E,I.O
require=I.require
B=HERE/"dbes-release"

def main():
    inherited=J.main()
    require(inherited==json.loads((ROOT/"r29j/observation.json").read_text()),"frozen regression drift")
    rows=[]
    def ok(n):rows.append(n);print("PASS unified",n,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29k-",dir=ROOT) as td:
        base=Path(td);iso=base/"isolated";iso.mkdir(mode=0o700)
        exe=iso/B.name;exe.write_bytes(B.read_bytes());exe.chmod(0o500)
        require(sorted(x.name for x in iso.iterdir())==[B.name],"isolated artifact")
        c,m,a=(base/x for x in ("control","managed","anchor"))
        for d in (c,m,a):d.mkdir(mode=0o700)
        def run(args,raw=b"",code=0,inj=None,dirs=(),lock=False,env=None,opath=False,extra=False):
            fds=[]
            try:
                for i,d in enumerate(dirs):
                    fd=os.open(d,(os.O_PATH if opath and i==0 else os.O_RDONLY)|os.O_DIRECTORY|os.O_NOFOLLOW)
                    fds.append(fd)
                if extra:fds.append(os.open("/dev/null",os.O_RDONLY))
                require(fds==list(range(3,3+len(fds))),"caller FDs")
                if lock:fcntl.flock(fds[0],fcntl.LOCK_EX|fcntl.LOCK_NB)
                p=subprocess.run([str(exe),*args],input=raw,pass_fds=tuple(fds),
                    env={} if env is None else env,cwd=iso,capture_output=True,timeout=45,
                    preexec_fn=(lambda:F.fault(*inj)) if inj else None)
                require(p.returncode==code and not p.stderr,f"{args}, {inj}, {p.returncode}, {p.stderr!r}")
                if code:require(not p.stdout,"failure acknowledged")
                return p.stdout
            finally:
                for fd in reversed(fds):os.close(fd)
        def boot(cmd,*args,**kw):return run(["bootstrap",cmd,*args],dirs=(c,),**kw)
        def launch(cmd,raw=b"",**kw):return run(["bootstrap","launch",cmd],raw,dirs=(c,m,a),**kw)
        def release(i,cmd,raw=b"",**kw):return run(["rc"+str(i),cmd],raw,dirs=(m,),**kw)
        def inv(d):
            out=[]
            for p in sorted(d.rglob("*")):
                s=p.lstat()
                v=hashlib.sha256(p.read_bytes()).hexdigest() if stat.S_ISREG(s.st_mode) else os.readlink(p) if stat.S_ISLNK(s.st_mode) else ""
                out.append((str(p.relative_to(d)),s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,v))
            return out
        def allinv():return tuple(inv(d) for d in (c,m,a,iso))
        def refuse(label,args,code=1,**kw):
            before=allinv();run(args,code=code,**kw);require(allinv()==before,"refusal changed fixture");ok(label)
        for args in ([],["rc1"],["rc3","admit"],["rc1","stage","extra"],["rc2","invalid"],
                     ["bootstrap","bad"],["bootstrap","install","extra"],["bootstrap","launch"]):
            refuse("exact selector refusal "+repr(args),args,dirs=(m,))
        refuse("missing FD3",["rc1","stage"])
        refuse("missing launch anchor FD5",["bootstrap","launch","snapshot"],dirs=(c,m))
        refuse("O_PATH authority not substituted",["rc1","stage"],dirs=(m,),opath=True)
        refuse("locked managed authority",["rc1","stage"],dirs=(m,),lock=True)
        for label,inj in (("close_range",(436,4)),("memfd create",(319,None)),("exec memfd write",(1,4)),
                          ("exec fchmod",(91,4)),("exec seal",(72,4)),("archive write",(1,5)),
                          ("archive seal",(72,5)),("archive rewind",(8,5)),("archive dup",(292,5)),
                          ("execveat",(322,4))):
            refuse(label+" failure before deployment",["rc1","stage"],4,dirs=(m,),inj=inj)
        for i in (1,2):
            require(release(i,"inspect")==b"EMPTY\n","empty")
            require(release(i,"admit",b"not the archive")==b"ADMITTED "+E.PIN[i].encode()+b"\n","embedded input")
            ok("RC"+str(i)+" sealed embedded archive admission ignores caller stdin")
            stage=".pz-dbes-stage-1.0.0-rc."+str(i)+"-lab";dest=E.DEST[i]
            require(release(i,"stage",b"untrusted",extra=True)==("STAGED "+stage+"\n").encode(),"stage")
            require(release(i,"inspect")==("OBSERVED_STAGE "+stage+"\n").encode(),"stage inspect")
            ok("RC"+str(i)+" native stage plus exact inspect")
            ident=(m/stage).stat().st_ino
            refuse("RC"+str(i)+" duplicate stage",["rc"+str(i),"stage"],dirs=(m,))
            refuse("RC"+str(i)+" publish rename fault",["rc"+str(i),"publish"],dirs=(m,),inj=(316,None))
            require(release(i,"publish")==("PUBLISHED "+dest+"\n").encode(),"publish")
            require(release(i,"inspect")==("OBSERVED_PUBLISHED "+dest+"\n").encode() and
                    (m/dest).stat().st_ino==ident and not (m/stage).exists(),"exact publish")
            ok("RC"+str(i)+" recovery by repeat publish exact inode")
            refuse("RC"+str(i)+" duplicate publish",["rc"+str(i),"publish"],dirs=(m,))
        boot("install",code=4,inj=(316,3))
        s=c/I.STAGE;identity=s.stat().st_ino
        require(s.is_dir() and not (c/I.READY).exists(),"interrupted bootstrap")
        boot("recover-stage",I.ACK);boot("verify")
        require((c/I.READY).stat().st_ino==identity,"recovered inode")
        ok("unified interrupted bootstrap recovery")
        require((c/I.READY/I.NAME).read_bytes()==I.MANAGER.read_bytes(),"manager exact")
        empty=struct.pack("<8sIIII",b"PZDBSN01",1,736,0,0)+bytes(712)
        require(launch("snapshot",env={"LD_PRELOAD":"/missing/pz.so","LD_LIBRARY_PATH":"/missing"},extra=True)==empty,"isolated environment")
        ok("nested sealed bootstrap and manager clean environment")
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
            require(O.verify_keyring(kr) and O.verify_anchor(an,kr,st),"oracle signed records")
            if st:require(O.verify_state(st,kr),"oracle signed state")
        kr=ring(1,[(1,1,"A")]);an=anch(1,kr)
        require(launch("keyring-bootstrap",kr+an)==kr,"keyring");snap(kr,None,an)
        ok("single package signed keyring bootstrap")
        st=state(1,1);an2=anch(2,kr,st)
        require(launch("activate",st+an2)==st,"activate");snap(kr,st,an2)
        ok("single package signed RC1 activation")
        st2=state(2,2,1);an3=anch(3,kr,st2)
        require(launch("upgrade",st2+an3)==st2,"upgrade");snap(kr,st2,an3)
        ok("single package signed RC2 upgrade")
        root=m/E.DEST[2]
        require(launch("core-version")==b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n","version")
        require(launch("core-build",(root/"r25g/fixtures/forward.pzir").read_bytes())==
                (root/"r25g/fixtures/streamdigest-v2.elf").read_bytes(),"build")
        require(launch("core-catalog")==(root/"r25g/manifest.json").read_bytes(),"catalog")
        ok("single package actual Core version/build/catalog")
        kr2=ring(2,[(1,1,"A"),(2,1,"B")]);an4=anch(4,kr2,st2)
        require(launch("keyring-update-safe",kr2+an4)==kr2,"safe add");snap(kr2,st2,an4)
        ok("single package safe key add")
        st3=state(3,2,1,2,"B");an5=anch(5,kr2,st3)
        launch("rekey-state",st3+an5,code=1,inj=(316,6));snap(kr2,st3,an5,True)
        require(launch("recover-anchor",an5)==an5,"anchor recovery");snap(kr2,st3,an5)
        ok("single package interrupted signed rekey recovery")
        kr3=ring(3,[(1,2,"A"),(2,1,"B")]);an6=anch(6,kr3,st3)
        require(launch("keyring-update-safe",kr3+an6)==kr3,"safe revoke");snap(kr3,st3,an6)
        ok("single package safe old key revocation")
        st4=state(4,1,0,2,"B");an7=anch(7,kr3,st4)
        require(launch("rollback",st4+an7)==st4,"rollback");snap(kr3,st4,an7)
        ok("single package signed rollback to RC1")
        boot("verify");require(sorted(x.name for x in iso.iterdir())==[B.name] and exe.read_bytes()==B.read_bytes(),"isolated integrity")
        ok("single executable retained exact after lifecycle")
        with tempfile.TemporaryDirectory(prefix="pz-r29k-",dir="/dev/shm") as ram:
            d=Path(ram);require(d.stat().st_dev!=m.stat().st_dev,"separate tmpfs")
            require(run(["rc1","stage"],dirs=(d,)).startswith(b"STAGED "),"tmpfs stage")
            require(run(["rc1","publish"],dirs=(d,)).startswith(b"PUBLISHED "),"tmpfs publish")
            require(run(["rc1","inspect"],dirs=(d,)).startswith(b"OBSERVED_PUBLISHED "),"tmpfs inspect")
            ok("single package actual tmpfs deployment")
    return dict(schema="PZDBES-UNIFIED-RELEASE-1",status="PASS",scope="public lab; pinned native dispatch and signed lifecycle",
                inherited_checks=inherited["inherited_checks"]+len(inherited["recovery_checks"]),unified_checks=rows)
if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(result,f,indent=2);f.write("\n")
