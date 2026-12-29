"""Real unified release recovery, exact identity guards and I/O fault tests."""
import fcntl,hashlib,importlib.util,json,os,stat,struct,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
HERE=ROOT/"r29l"
spec=importlib.util.spec_from_file_location("frozen_k",ROOT/"r29k/test.py")
K=importlib.util.module_from_spec(spec);spec.loader.exec_module(K)
F,E,O=K.F,K.E,K.O
require=K.require
B=HERE/"dbes-release"

def main():
    K.B=B
    previous=K.main()
    require(previous==json.loads((ROOT/"r29k/observation.json").read_text()),"unified regression drift")
    rows=[]
    def ok(n):rows.append(n);print("PASS release recovery",n,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29l-",dir=ROOT) as td:
        base=Path(td);iso=base/"isolated";iso.mkdir(mode=0o700)
        exe=iso/B.name;exe.write_bytes(B.read_bytes());exe.chmod(0o500)
        def root(name):d=base/name;d.mkdir(mode=0o700);return d
        def run(d,i,cmd,raw=b"",code=0,inj=None,lock=None):
            fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            locked=None
            try:
                require(fd==3,"FD3")
                if lock:
                    locked=os.open(d/lock,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW) if lock!="parent" else fd
                    fcntl.flock(locked,fcntl.LOCK_EX|fcntl.LOCK_NB)
                p=subprocess.run([str(exe),"rc"+str(i),cmd],input=raw,pass_fds=(fd,),
                    cwd=iso,env={},capture_output=True,timeout=45,
                    preexec_fn=(lambda:F.fault(*inj)) if inj else None)
                require(p.returncode==code and not p.stderr,f"rc{i} {cmd} {inj}: {p.returncode} {p.stderr!r}")
                if code:require(not p.stdout,"failure acknowledged")
                return p.stdout
            finally:
                if locked is not None and locked!=fd:os.close(locked)
                os.close(fd)
        def inventory(d,i):
            b=run(d,i,"inventory")
            require(len(b)==104 and b[:8]==b"PZDBI01\0","inventory ABI")
            rows=tuple(struct.unpack_from("<IIQQII",b,8+32*i) for i in range(3))
            for row in rows:
                require(row[1]==0 and row[0] in range(4),"inventory record")
                if not row[0]:require(row==(0,0,0,0,0,0),"absent record")
            return rows
        def token(row):return struct.pack("<QQ",row[2],row[3])
        def states(d,i,expected):
            rows=inventory(d,i)
            require(tuple(r[0] for r in rows)==expected,f"rc{i} expected {expected}, got {rows}")
            tag=f"1.0.0-rc.{i}-lab"
            names=(f".pz-dbes-stage-{tag}",E.DEST[i],f".pz-dbes-retained-{tag}")
            for path,r in zip(names,rows):
                if r[0]:
                    s=(d/path).lstat();require(r[2:]==(s.st_dev,s.st_ino,s.st_mode,s.st_uid),"inventory metadata")
                else:require(not os.path.lexists(d/path),"absent name")
            return rows
        def inv(d):
            return sorted((str(p.relative_to(d)),p.lstat().st_ino,p.lstat().st_mode,p.lstat().st_size,p.lstat().st_mtime_ns,
                           hashlib.sha256(p.read_bytes()).hexdigest() if stat.S_ISREG(p.lstat().st_mode) else os.readlink(p) if stat.S_ISLNK(p.lstat().st_mode) else "")
                          for p in d.rglob("*"))
        def refuse(d,i,cmd,label,raw=b"",code=1,**kw):
            before=inv(d);run(d,i,cmd,raw,code=code,**kw);require(inv(d)==before,"refusal mutated tree");ok(f"RC{i} "+label)
        for i in (1,2):
            tag=f"1.0.0-rc.{i}-lab";S=f".pz-dbes-stage-{tag}";R=f".pz-dbes-retained-{tag}";D=E.DEST[i]
            d=root(f"exact-{i}")
            states(d,i,(0,0,0));ok(f"RC{i} empty exact inventory")
            for cmd in ("retain","restore","sync-published","sync-retained"):
                refuse(d,i,cmd,"absent "+cmd)
            refuse(d,i,"inventory","locked parent",lock="parent")
            # Parent sync failure leaves a fully written exact stage.
            run(d,i,"stage",code=1,inj=(74,4))
            stage=states(d,i,(1,0,0))[0];t=token(stage)
            ok(f"RC{i} stage parent sync failure recoverable exact tree")
            for label,b in (("short token",t[:-1]),("long token",t+b"x"),("incorrect inode token",t[:8]+struct.pack("<Q",stage[3]^1))):
                refuse(d,i,"retain",label,b)
            refuse(d,i,"retain","root lock contention",t,lock=S)
            refuse(d,i,"retain","rename failure",t,inj=(316,None))
            run(d,i,"retain",t,code=1,inj=(74,4))
            retained=states(d,i,(0,0,1))[2];require(token(retained)==t,"retain identity")
            ok(f"RC{i} retain postcommit sync fault preserved exact inode")
            refuse(d,i,"sync-retained","retained fsync failure",inj=(74,None))
            require(run(d,i,"sync-retained")==b"SYNCED\n","sync retained")
            ok(f"RC{i} retained directory resync")
            refuse(d,i,"restore","wrong restore token",bytes(16))
            refuse(d,i,"restore","restore rename failure",t,inj=(316,None))
            run(d,i,"restore",t,code=1,inj=(74,4))
            require(token(states(d,i,(1,0,0))[0])==t,"restore identity")
            ok(f"RC{i} restore postcommit sync fault exact inode")
            # Publish commits before parent sync; new command re-verifies every
            # file and syncs exact published tree without replacing the inode.
            run(d,i,"publish",code=1,inj=(74,4))
            require(token(states(d,i,(0,1,0))[1])==t,"publish identity")
            ok(f"RC{i} publish postcommit sync fault exact inode")
            refuse(d,i,"sync-published","published file sync fault",inj=(74,None))
            require(run(d,i,"sync-published")==b"SYNCED\n" and token(states(d,i,(0,1,0))[1])==t,"sync published")
            ok(f"RC{i} full exact published tree resync")
            (d/S).mkdir(mode=0o700)
            refuse(d,i,"sync-published","simultaneous stage blocks published sync")
            (d/S).rmdir()
            refuse(d,i,"retain","published state prevents retain",t)
            refuse(d,i,"restore","published state prevents restore",t)
            f=next(p for p in (d/D).rglob("*") if p.is_file() and p.stat().st_size>0)
            mode=stat.S_IMODE(f.stat().st_mode);content=f.read_bytes();f.chmod(0o700);f.write_bytes(content[:-1]+bytes([content[-1]^1]));f.chmod(mode)
            states(d,i,(0,2,0));refuse(d,i,"sync-published","tampered published bytes refused")
            # Actual incomplete stage via first fsync failure.
            d=root(f"partial-{i}");run(d,i,"stage",code=1,inj=(74,None))
            r=states(d,i,(2,0,0))[0];t=token(r);before=inv(d/S)
            ok(f"RC{i} real partial-stage fault classified unverified")
            require(run(d,i,"retain",t)==b"RETAINED\n" and token(states(d,i,(0,0,2))[2])==t and inv(d/R)==before,"retained partial")
            ok(f"RC{i} partial stage retained without content deletion")
            refuse(d,i,"restore","incomplete retained tree cannot restore",t)
            require(run(d,i,"sync-retained")==b"SYNCED\n" and inv(d/R)==before,"partial retained sync")
            ok(f"RC{i} incomplete retained namespace resync without exact claim")
            run(d,i,"stage");r=states(d,i,(1,0,2))[0]
            refuse(d,i,"retain","occupied retained slot not overwritten",token(r))
            run(d,i,"publish");states(d,i,(0,1,2))
            require(inv(d/R)==before and run(d,i,"sync-published")==b"SYNCED\n","preserved partial")
            ok(f"RC{i} fresh publish and sync alongside retained partial")
            # Retained exact trees must be revalidated, not trusted by old identity.
            d=root(f"retained-exact-{i}");run(d,i,"stage");t=token(states(d,i,(1,0,0))[0])
            run(d,i,"retain",t)
            f=next(p for p in (d/R).rglob("*") if p.is_file() and p.stat().st_size>0)
            outside_link=base/f"hardlink-{i}";os.link(f,outside_link)
            states(d,i,(0,0,2));refuse(d,i,"restore","retained hardlink refused",t)
            outside_link.unlink()
            extra=d/R/"unexpected";extra.write_bytes(b"extra")
            states(d,i,(0,0,2));refuse(d,i,"restore","retained unexpected path refused",t)
            extra.unlink()
            mode=stat.S_IMODE(f.stat().st_mode);f.chmod(0o600)
            states(d,i,(0,0,2));refuse(d,i,"restore","retained wrong file mode refused",t)
            f.chmod(mode)
            require(token(states(d,i,(0,0,1))[2])==t,"restored metadata exact")
            run(d,i,"restore",t);require(token(states(d,i,(1,0,0))[0])==t,"exact restored after owner repairs")
            ok(f"RC{i} corrected exact retained tree restores normally")
            # Unsafe stage or retained roots never followed.
            d=root(f"unsafe-{i}");outside=base/f"outside-{i}";outside.mkdir();(outside/"proof").write_bytes(b"unchanged")
            (d/S).symlink_to(outside);r=states(d,i,(3,0,0))[0]
            refuse(d,i,"retain","stage symlink refused",token(r))
            (d/S).unlink();(d/S).mkdir(mode=0o700);(d/S/"residue").write_bytes(b"evidence")
            (d/R).symlink_to(outside);r=states(d,i,(2,0,3))[0]
            refuse(d,i,"retain","retained symlink blocks transfer",token(r))
            require((outside/"proof").read_bytes()==b"unchanged","outside target")
            (d/R).unlink();(d/S).chmod(0o755);r=states(d,i,(3,0,0))[0]
            refuse(d,i,"retain","wrong stage mode refused",token(r))
            # The two profile inventories have disjoint fixed names.
            states(d,3-i,(0,0,0));ok(f"RC{i} inventory domain isolation")
        with tempfile.TemporaryDirectory(prefix="pz-r29l-",dir="/dev/shm") as ram:
            d=Path(ram);require(d.stat().st_dev!=base.stat().st_dev,"tmpfs device")
            run(d,2,"stage");t=token(states(d,2,(1,0,0))[0])
            run(d,2,"retain",t);run(d,2,"restore",t);run(d,2,"publish");run(d,2,"sync-published")
            require(token(states(d,2,(0,1,0))[1])==t,"tmpfs inode")
            ok("real tmpfs complete RC2 retain restore publish sync")
        require(sorted(x.name for x in iso.iterdir())==[B.name] and exe.read_bytes()==B.read_bytes(),"isolated image")
        ok("single release image unchanged after recovery")
    return dict(schema="PZDBES-UNIFIED-RECOVERY-1",status="PASS",scope="public lab; cooperative exact pinned release trees",
                inherited_checks=previous["inherited_checks"]+len(previous["unified_checks"]),recovery_checks=rows)
if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(result,f,indent=2);f.write("\n")
