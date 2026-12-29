"""Cloud test harness: real native faults, exact recovery, inherited replay."""
import ctypes
import errno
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
HERE=ROOT/"r29f"
spec=importlib.util.spec_from_file_location("frozen_e",ROOT/"r29e/test.py")
E=importlib.util.module_from_spec(spec);spec.loader.exec_module(E)
O=E.O
NATIVE=HERE/"dbes-transition-recovery"
require=E.require
K,S,A,P=E.KEY,E.STATE,E.ANCHOR,E.PENDING

def fault(n,fd=None):
    """External process-local seccomp EIO fault, no host state change."""
    class Filter(ctypes.Structure):
        _fields_=[("code",ctypes.c_ushort),("jt",ctypes.c_ubyte),
                  ("jf",ctypes.c_ubyte),("k",ctypes.c_uint)]
    class Program(ctypes.Structure):
        _fields_=[("len",ctypes.c_ushort),("filter",ctypes.POINTER(Filter))]
    if fd is None:
        ins=[(0x20,0,0,0),(0x15,0,1,n),
             (0x06,0,0,0x50000|errno.EIO),(0x06,0,0,0x7fff0000)]
    else:
        ins=[(0x20,0,0,0),(0x15,0,3,n),(0x20,0,0,16),(0x15,0,1,fd),
             (0x06,0,0,0x50000|errno.EIO),(0x06,0,0,0x7fff0000)]
    arr=(Filter*len(ins))(*(Filter(*x) for x in ins))
    prog=Program(len(arr),arr);lib=ctypes.CDLL(None,use_errno=True)
    if lib.prctl(38,1,0,0,0)!=0 or lib.prctl(22,2,ctypes.byref(prog),0,0)!=0:
        os._exit(125)

