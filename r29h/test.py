"""Cloud test: continuity-preserving keyring mutation and inherited replay."""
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
HERE=ROOT/"r29h"
spec=importlib.util.spec_from_file_location("frozen_g",ROOT/"r29g/test.py")
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
F,E,O=G.F,G.E,G.O
NATIVE=HERE/"dbes-transition-safe"
K,S,A,P=G.K,G.S,G.A,G.P
require=G.require
SAFE="keyring-update-safe"

def main():
    G.NATIVE=NATIVE
    inherited=G.main()
    require(inherited==json.loads((ROOT/"r29g/observation.json").read_text()),
            "inherited groups changed")
    rows=[]
    def ok(name):
        rows.append(name);print("PASS safe",name,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29h-",dir=ROOT) as td:
        base=Path(td);p=base/"managed";a=base/"anchor"
        p.mkdir(mode=0o700);a.mkdir(mode=0o700)
        def run(cmd,raw=b"",code=0,inject=None,lock=None,args=(),anchor=a,exe=NATIVE):
            fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            ad=os.open(anchor,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:
                require((fd,ad)==(3,4),"caller FDs")
                if lock:fcntl.flock(fd if lock=="parent" else ad,fcntl.LOCK_EX|fcntl.LOCK_NB)
                r=subprocess.run([str(exe),cmd,*args],input=raw,pass_fds=(fd,ad),
                                 capture_output=True,env={},timeout=35,
                                 preexec_fn=(lambda:F.fault(*inject)) if inject else None)
                require(r.returncode==code and not r.stderr,
                        f"{cmd} fault={inject}, exit={r.returncode}, {r.stderr!r}")
                if code:require(not r.stdout,"refusal output")
                return r.stdout
            finally:os.close(ad);os.close(fd)
        def ring(g,entries):
            return O.keyring_record(p,a,g,[(i,s,O.release_public(k)) for i,s,k in entries])
        def anch(seq,kr,st=None):
            return O.anchor_record(p,a,seq,kr,state=st)
        def slot(i):
            if not i:return bytes(56)
            t=(p/E.DEST[i]).stat()
            return struct.pack("<QQQ",i,t.st_dev,t.st_ino)+bytes.fromhex(E.PIN[i])
        def state(g,cur,prev=0,ident=1,key="A"):
            return O.state_record(p,g,ident,O.release_signer(key),slot(cur),slot(prev))
        def put(path,data):
            path.write_bytes(data);path.chmod(0o600)
        def inv(folder):
            return sorted((str(x.relative_to(folder)),x.lstat().st_ino,x.lstat().st_mode,
                           x.lstat().st_size,x.lstat().st_mtime_ns,
                           hashlib.sha256(x.read_bytes()).hexdigest()
                           if stat.S_ISREG(x.lstat().st_mode) else "")
                          for x in folder.rglob("*"))
        def both():return (inv(p),inv(a))
        def refuse(name,raw,**kw):
            before=both();run(SAFE,raw,code=1,**kw)
            require(both()==before,"admission refusal mutated files");ok(name)
        def snap(kr,st,an,pending=False):
            flags=1|(2 if st else 0)|(4 if pending else 0)
            expected=struct.pack("<8sIIII",b"PZDBSN01",1,736,flags,0)+kr+(st or bytes(216))+an
            require(run("snapshot")==expected and O.verify_keyring(kr) and
                    O.verify_anchor(an,kr,st),"snapshot and oracle")
            if st:require(O.verify_state(st,kr),"oracle state")
        def deploy(i):
            bundle=(ROOT/("r28a" if i==1 else "r28e")/"dist"/(E.DEST[i]+".tar.gz")).read_bytes()
            require(hashlib.sha256(bundle).hexdigest()==E.PIN[i],"bundle pin")
            exe=ROOT/("r28b/dbes-deploy" if i==1 else "r28e/dbes-deploy-rc2")
            fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
            try:
                for cmd,raw in (("stage",bundle),("publish",b""),("inspect",b"")):
                    r=subprocess.run([str(exe),cmd],input=raw,pass_fds=(fd,),
                                     capture_output=True,env={},timeout=35)
                    require(r.returncode==0 and not r.stderr,"deploy")
            finally:os.close(fd)
        def update(name,kr,st,an):
            oldstate=(p/S).read_bytes() if (p/S).exists() else None
            inode=(p/S).stat().st_ino if (p/S).exists() else None
            require(run(SAFE,kr+an)==kr,"exact keyring ACK")
            snap(kr,st,an)
            require((p/S).read_bytes()==oldstate and (p/S).stat().st_ino==inode if inode else not (p/S).exists(),
                    "state identity preserved")
            ok(name)
        kr1=ring(1,[(1,1,"A")]);an1=anch(1,kr1)
        refuse("empty authority",bytes(496))
        run(SAFE+"-extra",bytes(496),code=1);ok("selector suffix refused")
        run("keyring-update-saf",bytes(496),code=1);ok("selector prefix refused")
        run(SAFE,bytes(496),code=1,exe=ROOT/"r29g/dbes-transition-rekey")
        ok("parent selector absent")
        require(run("keyring-bootstrap",kr1+an1)==kr1,"bootstrap")
        revoke_all=ring(2,[(1,2,"A")])
        refuse("no state: revoking final active key refused",revoke_all+anch(2,revoke_all))
        kr2=ring(2,[(2,1,"B"),(1,1,"A")]);an2=anch(2,kr2)
        update("no state: add active B and reorder A",kr2,None,an2)
        deploy(1);deploy(2);ok("actual RC1 RC2 deployed")
        st1=state(1,1);an3=anch(3,kr2,st1)
        require(run("activate",st1+an3)==st1,"activate")
        st2=state(2,2,1);an4=anch(4,kr2,st2)
        require(run("upgrade",st2+an4)==st2,"upgrade")
        snap(kr2,st2,an4);ok("active state uses A, RC1 retained")
        kr3=ring(3,[(2,1,"B"),(3,1,"C"),(1,1,"A")]);an5=anch(5,kr3,st2);req=kr3+an5
        for name,raw in (("empty request",b""),("truncated request",req[:-1]),
                         ("trailing byte",req+b"x"),("keyring only",kr3)):
            refuse(name,raw)
        refuse("extra argument",req,args=("extra",))
        refuse("aliased authority",req,anchor=p)
        refuse("managed lease held",req,lock="parent")
        refuse("anchor lease held",req,lock="anchor")
        bad=ring(3,[(1,2,"A"),(2,1,"B")])
        refuse("active state signer revocation refused",bad+anch(5,bad,st2))
        # Refusal must come before inherited cleanup, even with stale residue.
        pending=p/".pz-dbes-keyring-pending-v1"
        put(pending,kr3);put(a/P,an5)
        refuse("signer revocation preserves unselected pending records",bad+anch(5,bad,st2))
        pending.unlink();(a/P).unlink()
        bad2=ring(3,[(2,1,"B")]);refuse("removing old signer refused",bad2+anch(5,bad2,st2))
        bad3=ring(3,[(1,1,"C"),(2,1,"B")]);refuse("replacing old public key refused",bad3+anch(5,bad3,st2))
        refuse("nonincreasing anchor sequence",kr3+anch(4,kr3,st2))
        refuse("keyring signature invalid",kr3[:-1]+bytes([kr3[-1]^1])+an5)
        refuse("anchor signature invalid",kr3+an5[:-1]+bytes([an5[-1]^1]))
        refuse("wrong state binding",kr3+anch(5,kr3,st1))
        invalid=st2[:-1]+bytes([st2[-1]^1])
        put(p/S,invalid);put(a/A,anch(4,kr2,invalid))
        try:refuse("old state signature invalid even with valid root binding",kr3+anch(5,kr3,invalid))
        finally:put(p/S,st2);put(a/A,an4)
        target=p/E.DEST[2]/"r25g/pz-core";mode=stat.S_IMODE(target.stat().st_mode)
        target.chmod(0o600)
        try:refuse("active target metadata corrupt",req)
        finally:target.chmod(mode)
        raw=target.read_bytes();target.chmod(0o700);target.write_bytes(raw[:-1]+bytes([raw[-1]^1]));target.chmod(mode)
        try:refuse("active target content corrupt",req)
        finally:target.chmod(0o700);target.write_bytes(raw);target.chmod(mode)
        tree_before=[inv(p/E.DEST[i]) for i in (1,2)]
        state_inode=(p/S).stat().st_ino
        # Real keyring rename EIO (before commit), retry with anchor rename EIO.
        run(SAFE,req,code=1,inject=(316,5))
        require((p/K).read_bytes()==kr2 and (a/A).read_bytes()==an4 and
                pending.read_bytes()==kr3 and (a/P).read_bytes()==an5,"precommit EIO")
        snap(kr2,st2,an4);ok("real keyring rename failure before commit")
        run(SAFE,req,code=1,inject=(316,6))
        require((p/K).read_bytes()==kr3 and (a/A).read_bytes()==an4 and
                (a/P).read_bytes()==an5 and (p/S).stat().st_ino==state_inode,
                "anchor rename EIO")
        snap(kr3,st2,an5,True);ok("real anchor rename failure after safe keyring commit")
        require(run("recover-anchor",an5)==an5,"recovery")
        snap(kr3,st2,an5);ok("safe keyring update recovered; signer A moved to third slot")
        refuse("committed keyring update replay refused",req)
        require(run("core-version")==b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n","Core")
        ok("Core still available with moved key slot")
        st3=state(3,2,1,2,"B");an6=anch(6,kr3,st3)
        require(run("rekey-state",st3+an6)==st3,"rekey")
        kr4=ring(4,[(1,2,"A"),(3,1,"C"),(2,1,"B")]);an7=anch(7,kr4,st3)
        update("safe revoke former signer A after rekey",kr4,st3,an7)
        require(run("core-version")==b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n","Core")
        ok("Core available after safe old-key revoke")
        bad4=ring(5,[(1,2,"A"),(2,2,"B"),(3,1,"C")])
        refuse("new current signer B cannot be revoked despite active C",bad4+anch(8,bad4,st3))
        st4=state(4,1,0,2,"B");an8=anch(8,kr4,st4)
        require(run("rollback",st4+an8)==st4,"rollback")
        st5=state(5,0,0,2,"B");an9=anch(9,kr4,st5)
        require(run("rollback",st5+an9)==st5,"deactivate")
        refuse("inactive state signer B cannot be revoked",bad4+anch(10,bad4,st5))
        st6=state(6,0,0,3,"C");an10=anch(10,kr4,st6)
        require(run("rekey-state",st6+an10)==st6,"inactive rekey")
        an11=anch(11,bad4,st6)
        run(SAFE,bad4+an11,code=1,inject=(1,1))
        snap(bad4,st6,an11)
        require(run("recover-anchor",an11)==an11,"sync")
        ok("inactive safe revoke former B; acknowledgement lost then exact resync")
        require([inv(p/E.DEST[i]) for i in (1,2)]==tree_before,"release tree identity")
        ok("both release trees unchanged")
        # Existing emergency selector is deliberately not silently redefined.
        emergency=ring(6,[(1,2,"A"),(2,2,"B"),(3,2,"C")])
        em_an=anch(12,emergency,st6)
        require(run("keyring-update",emergency+em_an)==emergency,"legacy emergency revoke")
        run("status",code=1);run("snapshot",code=1);run("core-version",code=1)
        ok("legacy emergency revoke still explicit and fail closed")
        refuse("safe operation refuses already revoked state signer",ring(7,[(1,2,"A"),(2,2,"B"),(3,2,"C")])+anch(13,ring(7,[(1,2,"A"),(2,2,"B"),(3,2,"C")]),st6))
    return dict(schema="PZDBES-SAFE-KEYRING-1",status="PASS",
                scope="public laboratory cloud, cooperative locks, process-local EIO",
                inherited_snapshot_checks=inherited["inherited_snapshot_checks"],
                inherited_recovery_checks=inherited["inherited_recovery_checks"],
                inherited_rekey_checks=inherited["rekey_checks"],
                safe_checks=rows)

if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(result,f,indent=2);f.write("\n")
