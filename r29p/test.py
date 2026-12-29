"""Native independent anchor, rollback and interrupted two-phase qualification."""
import fcntl,hashlib,importlib.util,json,os,shutil,stat,struct,subprocess,sys,tempfile
from pathlib import Path
from anchor import ROOT,A_PUB,A_BODY,A_N,make_anchor,anchor_signer,make,manifest
from manifest import RELEASE
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
HERE=Path(__file__).resolve().parent
def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
O=load(ROOT/"r29o/test.py","frozen_o");F,E,STATE=O.F,O.E,O.O
require=O.require
B=HERE/"dbes-anchored-trust"
def main():
    inherited=O.main();require(inherited==json.loads((ROOT/"r29o/observation.json").read_text()),"frozen trust regression")
    rows=[]
    def ok(n):rows.append(n);print("PASS anchored trust",n,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29p-",dir=ROOT) as td:
        base=Path(td);iso=base/"isolated";iso.mkdir(mode=0o700)
        exe=iso/B.name;exe.write_bytes(B.read_bytes());exe.chmod(0o500)
        art=iso/"release";art.write_bytes(RELEASE.read_bytes())
        mf=iso/"manifest";proposal=iso/"proposal"
        def root(n):p=base/n;p.mkdir(mode=0o700);return p
        t,a,c,m,s=(root(n) for n in ("trust","distribution-anchor","control","managed","state-anchor"))
        p1=make(1,1,1,None,[(1,"A")]);p2=make(2,1,2,p1,[(1,"A"),(1,"B")])
        p3=make(3,2,2,p2,[(2,"A"),(1,"B")])
        def run(args,files,raw=b"",code=0,inj=None,lock=None,env=None,extra=False):
            fds=[]
            try:
                for p in files:fds.append(os.open(p,os.O_RDONLY|os.O_NOFOLLOW))
                if extra:fds.append(os.open("/dev/null",os.O_RDONLY))
                require(fds==list(range(3,3+len(fds))),"caller descriptor ABI")
                if lock is not None:fcntl.flock(fds[lock],fcntl.LOCK_EX|fcntl.LOCK_NB)
                q=subprocess.run([str(exe),*args],pass_fds=tuple(fds),input=raw,cwd=iso,
                                 env={} if env is None else env,capture_output=True,timeout=45,
                                 preexec_fn=(lambda:F.fault(*inj)) if inj else None)
                require(q.returncode==code and not q.stderr,f"{args}/{inj}: {q.returncode} {q.stderr!r}")
                if code:require(not q.stdout,"refusal acknowledged")
                return q.stdout
            finally:
                for fd in reversed(fds):os.close(fd)
        def admin(cmd,t=t,a=a,record=None,**kw):
            files=(t,a)
            if record is not None:proposal.write_bytes(record);files+=(proposal,)
            return run([cmd],files,**kw)
        def verify(b,t=t,a=a,**kw):
            mf.write_bytes(b);return run(["verify"],(art,mf,t,a),**kw)
        def exec_release(args,raw=b"",dirs=(m,),signed=None,**kw):
            mf.write_bytes(signed if signed is not None else manifest(2,"B"))
            return run(["run",*args],(art,mf,t,a,*dirs),raw,**kw)
        def inv(d):
            return sorted((str(p.relative_to(d)),p.lstat().st_ino,p.lstat().st_mode,p.lstat().st_size,p.lstat().st_mtime_ns,
                           hashlib.sha256(p.read_bytes()).hexdigest() if stat.S_ISREG(p.lstat().st_mode) else os.readlink(p) if stat.S_ISLNK(p.lstat().st_mode) else "")
                          for p in d.rglob("*"))
        def refuse(label,cmd,record=None,t=t,a=a,**kw):
            before=(inv(t),inv(a));admin(cmd,t,a,record,code=1,**kw)
            require((inv(t),inv(a))==before,"refusal mutated authorities");ok(label)
        def reject(label,b,t=t,a=a):
            before=(inv(t),inv(a));verify(b,t,a,code=1);require((inv(t),inv(a))==before,"verify mutated");ok(label)
        def resign(b):return bytes(b)+anchor_signer().sign(bytes(b))
        def pair(n):return root(n+"-trust"),root(n+"-anchor")
        reject("both empty fail closed",manifest(1,"A"))
        refuse("same-directory trust/anchor alias refused","trust-init",p1,t=t,a=t)
        refuse("missing initial journal prevents anchor advance","anchor-advance",make_anchor(t,a,p1))
        refuse("trust lock contention","trust-init",p1,lock=0)
        refuse("independent anchor lock contention","trust-init",p1,lock=1)
        require(admin("trust-init",record=p1)==p1,"policy init")
        reject("unanchored initial policy cannot authorize",manifest(1,"A"))
        refuse("next trust epoch blocked before anchor","trust-update",p2)
        a1=make_anchor(t,a,p1);Ed25519PublicKey.from_public_bytes(A_PUB).verify(a1[A_BODY:],a1[:A_BODY])
        ok("independent anchor Ed25519 oracle")
        bad=bytearray(a1);bad[-1]^=1;refuse("invalid anchor signature refused","anchor-advance",bad)
        for label,off in (("epoch",16),("trust device",24),("trust inode",32),("anchor device",40),("anchor inode",48),
                          ("policy digest",56),("floor",88),("ceiling",96),("previous anchor digest",104),("reserved",136)):
            b=bytearray(a1[:A_BODY]);b[off]^=1;refuse("correctly signed wrong "+label,"anchor-advance",resign(b))
        foreign=root("foreign-anchor")
        refuse("root signed anchor for different directory refused","anchor-advance",make_anchor(t,foreign,p1))
        require(admin("anchor-advance",record=a1)==a1 and admin("anchor-status")==a1 and admin("trust-status")==p1,"anchor init")
        require(verify(manifest(1,"A"))==manifest(1,"A"),"init verify")
        ok("matching independent anchor authorizes generation one")
        refuse("duplicate anchor epoch refused","anchor-advance",a1)
        require(admin("trust-update",record=p2)==p2,"update")
        reject("policy ahead of anchor blocks old and new release",manifest(1,"A"))
        reject("policy ahead blocks new delegate",manifest(2,"B"))
        refuse("additional policy epoch blocked during transition","trust-update",p3)
        a2=make_anchor(t,a,p2,a1)
        refuse("anchor predecessor mismatch refused","anchor-advance",make_anchor(t,a,p2,None))
        require(admin("anchor-advance",record=a2)==a2 and verify(manifest(2,"B"))==manifest(2,"B"),"anchor rotate")
        ok("independently anchored signing key rotation")
        require(admin("trust-update",record=p3)==p3,"revocation policy")
        a3=make_anchor(t,a,p3,a2)
        require(admin("anchor-advance",record=a3)==a3,"anchor revoke")
        reject("anchored revocation refuses A",manifest(2,"A"))
        reject("anchored floor refuses gen1 from active B",manifest(1,"B"))
        require(verify(manifest(2,"B"))==manifest(2,"B"),"current anchor")
        ok("anchored floor and active B accepted")
        # Exact old signed policy suffix removed while independent anchor stays.
        saved=base/"saved-policy3";(t/".distribution.3").rename(saved)
        reject("journal valid suffix rollback detected",manifest(2,"A"))
        (t/".distribution.2").rename(base/"saved-policy2")
        reject("whole earlier valid journal rejected against latest anchor",manifest(1,"A"))
        (base/"saved-policy2").rename(t/".distribution.2");saved.rename(t/".distribution.3")
        # Same epoch, same directory, valid root signature but different policy branch.
        orig=(t/".distribution.3").read_bytes();fork=make(3,1,3,p2,[(1,"A"),(1,"B")])
        (t/".distribution.3").write_bytes(fork)
        reject("root-signed same-epoch policy fork detected by anchor digest",manifest(1,"A"))
        (t/".distribution.3").write_bytes(orig)
        # Copied directory has distinct inode, despite byte-identical signed records.
        tc=root("copied-trust");ac=root("copied-anchor")
        for p in t.iterdir():shutil.copy2(p,tc/p.name)
        for p in a.iterdir():shutil.copy2(p,ac/p.name)
        reject("copied trust directory binding refused",manifest(2,"B"),t=tc)
        reject("copied anchor directory binding refused",manifest(2,"B"),a=ac)
        reject("both copied directories binding refused",manifest(2,"B"),t=tc,a=ac)
        # Anchor tail rollback alone blocks execution until exact signed repair.
        saved=base/"saved-anchor3";(a/".anchor.3").rename(saved)
        reject("anchor rollback alone blocks execution",manifest(2,"B"))
        require(admin("anchor-advance",record=a3)==a3 and admin("anchor-status")==a3,"repair")
        require(saved.read_bytes()==a3,"retained old anchor")
        ok("exact signed anchor replay only to missing next epoch")
        path=a/".anchor.2";saved2=base/"saved-anchor2";path.rename(saved2)
        reject("anchor interior gap refused",manifest(2,"B"))
        path.symlink_to(saved2);reject("anchor symlink refused",manifest(2,"B"))
        path.unlink();saved2.rename(path)
        path.chmod(0o644);reject("anchor wrong mode refused",manifest(2,"B"));path.chmod(0o600)
        raw=path.read_bytes();path.write_bytes(raw[:-1]+bytes([raw[-1]^1]));reject("anchor signature tamper refused",manifest(2,"B"));path.write_bytes(raw)
        hard=base/"anchor-hardlink";os.link(path,hard);reject("anchor multiple links refused",manifest(2,"B"));hard.unlink()
        # Actual anchored authenticated run and separate signed state lifecycle.
        before=inv(m);exec_release(["rc1","stage"],signed=manifest(1,"A"),code=1);require(inv(m)==before,"old run changed")
        ok("anchored downgrade refused actual install")
        for i in (1,2):
            require(exec_release(["rc"+str(i),"stage"]).startswith(b"STAGED ") and exec_release(["rc"+str(i),"publish"]).startswith(b"PUBLISHED "),"deploy")
            ok("anchored rotated-key RC"+str(i)+" install")
        require(exec_release(["bootstrap","install"],dirs=(c,))==b"","bootstrap")
        def launch(cmd,raw=b""):return exec_release(["bootstrap","launch",cmd],raw,dirs=(c,m,s))
        kr=STATE.keyring_record(m,s,1,[(1,1,STATE.release_public("A"))]);an=STATE.anchor_record(m,s,1,kr)
        require(launch("keyring-bootstrap",kr+an)==kr,"keyring")
        def slot(i):
            if not i:return bytes(56)
            st=(m/E.DEST[i]).stat();return struct.pack("<QQQ",i,st.st_dev,st.st_ino)+bytes.fromhex(E.PIN[i])
        def state(g,cur,prev=0):return STATE.state_record(m,g,1,STATE.release_signer("A"),slot(cur),slot(prev))
        st1=state(1,1);an2=STATE.anchor_record(m,s,2,kr,state=st1)
        require(launch("activate",st1+an2)==st1,"activate")
        st2=state(2,2,1);an3=STATE.anchor_record(m,s,3,kr,state=st2)
        require(launch("upgrade",st2+an3)==st2 and launch("core-version")==b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n","upgrade/core")
        st3=state(3,1);an4=STATE.anchor_record(m,s,4,kr,state=st3)
        require(launch("rollback",st3+an4)==st3,"rollback")
        ok("independently anchored authenticated signed lifecycle and Core")
        # Actual dual-directory interruption tests.
        t2,a2d=pair("trust-fault")
        admin("trust-init",t2,a2d,p1,code=1,inj=(316,6))
        require((t2/".distribution.pending").read_bytes()==p1,"pending policy")
        reject("interrupted policy publication blocks execution",manifest(1,"A"),t2,a2d)
        require(admin("trust-recover",t2,a2d)==p1,"recover policy")
        aa=make_anchor(t2,a2d,p1)
        admin("anchor-advance",t2,a2d,aa,code=1,inj=(316,7))
        require((a2d/".anchor.pending").read_bytes()==aa,"anchor pending")
        reject("interrupted anchor rename blocks execution",manifest(1,"A"),t2,a2d)
        require(admin("anchor-recover",t2,a2d)==aa and verify(manifest(1,"A"),t2,a2d)==manifest(1,"A"),"recover anchor")
        ok("two-domain policy and anchor pending recovery")
        t3,a3d=pair("anchor-partial");admin("trust-init",t3,a3d,p1);aa=make_anchor(t3,a3d,p1)
        admin("anchor-advance",t3,a3d,aa,code=1,inj=(1,8))
        require((a3d/".anchor.pending").stat().st_size==0,"partial anchor")
        refuse("partial anchor cannot recover","anchor-recover",t=t3,a=a3d)
        require(admin("anchor-quarantine",t3,a3d)==b"QUARANTINED\n" and (a3d/".anchor.quarantine").stat().st_size==0,"quarantine")
        require(admin("anchor-advance",t3,a3d,aa)==aa,"fresh anchor")
        ok("partial anchor retained, exact new anchor published")
        t4,a4d=pair("anchor-uncertain");admin("trust-init",t4,a4d,p1);aa=make_anchor(t4,a4d,p1)
        admin("anchor-advance",t4,a4d,aa,code=1,inj=(74,7))
        require(admin("anchor-status",t4,a4d)==aa and not (a4d/".anchor.pending").exists(),"committed uncertain anchor")
        require(admin("anchor-sync",t4,a4d)==aa and admin("trust-sync",t4,a4d)==p1,"resync")
        ok("anchor postcommit sync EIO and exact two-directory resync")
        # A separate real filesystem for anchor authority, no physical claims.
        with tempfile.TemporaryDirectory(prefix="pz-r29p-",dir="/dev/shm") as ram:
            ta=root("mixed-trust");ad=Path(ram);require(ta.stat().st_dev!=ad.stat().st_dev,"separate device")
            require(admin("trust-init",ta,ad,p1)==p1,"mixed trust");ab=make_anchor(ta,ad,p1)
            require(admin("anchor-advance",ta,ad,ab)==ab and verify(manifest(1,"A"),ta,ad)==manifest(1,"A"),"mixed anchor")
            require(admin("trust-update",ta,ad,p2)==p2,"mixed rotate");ab2=make_anchor(ta,ad,p2,ab)
            require(admin("anchor-advance",ta,ad,ab2)==ab2 and verify(manifest(2,"B"),ta,ad)==manifest(2,"B"),"mixed verify")
            ok("real ext4 trust and tmpfs independent anchor rotation")
        require(exe.read_bytes()==B.read_bytes() and art.read_bytes()==RELEASE.read_bytes(),"exact artifacts")
        ok("native gate and release exact after tests")
    return dict(schema="PZDBES-ANCHORED-DISTRIBUTION-1",status="PASS",scope="public lab; independently retained signed directory-bound anchor journal",
                inherited_checks=inherited["inherited_checks"]+len(inherited["trust_checks"]),anchor_checks=rows)
if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(result,f,indent=2);f.write("\n")