def main():
    # R29-E's complete 34-group public-lab replay against the new executable.
    E.NATIVE=NATIVE
    inherited=E.main()
    require(inherited["checks"]==json.loads((ROOT/"r29e/observation.json").read_text())["checks"],
            "inherited group mismatch")
    rows=[]
    def ok(n):
        rows.append(n);print("PASS recovery",n,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29f-",dir=ROOT) as td:
        base=Path(td);p=base/"managed";a=base/"anchor"
        p.mkdir(mode=0o700);a.mkdir(mode=0o700)
        def run(cmd,raw=b"",code=0,inject=None,lock=None,args=(),anchor=a,exe=NATIVE):
            fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            ad=os.open(anchor,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:
                require((fd,ad)==(3,4),"caller FD placement")
                if lock:fcntl.flock(fd if lock=="parent" else ad,fcntl.LOCK_EX|fcntl.LOCK_NB)
                proc=subprocess.run([str(exe),cmd,*args],input=raw,pass_fds=(fd,ad),
                            capture_output=True,env={},timeout=35,
                            preexec_fn=(lambda:fault(*inject)) if inject else None)
                require(proc.returncode==code and not proc.stderr,
                        f"{cmd} fault={inject} got {proc.returncode}: {proc.stderr!r}")
                if code:require(not proc.stdout,"failure emitted output")
                return proc.stdout
            finally:os.close(ad);os.close(fd)
        def ring(g,entries):
            return O.keyring_record(p,a,g,[(i,s,O.release_public(k)) for i,s,k in entries])
        def anch(seq,kr,st=None):
            return O.anchor_record(p,a,seq,kr,state=st)
        def slot(i):
            if not i:return bytes(56)
            st=(p/E.DEST[i]).stat()
            return struct.pack("<QQQ",i,st.st_dev,st.st_ino)+bytes.fromhex(E.PIN[i])
        def state(g,cur,prev=0,ident=1,key="A"):
            return O.state_record(p,g,ident,O.release_signer(key),slot(cur),slot(prev))
        def inventory(folder):
            return sorted((str(x.relative_to(folder)),x.lstat().st_ino,x.lstat().st_mode,
                           x.lstat().st_size,x.lstat().st_mtime_ns,
                           hashlib.sha256(x.read_bytes()).hexdigest()
                           if stat.S_ISREG(x.lstat().st_mode) else "")
                          for x in folder.rglob("*"))
        def both():return (inventory(p),inventory(a))
        def refuse(n,raw,**kw):
            before=both();run("recover-anchor",raw,code=1,**kw)
            require(both()==before,"refusal changed files");ok(n)
        def check_snapshot(kr,st,an,pending):
            flags=1|(2 if st else 0)|(4 if pending else 0)
            expected=struct.pack("<8sIIII",b"PZDBSN01",1,736,flags,0)+kr+(st or bytes(216))+an
            require(run("snapshot")==expected,"snapshot")
        def recover(n,kr,st,an):
            before=inventory(p)
            inode=(a/P).stat().st_ino if (a/P).exists() else (a/A).stat().st_ino
            require(run("recover-anchor",an)==an,"recovery ACK")
            require(inventory(p)==before and not (a/P).exists() and
                    (a/A).read_bytes()==an and (a/A).stat().st_ino==inode,
                    "rename identity, parent unchanged")
            check_snapshot(kr,st,an,False)
            ok(n)
        def put(path,data):
            path.write_bytes(data);path.chmod(0o600)
        kr=ring(1,[(1,1,"A")]);an=anch(1,kr)
        refuse("empty authority",an)
        run("recover-anchor-extra",an,code=1);ok("selector suffix refused")
        run("recover-ancho",an,code=1);ok("selector prefix refused")
        run("recover-anchor",an,code=1,exe=E.ROOT/"r29e/dbes-transition-snapshot")
        ok("frozen parent lacks selector")
        # Actual R29 native bootstrap, injected anchor rename failure only.
        run("keyring-bootstrap",kr+an,code=1,inject=(316,6))
        require((p/K).read_bytes()==kr and (a/P).read_bytes()==an and not (a/A).exists(),
                "real interrupted bootstrap")
        check_snapshot(kr,None,an,True);ok("real bootstrap stopped before anchor rename")
        for name,raw in (("empty input",b""),("short input",an[:-1]),
                         ("trailing byte",an+b"X"),("wrong signed anchor",anch(2,kr)),
                         ("invalid signature",an[:-1]+bytes([an[-1]^1]))):
            refuse(name,raw)
        refuse("extra argument",an,args=("extra",))
        refuse("aliased authority",an,anchor=p)
        refuse("parent lease held",an,lock="parent")
        refuse("anchor lease held",an,lock="anchor")
        for name,inj in (("file fsync EIO",(74,None)),("parent fsync EIO",(74,5)),
                         ("rename EIO",(316,6))):
            refuse(name,an,inject=inj)
        recover("recover bootstrap no-replace",kr,None,an)
        recover("idempotent committed resync",kr,None,an)
        refuse("committed wrong anchor",anch(2,kr))
        # Stale residue is not silently deleted.
        put(a/P,anch(2,kr));refuse("unselected pending preserved",an);(a/P).unlink()
        # Deploy native RC1, then real interrupted activation with old committed anchor.
        fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
        try:
            bundle=(ROOT/"r28a/dist"/(E.DEST[1]+".tar.gz")).read_bytes()
            require(hashlib.sha256(bundle).hexdigest()==E.PIN[1],"archive pin")
            for cmd,data in (("stage",bundle),("publish",b""),("inspect",b"")):
                q=subprocess.run([str(ROOT/"r28b/dbes-deploy"),cmd],input=data,pass_fds=(fd,),
                                 capture_output=True,env={},timeout=35)
                require(q.returncode==0 and not q.stderr,"native RC1 deploy")
        finally:os.close(fd)
        st=state(1,1);an2=anch(2,kr,st)
        run("activate",st+an2,code=1,inject=(316,6))
        require((p/S).read_bytes()==st and (a/A).read_bytes()==an and (a/P).read_bytes()==an2,
                "real activation interrupted")
        check_snapshot(kr,st,an2,True);ok("real activation stopped before anchor rename")
        # Refuse a corrupted active tree prior to any mutation.
        target=p/E.DEST[1]/"r25g/pz-core";mode=stat.S_IMODE(target.stat().st_mode)
        target.chmod(0o600)
        try:refuse("corrupt active target",an2)
        finally:target.chmod(mode)
        invalid=st[:-1]+bytes([st[-1]^1]);bad=anch(2,kr,invalid)
        put(p/S,invalid);put(a/P,bad)
        try:refuse("root-signed anchor binding invalid release signature",bad)
        finally:put(p/S,st);put(a/P,an2)
        raw=(a/P).read_bytes();put(a/P,raw[:-1]+bytes([raw[-1]^1]))
        try:refuse("bad pending signature",an2)
        finally:put(a/P,raw)
        # Real rename succeeds, final anchor directory fsync fails; retry is
        # idempotent and returns exact signed anchor, not an invented success.
        parent_before=inventory(p);pending_inode=(a/P).stat().st_ino
        run("recover-anchor",an2,code=1,inject=(74,6))
        require(inventory(p)==parent_before and not (a/P).exists() and
                (a/A).stat().st_ino==pending_inode and (a/A).read_bytes()==an2,
                "postrename uncertainty state")
        ok("anchor-directory fsync EIO after real commit")
        recover("retry after postcommit sync EIO",kr,st,an2)
        # Actual interrupted keyring update, then postcommit lost acknowledgement.
        kr2=ring(2,[(1,1,"A"),(2,1,"B")]);an3=anch(3,kr2,st)
        run("keyring-update",kr2+an3,code=1,inject=(316,6))
        require((p/K).read_bytes()==kr2 and (a/A).read_bytes()==an2 and
                (a/P).read_bytes()==an3,"real keyring update interrupted")
        check_snapshot(kr2,st,an3,True);ok("real keyring update stopped before anchor rename")
        parent_before=inventory(p)
        run("recover-anchor",an3,code=1,inject=(1,1))
        require(inventory(p)==parent_before and not (a/P).exists() and
                (a/A).read_bytes()==an3,"lost ACK committed exact")
        ok("write EIO after real commit")
        recover("retry after acknowledgement EIO",kr2,st,an3)
        # Actual interrupted deactivation (signed by new key).
        st2=state(2,0,0,2,"B");an4=anch(4,kr2,st2)
        run("rollback",st2+an4,code=1,inject=(316,6))
        check_snapshot(kr2,st2,an4,True);ok("real rollback stopped before anchor rename")
        recover("recover inactive signed state",kr2,st2,an4)
        run("core-version",code=1);ok("inactive Core still refused")
    return dict(schema="PZDBES-ANCHOR-RECOVERY-1",status="PASS",
                scope="public lab cloud; process-local EIO; no physical durability",
                inherited_checks=inherited["checks"],recovery_checks=rows)

if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(result,f,indent=2);f.write("\n")
