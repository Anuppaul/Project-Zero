"""Actual installation, sealed native launch and signed lifecycle tests."""
import ctypes
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent.parent
HERE=ROOT/"r29i"
spec=importlib.util.spec_from_file_location("frozen_h",ROOT/"r29h/test.py")
H=importlib.util.module_from_spec(spec);spec.loader.exec_module(H)
F,E,O=H.F,H.E,H.O
B=HERE/"dbes-transition-bootstrap"
MANAGER=ROOT/"r29h/dbes-transition-safe"
STAGE=".pz-transition.stage"
READY="transition.ready"
NAME=MANAGER.name
ACK="owner-verified-quiescent"
K,S,A,P=H.K,H.S,H.A,H.P
require=H.require

def main():
    inherited=H.main()
    require(inherited==json.loads((ROOT/"r29h/observation.json").read_text()),
            "frozen native checks differ")
    rows=[]
    def ok(name):
        rows.append(name);print("PASS bootstrap",name,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29i-",dir=ROOT) as td:
        base=Path(td)
        c,m,a=(base/x for x in ("control","managed","anchor"))
        for d in (c,m,a):d.mkdir(mode=0o700)
        def run(args,raw=b"",code=0,inject=None,control=c,managed=m,anchor=a,
                lock=False,opath=False,env=None,bindings=3):
            fds=[]
            try:
                for i,folder in enumerate((control,managed,anchor)[:bindings]):
                    fd=os.open(folder,(os.O_PATH if i==0 and opath else os.O_RDONLY)|os.O_DIRECTORY|os.O_NOFOLLOW)
                    fds.append(fd)
                require(fds==list(range(3,3+bindings)),"caller FDs")
                if lock:fcntl.flock(fds[0],fcntl.LOCK_EX|fcntl.LOCK_NB)
                proc=subprocess.run([str(B),*args],input=raw,pass_fds=tuple(fds),
                                    capture_output=True,env={} if env is None else env,timeout=35,
                                    preexec_fn=(lambda:F.fault(*inject)) if inject else None)
                require(proc.returncode==code and not proc.stderr,
                        f"{args} fault={inject}, exit={proc.returncode}, stderr={proc.stderr!r}")
                if code:require(not proc.stdout,"failed operation emitted report")
                return proc.stdout
            finally:
                for fd in reversed(fds):os.close(fd)
        def launch(cmd,raw=b"",**kw):return run(["launch",cmd],raw,**kw)
        def inv(folder):
            return sorted((str(x.relative_to(folder)),x.lstat().st_ino,x.lstat().st_mode,
                           x.lstat().st_size,x.lstat().st_mtime_ns,
                           hashlib.sha256(x.read_bytes()).hexdigest()
                           if stat.S_ISREG(x.lstat().st_mode) else "")
                          for x in folder.rglob("*"))
        def exact(control=c):
            r=control/READY;f=r/NAME
            require(r.stat().st_mode==0o40700 and r.stat().st_uid==os.geteuid() and
                    sorted(x.name for x in r.iterdir())==[NAME] and
                    f.lstat().st_mode==0o100500 and f.lstat().st_nlink==1 and
                    f.read_bytes()==MANAGER.read_bytes(),"installed exact manager")
            return (r.stat().st_dev,r.stat().st_ino,f.stat().st_ino,hashlib.sha256(f.read_bytes()).hexdigest())
        def refuse(name,args,code,**kw):
            before=(inv(c),inv(m),inv(a))
            run(args,code=code,**kw)
            require((inv(c),inv(m),inv(a))==before,"refusal changed main fixture")
            ok(name)
        def faultdir(name):
            d=base/name;d.mkdir(mode=0o700);return d
        refuse("verify absent",["verify"],3)
        refuse("launch absent",["launch","snapshot"],3)
        refuse("unknown selector",["wrong"],1)
        refuse("install extra argument",["install","extra"],1)
        refuse("missing resync acknowledgement",["resync"],1)
        refuse("wrong acknowledgement",["resync","other"],1)
        refuse("launch missing command",["launch"],1)
        refuse("launch extra argument",["launch","snapshot","extra"],1)
        refuse("O_PATH parent",["install"],1,opath=True)
        c.chmod(0o755)
        try:refuse("nonprivate control parent",["install"],1)
        finally:c.chmod(0o700)
        refuse("held control lease",["install"],40,lock=True)
        # Single operations close extra descriptor 4+ before lock, so
        # their lock is fd4, not fd6.
        refuse("single control flock EIO",["install"],41,inject=(73,4))
        require(run(["install"])==b"","install")
        identity=exact();ok("native install exact image")
        require(run(["verify"])==b"","verify")
        require(run(["resync",ACK])==b"" and exact()==identity,"resync")
        ok("verified and synced without inode replacement")
        refuse("duplicate install",["install"],2)
        refuse("missing anchor FD",["launch","snapshot"],1,bindings=2)
        refuse("control equals managed",["launch","snapshot"],1,managed=c)
        refuse("managed equals anchor",["launch","snapshot"],1,anchor=m)
        refuse("installed control tree as managed",["launch","snapshot"],1,managed=c/READY)
        a.chmod(0o755)
        try:refuse("nonprivate anchor",["launch","snapshot"],1)
        finally:a.chmod(0o700)
        refuse("launch control lease busy",["launch","snapshot"],40,lock=True)
        # Every negative case retains original installation and data bytes.
        f=c/READY/NAME
        f.chmod(0o700);raw=f.read_bytes();f.write_bytes(raw[:-1]+bytes([raw[-1]^1]));f.chmod(0o500)
        try:
            refuse("tampered executable verify refused",["verify"],3)
            refuse("tampered executable launch refused",["launch","snapshot"],3)
        finally:f.chmod(0o700);f.write_bytes(raw);f.chmod(0o500)
        f.chmod(0o700)
        try:refuse("wrong installed mode",["verify"],3)
        finally:f.chmod(0o500)
        extra=c/READY/"extra";extra.write_bytes(b"x")
        try:refuse("extra installed file",["verify"],3)
        finally:extra.unlink()
        link=base/"hardlink";os.link(f,link)
        try:refuse("multiple hardlinks",["verify"],3)
        finally:link.unlink()
        saved=base/"saved";f.rename(saved);f.symlink_to(saved)
        try:refuse("symlink installed image",["launch","snapshot"],3)
        finally:f.unlink();saved.rename(f)
        (c/STAGE).mkdir(mode=0o700)
        try:
            refuse("stale stage verify refused",["verify"],2)
            refuse("stale stage launch refused",["launch","snapshot"],2)
        finally:(c/STAGE).rmdir()
        for name,inj in (("memfd create EIO",(319,None)),("memfd seal EIO",(72,8)),
                         ("execveat EIO",(322,6))):
            refuse(name,["launch","snapshot"],4,inject=inj)
        empty=struct.pack("<8sIIII",b"PZDBSN01",1,736,0,0)+bytes(712)
        require(launch("snapshot")==empty,"sealed native empty snapshot");ok("sealed native launch exact 736-byte report")
        # Hostile environment is not passed to the installed dynamic manager.
        require(launch("snapshot",env={"LD_PRELOAD":"/no/such/pz-test.so",
                                        "LD_LIBRARY_PATH":"/no/such/pz-test"})==empty,
                "empty environment");ok("shell environment not inherited")
        launch("wrong",code=1);ok("manager exact selector refusal")
        def ring(g,entries):
            return O.keyring_record(m,a,g,[(i,s,O.release_public(k)) for i,s,k in entries])
        def anchor(seq,kr,st=None):
            return O.anchor_record(m,a,seq,kr,state=st)
        def slot(i):
            if not i:return bytes(56)
            s=(m/E.DEST[i]).stat()
            return struct.pack("<QQQ",i,s.st_dev,s.st_ino)+bytes.fromhex(E.PIN[i])
        def state(g,cur,prev=0,ident=1,key="A"):
            return O.state_record(m,g,ident,O.release_signer(key),slot(cur),slot(prev))
        def snapshot(kr,st,an,pending=False):
            flag=1|(2 if st else 0)|(4 if pending else 0)
            require(launch("snapshot")==struct.pack("<8sIIII",b"PZDBSN01",1,736,flag,0)+kr+(st or bytes(216))+an,
                    "snapshot exact")
            require(O.verify_keyring(kr) and O.verify_anchor(an,kr,st),"oracle anchor")
            if st:require(O.verify_state(st,kr),"oracle state")
        def deploy(i):
            bundle=(ROOT/("r28a" if i==1 else "r28e")/"dist"/(E.DEST[i]+".tar.gz")).read_bytes()
            require(hashlib.sha256(bundle).hexdigest()==E.PIN[i],"archive pin")
            exe=ROOT/("r28b/dbes-deploy" if i==1 else "r28e/dbes-deploy-rc2")
            fd=os.open(m,os.O_RDONLY|os.O_DIRECTORY)
            try:
                for cmd,raw in (("stage",bundle),("publish",b""),("inspect",b"")):
                    r=subprocess.run([str(exe),cmd],input=raw,pass_fds=(fd,),
                                     capture_output=True,env={},timeout=35)
                    require(r.returncode==0 and not r.stderr,"deploy")
            finally:os.close(fd)
        deploy(1);deploy(2);ok("native pinned RC1 RC2 distribution installed")
        kr=ring(1,[(1,1,"A")]);an=anchor(1,kr)
        require(launch("keyring-bootstrap",kr+an)==kr,"signed bootstrap")
        snapshot(kr,None,an);ok("installed signed keyring bootstrap")
        st=state(1,1);an2=anchor(2,kr,st)
        require(launch("activate",st+an2)==st,"activate")
        st2=state(2,2,1);an3=anchor(3,kr,st2)
        require(launch("upgrade",st2+an3)==st2,"upgrade")
        snapshot(kr,st2,an3);ok("installed signed activation and upgrade")
        root=m/E.DEST[2]
        require(launch("core-version")==b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n","Core version")
        require(launch("core-build",(root/"r25g/fixtures/forward.pzir").read_bytes())==
                (root/"r25g/fixtures/streamdigest-v2.elf").read_bytes(),"Core build")
        require(launch("core-catalog")== (root/"r25g/manifest.json").read_bytes(),"catalog")
        sample=(root/"r27a/fixtures/v2.elf").read_bytes()
        native=subprocess.run([str(root/"r25g/pz-core"),"inspect"],input=sample,
                              capture_output=True,env={},check=True).stdout
        require(launch("core-inspect",sample)==native,"inspect")
        ok("actual installed sealed Core version/build/catalog/inspect")
        kr2=ring(2,[(1,1,"A"),(2,1,"B")]);an4=anchor(4,kr2,st2)
        require(launch("keyring-update-safe",kr2+an4)==kr2,"safe add")
        bad=ring(3,[(1,2,"A"),(2,1,"B")]);bad_an=anchor(5,bad,st2)
        before=(inv(c),inv(m),inv(a))
        launch("keyring-update-safe",bad+bad_an,code=1)
        require((inv(c),inv(m),inv(a))==before,"unsafe update changed data");ok("installed safe revoke refusal")
        st3=state(3,2,1,2,"B");an5=anchor(5,kr2,st3)
        # Bootstrap itself never renames during launch. This injection hits
        # the manager's native anchor commit, through the sealed exec boundary.
        launch("rekey-state",st3+an5,code=1,inject=(316,6))
        snapshot(kr2,st3,an5,True)
        require(launch("recover-anchor",an5)==an5,"recover")
        snapshot(kr2,st3,an5);ok("installed interrupted signed rekey and recovery")
        an6=anchor(6,bad,st3)
        require(launch("keyring-update-safe",bad+an6)==bad,"safe revoke")
        snapshot(bad,st3,an6);ok("installed safe revoke after rekey")
        st4=state(4,1,0,2,"B");an7=anchor(7,bad,st4)
        require(launch("rollback",st4+an7)==st4,"rollback")
        snapshot(bad,st4,an7);ok("installed signed rollback")
        # Exact same install identity before and after all manager commands.
        require(exact()==identity and run(["verify"])==b"","installation drift")
        ok("control image inode and bytes retained")
        # Faults in the native distribution installer, in separate private parents.
        for name,inj in (("file sync EIO", (74,6)),("stage rename EIO",(316,3))):
            d=faultdir(name.replace(" ","-"))
            run(["install"],code=4,inject=inj,control=d)
            require((d/STAGE).is_dir() and not (d/READY).exists(),"precommit stage")
            run(["install"],code=2,control=d);ok(name+" preserves stale stage")
        d=faultdir("parent-sync")
        run(["install"],code=5,inject=(74,3),control=d)
        require(not (d/STAGE).exists(),"postcommit stage")
        ident=exact(d);require(run(["verify"],control=d)==b"" and
                run(["resync",ACK],control=d)==b"" and exact(d)==ident,"resync")
        ok("postcommit parent fsync EIO and exact resync")
        # Actual second-device anchor, not simulated.
        with tempfile.TemporaryDirectory(prefix="pz-r29i-",dir="/dev/shm") as ram:
            c2=faultdir("mixed-control");m2=faultdir("mixed-managed");a2=Path(ram)
            require(a2.stat().st_dev!=m2.stat().st_dev,"different anchor device")
            require(run(["install"],control=c2)==b"","mixed install")
            krx=O.keyring_record(m2,a2,1,[(1,1,O.release_public("A"))])
            anx=O.anchor_record(m2,a2,1,krx)
            require(launch("keyring-bootstrap",krx+anx,control=c2,managed=m2,anchor=a2)==krx,
                    "mixed signed bootstrap")
            require(launch("snapshot",control=c2,managed=m2,anchor=a2)==
                    struct.pack("<8sIIII",b"PZDBSN01",1,736,1,0)+krx+bytes(216)+anx,
                    "mixed snapshot")
            ok("real ext4 managed / tmpfs anchor signed launch")
    return dict(schema="PZDBES-TRANSITION-BOOTSTRAP-1",status="PASS",
                scope="public lab; pinned native distribution, cooperative local locks",
                inherited_checks=sum(len(v) for k,v in inherited.items() if k.endswith("_checks")),
                bootstrap_checks=rows)

if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(result,f,indent=2);f.write("\n")
