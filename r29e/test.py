"""Independent public-lab oracle and real installed native transition tests."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "r29e"
sys.path.insert(0, str(ROOT / "r29d"))
import oracle as O

PARENT = ROOT / "r29d/dbes-transition-keyring"
NATIVE = HERE / "dbes-transition-snapshot"
KEY = ".pz-dbes-keyring-v1"
STATE = ".pz-dbes-active-v1"
ANCHOR = ".pz-dbes-anchor-v1"
PENDING = ".pz-dbes-anchor-pending-v1"
DEST = {i: f"project-zero-dbes-1.0.0-rc.{i}-lab-linux-x86_64" for i in (1,2)}
PIN = {1: "b177b1d65740dc0484c9ea20365aef4bc59a250efc82c23636d6779f176e414f",
       2: "1362c6ee85e27506fa15da373470dffd3a466d175774afddea5bd4476a26eb64"}

def require(ok, label):
    if not ok:
        raise RuntimeError(label)

def main():
    cases = []
    def ok(name):
        cases.append(name)
        print("PASS", name, flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29e-", dir=ROOT) as td:
        base = Path(td)
        p, a = base/"parent", base/"anchor"
        p.mkdir(mode=0o700); a.mkdir(mode=0o700)
        def run(cmd, data=b"", expected=0, exe=NATIVE, parent=p, anchor=a, args=(), lock=False):
            fd = os.open(parent, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            ad = os.open(anchor, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:
                require((fd,ad)==(3,4), "caller descriptor placement")
                if lock:
                    fcntl.flock(ad if lock == "anchor" else fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
                r = subprocess.run([str(exe),cmd,*args], input=data, pass_fds=(fd,ad),
                                   capture_output=True, env={}, timeout=35)
                require(r.returncode==expected and not r.stderr,
                        f"{cmd}: exit {r.returncode}, stderr {r.stderr!r}")
                if expected:
                    require(not r.stdout, "refusal emitted report")
                return r.stdout
            finally:
                os.close(ad); os.close(fd)
        def deploy(i):
            folder = ROOT/("r28a" if i==1 else "r28e")/"dist"
            exe = ROOT/("r28b/dbes-deploy" if i==1 else "r28e/dbes-deploy-rc2")
            bundle = (folder/(DEST[i]+".tar.gz")).read_bytes()
            require(hashlib.sha256(bundle).hexdigest()==PIN[i], "archive pin")
            fd = os.open(p, os.O_RDONLY|os.O_DIRECTORY)
            try:
                require(fd==3, "deploy fd")
                for cmd, data, prefix in (("stage", bundle, b"STAGED "),
                                           ("publish", b"", b"PUBLISHED "),
                                           ("inspect", b"", b"OBSERVED_PUBLISHED ")):
                    r = subprocess.run([str(exe),cmd],input=data,pass_fds=(fd,),
                                       capture_output=True,env={},timeout=35)
                    require(r.returncode==0 and not r.stderr and r.stdout.startswith(prefix), f"deployment {i} {cmd}")
            finally:
                os.close(fd)
            ok("published RC"+str(i))
        def slot(i):
            if not i:
                return bytes(56)
            s=(p/DEST[i]).stat()
            return struct.pack("<QQQ",i,s.st_dev,s.st_ino)+bytes.fromhex(PIN[i])
        def state(gen, cur, prev=0, ident=1, key="A"):
            return O.state_record(p,gen,ident,O.release_signer(key),slot(cur),slot(prev))
        def ring(gen, entries):
            return O.keyring_record(p,a,gen,[(i,s,O.release_public(k)) for i,s,k in entries])
        def anchor(seq, kr, st=None):
            return O.anchor_record(p,a,seq,kr,state=st)
        def inventory():
            return sorted((str(x.relative_to(base)),x.lstat().st_ino,x.lstat().st_mode,
                           x.lstat().st_size,x.lstat().st_mtime_ns,
                           hashlib.sha256(x.read_bytes()).hexdigest() if x.is_file() else "")
                          for x in base.rglob("*"))
        def snapshot(label, kr=None, st=None, an=None, pending=False):
            before=inventory()
            flags=(1 if kr else 0)|(2 if st else 0)|(4 if pending else 0)
            expected=struct.pack("<8sIIII",b"PZDBSN01",1,736,flags,0)+(kr or bytes(304))+(st or bytes(216))+(an or bytes(192))
            raw=run("snapshot")
            require(raw==expected, "snapshot exact "+label)
            if kr:
                require(O.verify_keyring(kr) and O.verify_anchor(an,kr,st), "oracle key and anchor")
            if st:
                require(O.verify_state(st,kr), "oracle state")
            for selector,wanted in (("status",st),("keyring-status",kr),("anchor-status",an)):
                require(run(selector)==run(selector,exe=PARENT)==(wanted or b"EMPTY\n"), "legacy "+selector)
            require(inventory()==before, "snapshot mutated files")
            ok(label)
        def refuse(label, **kw):
            before=inventory()
            run("snapshot",expected=1,**kw)
            require(inventory()==before, "refusal mutated files")
            ok(label)
        def put(path, data):
            path.write_bytes(data); path.chmod(0o600)
        def mutate(path, label):
            raw=path.read_bytes()
            put(path,raw[:-1]+bytes([raw[-1]^1]))
            try:refuse(label)
            finally:put(path,raw)
        deploy(1);deploy(2)
        snapshot("empty")
        refuse("extra argument",args=("unexpected",))
        run("snapshot-extra",expected=1);ok("selector exact")
        run("snapsho",expected=1);ok("selector prefix rejected")
        run("snapshot",expected=1,exe=PARENT);ok("parent frozen selector absent")
        refuse("aliased authority",anchor=p)
        a.chmod(0o755)
        try:refuse("nonprivate anchor")
        finally:a.chmod(0o700)
        refuse("busy managed lease",lock=True)
        refuse("busy anchor lease",lock="anchor")
        kr=ring(1,[(1,1,"A")]);an=anchor(1,kr)
        require(run("keyring-bootstrap",kr+an)==kr,"bootstrap")
        snapshot("bootstrap",kr,None,an)
        st=state(1,1);an=anchor(2,kr,st)
        require(run("activate",st+an)==st,"activate")
        snapshot("RC1 activation",kr,st,an)
        require(run("core-version")==run("core-version",exe=PARENT)==b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n","core-version")
        ok("legacy core version")
        old=st
        st=state(2,2,1);an=anchor(3,kr,st)
        require(run("upgrade",st+an)==st,"upgrade")
        snapshot("RC2 upgrade",kr,st,an)
        root=p/DEST[2]
        req=(root/"r25g/fixtures/forward.pzir").read_bytes()
        image=(root/"r25g/fixtures/streamdigest-v2.elf").read_bytes()
        require(run("core-build",req)==run("core-build",req,exe=PARENT)==image,"build")
        require(run("core-catalog")==run("core-catalog",exe=PARENT)==(root/"r25g/manifest.json").read_bytes(),"catalog")
        sample=(root/"r27a/fixtures/v2.elf").read_bytes()
        require(run("core-inspect",sample)==run("core-inspect",sample,exe=PARENT),"inspect")
        ok("legacy native build catalog inspect")
        mutate(p/KEY,"keyring signature refusal")
        mutate(p/STATE,"state hash/signature refusal")
        mutate(a/ANCHOR,"anchor signature refusal")
        put(p/STATE,old)
        try:refuse("older correctly signed state refusal")
        finally:put(p/STATE,st)
        # A valid anchor may bind an invalid state signature; snapshot must
        # authenticate the state independently rather than only its digest.
        invalid=st[:-1]+bytes([st[-1]^1])
        put(p/STATE,invalid);put(a/ANCHOR,anchor(4,kr,invalid))
        try:refuse("valid anchor binding invalid state signature")
        finally:put(p/STATE,st);put(a/ANCHOR,an)
        target=root/"r25g/pz-core";mode=stat.S_IMODE(target.stat().st_mode)
        target.chmod(0o600)
        try:refuse("active target metadata refusal")
        finally:target.chmod(mode)
        raw=target.read_bytes();target.chmod(0o700)
        target.write_bytes(raw[:-1]+bytes([raw[-1]^1]));target.chmod(mode)
        try:refuse("active target content refusal")
        finally:
            target.chmod(0o700);target.write_bytes(raw);target.chmod(mode)
        # Recovery fixture: state committed, old valid anchor retained,
        # matching newer pending anchor. No mutation by snapshot.
        st3=state(3,1);an3=anchor(4,kr,st3)
        put(p/STATE,st3);put(a/PENDING,an3)
        snapshot("effective pending anchor (constructed recovery fixture)",kr,st3,an3,True)
        mutate(a/PENDING,"pending anchor signature refusal")
        put(a/PENDING,anchor(3,kr,st3))
        try:refuse("nonincreasing pending sequence refusal")
        finally:put(a/PENDING,an3)
        (a/ANCHOR).unlink()
        snapshot("effective pending without committed anchor",kr,st3,an3,True)
        put(a/ANCHOR,an)
        (a/PENDING).unlink()
        refuse("mismatched committed anchor without pending")
        put(a/ANCHOR,an3)
        snapshot("committed anchor restored",kr,st3,an3)
        kr2=ring(2,[(1,1,"A"),(2,1,"B")]);an4=anchor(5,kr2,st3)
        require(run("keyring-update",kr2+an4)==kr2,"rotation")
        snapshot("keyring rotation",kr2,st3,an4)
        st4=state(4,0,0,2,"B");an5=anchor(6,kr2,st4)
        require(run("rollback",st4+an5)==st4,"rollback")
        snapshot("inactive signed state",kr2,st4,an5)
        kr3=ring(3,[(1,2,"A"),(2,1,"B")]);an6=anchor(7,kr3,st4)
        require(run("keyring-update",kr3+an6)==kr3,"revoke A")
        snapshot("revoked old key, current key B",kr3,st4,an6)
        badstate=state(4,0,0,1,"A")
        put(p/STATE,badstate);put(a/ANCHOR,anchor(8,kr3,badstate))
        try:refuse("revoked current state even with root-signed anchor")
        finally:put(p/STATE,st4);put(a/ANCHOR,an6)
        snapshot("final intact state",kr3,st4,an6)
    return {"schema":"PZDBES-SNAPSHOT-TEST-1","status":"PASS","scope":"public lab; no production authority","checks":cases}

if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:
        json.dump(result,f,indent=2);f.write("\n")
