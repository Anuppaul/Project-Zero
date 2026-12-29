"""Actual native state-key rotation with exact release identity preservation."""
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
HERE=ROOT/"r29g"
spec=importlib.util.spec_from_file_location("frozen_f",ROOT/"r29f/test.py")
F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
E,O=F.E,F.O
NATIVE=HERE/"dbes-transition-rekey"
K,S,A,P=F.K,F.S,F.A,F.P
require=F.require

def main():
    # Complete R29-F replay, including R29-E, against the new ELF.
    F.NATIVE=NATIVE
    inherited=F.main()
    old=json.loads((ROOT/"r29f/observation.json").read_text())
    require(inherited==old,"inherited test groups changed")
    rows=[]
    def ok(name):
        rows.append(name);print("PASS rekey",name,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29g-",dir=ROOT) as td:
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
                        f"{cmd} fault={inject}, exit={r.returncode}, stderr={r.stderr!r}")
                if code:require(not r.stdout,"refusal output")
                return r.stdout
            finally:os.close(ad);os.close(fd)
        def ring(g,entries):
            return O.keyring_record(p,a,g,[(i,s,O.release_public(k)) for i,s,k in entries])
        def anch(seq,kr,st=None,**kw):
            return O.anchor_record(p,a,seq,kr,state=st,**kw)
        def slot(i):
            if not i:return bytes(56)
            st=(p/E.DEST[i]).stat()
            return struct.pack("<QQQ",i,st.st_dev,st.st_ino)+bytes.fromhex(E.PIN[i])
        def state(g,cur,prev=0,ident=1,key="A"):
            return O.state_record(p,g,ident,O.release_signer(key),slot(cur),slot(prev))
        def put(path,data):
            path.write_bytes(data);path.chmod(0o600)
        def inventory(folder):
            return sorted((str(x.relative_to(folder)),x.lstat().st_ino,x.lstat().st_mode,
                           x.lstat().st_size,x.lstat().st_mtime_ns,
                           hashlib.sha256(x.read_bytes()).hexdigest()
                           if stat.S_ISREG(x.lstat().st_mode) else "")
                          for x in folder.rglob("*"))
        def trees():return [inventory(p/E.DEST[i]) for i in (1,2)]
        def both():return (inventory(p),inventory(a))
        def refuse(name,raw,**kw):
            before=both();run("rekey-state",raw,code=1,**kw)
            require(both()==before,"validation refusal mutated files");ok(name)
        def snap(kr,st,an,pending=False):
            flags=1|(2 if st else 0)|(4 if pending else 0)
            expected=struct.pack("<8sIIII",b"PZDBSN01",1,736,flags,0)+kr+(st or bytes(216))+an
            require(run("snapshot")==expected,"snapshot exact")
            require(O.verify_keyring(kr) and O.verify_anchor(an,kr,st),"oracle anchor")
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
        kr=ring(1,[(1,1,"A")]);an=anch(1,kr)
        refuse("empty authority",bytes(408))
        run("rekey-state-extra",bytes(408),code=1);ok("selector suffix refused")
        run("rekey-stat",bytes(408),code=1);ok("selector prefix refused")
        run("rekey-state",bytes(408),code=1,exe=ROOT/"r29f/dbes-transition-recovery");ok("frozen parent lacks selector")
        require(run("keyring-bootstrap",kr+an)==kr,"bootstrap")
        refuse("keyring without state",bytes(408))
        deploy(1);deploy(2);tree_before=trees();ok("actual RC1 and RC2 deployed")
        st1=state(1,1);an2=anch(2,kr,st1)
        require(run("activate",st1+an2)==st1,"activate")
        st2=state(2,2,1);an3=anch(3,kr,st2)
        require(run("upgrade",st2+an3)==st2,"upgrade")
        kr2=ring(2,[(1,1,"A"),(2,1,"B")]);an4=anch(4,kr2,st2)
        require(run("keyring-update",kr2+an4)==kr2,"add B")
        snap(kr2,st2,an4);ok("RC2 active and previous RC1 retained; second signing key")
        key_inode=(p/K).stat().st_ino
        st3=state(3,2,1,2,"B");an5=anch(5,kr2,st3);req=st3+an5
        for name,raw in (("empty request",b""),("truncated request",req[:-1]),
                         ("trailing byte",req+b"x"),("state only",st3)):
            refuse(name,raw)
        refuse("extra argument",req,args=("extra",))
        refuse("aliased authority",req,anchor=p)
        refuse("managed lease held",req,lock="parent")
        refuse("anchor lease held",req,lock="anchor")
        for name,bad in (("same key",state(3,2,1)),
                         ("same generation",state(2,2,1,2,"B")),
                         ("skipped generation",state(4,2,1,2,"B")),
                         ("change current",state(3,1,0,2,"B")),
                         ("remove previous",state(3,2,0,2,"B")),
                         ("deactivate",state(3,0,0,2,"B")),
                         ("unknown signing key",state(3,2,1,3,"C"))):
            refuse(name,bad+anch(5,kr2,bad))
        bad=st3[:-1]+bytes([st3[-1]^1])
        refuse("invalid state signature with valid root binding",bad+anch(5,kr2,bad))
        refuse("invalid anchor signature",st3+an5[:-1]+bytes([an5[-1]^1]))
        refuse("wrong state binding",st3+anch(5,kr2,st2))
        refuse("nonincreasing anchor sequence",st3+anch(4,kr2,st3))
        target=p/E.DEST[2]/"r25g/pz-core";mode=stat.S_IMODE(target.stat().st_mode)
        target.chmod(0o600)
        try:refuse("active target metadata tamper",req)
        finally:target.chmod(mode)
        raw=target.read_bytes();target.chmod(0o700);target.write_bytes(raw[:-1]+bytes([raw[-1]^1]));target.chmod(mode)
        try:refuse("active target content tamper",req)
        finally:target.chmod(0o700);target.write_bytes(raw);target.chmod(mode)
        tree_before=trees()
        # Real managed state rename failure: old state remains current;
        # the inherited transaction stages both authenticated records.
        run("rekey-state",req,code=1,inject=(316,5))
        require((p/S).read_bytes()==st2 and (a/A).read_bytes()==an4 and
                (p/".pz-dbes-active-pending-v1").read_bytes()==st3 and (a/P).read_bytes()==an5,
                "real precommit failure")
        snap(kr2,st2,an4);ok("state rename failure preserves current release")
        # Retry with same request; fault at anchor rename instead, so state
        # has committed and the effective anchor is pending.
        run("rekey-state",req,code=1,inject=(316,6))
        require((p/S).read_bytes()==st3 and (a/A).read_bytes()==an4 and (a/P).read_bytes()==an5,
                "real interrupted rekey")
        snap(kr2,st3,an5,True)
        require(st3[24:152]==st2[24:152] and trees()==tree_before and
                (p/K).stat().st_ino==key_inode,"unchanged release state/profile/keyring")
        ok("retry commits rekey, anchor rename EIO leaves recoverable state")
        require(run("recover-anchor",an5)==an5,"native recover");snap(kr2,st3,an5)
        require(not (a/P).exists() and trees()==tree_before,"recovery tree identity")
        ok("native recovery finalizes rekey")
        refuse("committed rekey replay refused",req)
        require(run("core-version")==b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n","core version")
        ok("native Core remains usable after rekey")
        # Now revoke the old release key without changing installed profile.
        kr3=ring(3,[(1,2,"A"),(2,1,"B")]);an6=anch(6,kr3,st3)
        require(run("keyring-update",kr3+an6)==kr3,"revoke A")
        snap(kr3,st3,an6)
        require(run("core-version")==b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n" and trees()==tree_before,
                "revoke leaves Core usable")
        ok("revoke old signer without upgrade rollback or activation")
        bad=state(4,2,1,1,"A");refuse("revoked former signer",bad+anch(7,kr3,bad))
        st4=state(4,1,0,2,"B");an7=anch(7,kr3,st4)
        require(run("rollback",st4+an7)==st4,"rollback")
        snap(kr3,st4,an7);ok("retained RC1 still rollback target")
        st5=state(5,0,0,2,"B");an8=anch(8,kr3,st5)
        require(run("rollback",st5+an8)==st5,"deactivate")
        kr4=ring(4,[(1,2,"A"),(2,1,"B"),(3,1,"C")]);an9=anch(9,kr4,st5)
        require(run("keyring-update",kr4+an9)==kr4,"add C")
        st6=state(6,0,0,3,"C");an10=anch(10,kr4,st6)
        require(run("rekey-state",st6+an10)==st6,"direct successful inactive rekey")
        snap(kr4,st6,an10);require(st6[24:152]==st5[24:152],"inactive profile changed")
        ok("inactive signed state can rekey with exact acknowledgement")
        run("core-version",code=1);ok("inactive Core remains refused")
        # Another valid state rekey, loss of acknowledgement after commit.
        st7=state(7,0,0,2,"B");an11=anch(11,kr4,st7)
        run("rekey-state",st7+an11,code=1,inject=(1,1))
        snap(kr4,st7,an11)
        require(run("recover-anchor",an11)==an11,"committed resync")
        ok("lost acknowledgement after exact rekey commit; verified by snapshot and resync")
        refuse("lost-ack rekey request replay refused",st7+an11)
        require(trees()==tree_before,"release trees preserved")
        ok("both installed release trees byte and inode identities unchanged")
    return dict(schema="PZDBES-STATE-REKEY-1",status="PASS",
                scope="public lab cloud, process-local EIO, no production authority",
                inherited_snapshot_checks=inherited["inherited_checks"],
                inherited_recovery_checks=inherited["recovery_checks"],
                rekey_checks=rows)

if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(result,f,indent=2);f.write("\n")
