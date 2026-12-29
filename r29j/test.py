"""Actual native recovery, fault injection and frozen regression replay."""
import fcntl, hashlib, importlib.util, json, os, stat, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
HERE=ROOT/"r29j"
spec=importlib.util.spec_from_file_location("frozen_i",ROOT/"r29i/test.py")
I=importlib.util.module_from_spec(spec);spec.loader.exec_module(I)
B=HERE/"dbes-transition-bootstrap"
S,R,Q,N,A=I.STAGE,I.READY,".pz-transition.quarantine",I.NAME,I.ACK
require=I.require

def main():
    I.B=B
    inherited=I.main()
    require(inherited==json.loads((ROOT/"r29i/observation.json").read_text()),"inherited drift")
    rows=[]
    def ok(n):rows.append(n);print("PASS recovery",n,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29j-",dir=ROOT) as td:
        base=Path(td)
        def root(name):
            d=base/name;d.mkdir(mode=0o700);return d
        def run(d,args,code=0,inj=None,lock=False,opath=False):
            fd=os.open(d,(os.O_PATH if opath else os.O_RDONLY)|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:
                require(fd==3,"FD3")
                if lock:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                p=subprocess.run([str(B),*args],pass_fds=(fd,),env={},capture_output=True,timeout=35,
                                 preexec_fn=(lambda:I.F.fault(*inj)) if inj else None)
                require((p.returncode,p.stdout,p.stderr)==(code,b"",b""),f"{args} {inj}: {p.returncode} {p.stderr!r}")
            finally:os.close(fd)
        recover=["recover-stage",A];quarantine=["quarantine-stage",A]
        def inventory(d):
            out=[]
            for p in sorted(d.rglob("*")):
                s=p.lstat()
                v=hashlib.sha256(p.read_bytes()).hexdigest() if stat.S_ISREG(s.st_mode) else os.readlink(p) if stat.S_ISLNK(s.st_mode) else ""
                out.append((str(p.relative_to(d)),s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,v))
            return out
        def refuse(d,args,code,label,**kw):
            before=inventory(d);run(d,args,code,**kw)
            require(inventory(d)==before,"unexpected mutation");ok(label)
        def exact(d,which=R):
            p=d/which;f=p/N
            require(p.lstat().st_mode==0o40700 and sorted(x.name for x in p.iterdir())==[N] and
                    f.lstat().st_mode==0o100500 and f.lstat().st_nlink==1 and
                    f.read_bytes()==I.MANAGER.read_bytes(),"exact image")
            return (p.stat().st_ino,f.stat().st_ino)
        d=root("empty")
        for op in (recover,quarantine):
            refuse(d,op[:1],1,op[0]+" missing ACK")
            refuse(d,[op[0],"wrong"],1,op[0]+" wrong ACK")
            refuse(d,op,3,op[0]+" absent stage")
            refuse(d,op,40,op[0]+" busy",lock=True)
            refuse(d,op,1,op[0]+" O_PATH",opath=True)
        for label,inj in (("file-fsync",(74,6)),("publish-rename",(316,3))):
            d=root(label);run(d,["install"],4,inj)
            ident=exact(d,S)
            refuse(d,["verify"],2,label+" stage blocks verify")
            run(d,recover)
            require(not (d/S).exists() and exact(d)==ident,"same stage promoted")
            run(d,["verify"]);ok(label+" exact inode preserved recovery")
            refuse(d,recover,2,label+" repeat refuses")
        d=root("partial");run(d,["install"],4,(1,6))
        f=d/S/N
        require(f.is_file() and f.stat().st_size==0,"partial write")
        refuse(d,recover,3,"partial stage refused")
        old=inventory(d/S);sid=(d/S).stat().st_ino
        run(d,quarantine)
        require(not (d/S).exists() and (d/Q).stat().st_ino==sid and inventory(d/Q)==old,"quarantine preserved")
        ok("partial stage quarantined without deletion")
        run(d,["install"]);run(d,["verify"])
        require(inventory(d/Q)==old,"quarantine altered")
        ok("fresh exact install beside preserved quarantine")
        refuse(d,quarantine,2,"ready conflict quarantine")
        refuse(d,recover,2,"ready conflict recovery")
        d=root("unexpected");s=d/S;s.mkdir(mode=0o700)
        target=base/"outside";target.write_bytes(b"outside");(s/"link").symlink_to(target);(s/"nested").mkdir();(s/"nested"/"bytes").write_bytes(b"data")
        refuse(d,recover,3,"unexpected tree not promoted")
        old=inventory(s);sid=s.stat().st_ino
        run(d,quarantine);require(inventory(d/Q)==old and (d/Q).stat().st_ino==sid and target.read_bytes()==b"outside","quarantine nonfollowing")
        ok("unexpected contents preserved without traversal by native runtime")
        s.mkdir(mode=0o700)
        refuse(d,quarantine,2,"existing quarantine not overwritten")
        d=root("stage-symlink");(d/S).symlink_to(target)
        refuse(d,recover,3,"stage symlink recovery refused")
        refuse(d,quarantine,3,"stage symlink quarantine refused")
        d=root("mode");(d/S).mkdir(mode=0o755);(d/S).chmod(0o755)
        refuse(d,recover,3,"wrong mode recovery refused")
        refuse(d,quarantine,3,"wrong mode quarantine refused")
        d=root("tampered");run(d,["install"],4,(316,3));f=d/S/N
        f.chmod(0o700);raw=f.read_bytes();f.write_bytes(raw[:-1]+bytes([raw[-1]^1]));f.chmod(0o500)
        refuse(d,recover,3,"tampered full stage refused")
        d=root("linked");run(d,["install"],4,(316,3));os.link(d/S/N,base/"external-hardlink")
        refuse(d,recover,3,"hardlinked full stage refused")
        d=root("recover-sync");run(d,["install"],4,(316,3));ident=exact(d,S)
        refuse(d,recover,4,"recovery file fsync failure",inj=(74,6))
        refuse(d,recover,4,"recovery rename failure",inj=(316,3))
        run(d,recover,5,(74,3))
        require(not (d/S).exists() and exact(d)==ident,"recovered uncertain ready")
        run(d,["resync",A]);ok("recovery postcommit sync failure and resync")
        d=root("quarantine-sync");(d/S).mkdir(mode=0o700);(d/S/"evidence").write_bytes(b"preserve")
        old=inventory(d/S)
        refuse(d,quarantine,4,"quarantine stage fsync failure",inj=(74,5))
        refuse(d,quarantine,4,"quarantine rename failure",inj=(316,3))
        run(d,quarantine,5,(74,3))
        require(not (d/S).exists() and inventory(d/Q)==old,"uncertain quarantine preserved")
        ok("quarantine postcommit sync failure retained")
        run(d,["install"]);run(d,["verify"]);require(inventory(d/Q)==old,"retention")
        ok("fresh install after uncertain quarantine sync")
        with tempfile.TemporaryDirectory(prefix="pz-r29j-",dir="/dev/shm") as ram:
            d=Path(ram);require(d.stat().st_dev!=base.stat().st_dev,"different filesystem")
            run(d,["install"],4,(316,3));ident=exact(d,S)
            run(d,recover);run(d,["verify"]);require(exact(d)==ident,"tmpfs recovered")
            ok("real tmpfs control exact interrupted recovery")
    return dict(schema="PZDBES-TRANSITION-RECOVERY-1",status="PASS",scope="public lab; cooperative private control parent",
                inherited_checks=inherited["inherited_checks"]+len(inherited["bootstrap_checks"]),recovery_checks=rows)
if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(result,f,indent=2);f.write("\n")
