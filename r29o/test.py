"""Actual native distribution trust transitions, refusal and authenticated run."""
import fcntl,hashlib,importlib.util,json,os,stat,struct,subprocess,sys,tempfile
from pathlib import Path
from policy import ROOT,ROOT_PUB,P_BODY,P_N,make,manifest,signer,public
from manifest import RELEASE
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
HERE=Path(__file__).resolve().parent
def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
N=load(ROOT/"r29n/test.py","frozen_n");F,E,O=N.F,N.E,N.O
require=N.require
B=HERE/"dbes-dist-trust"
def main():
    inherited=N.main()
    require(inherited==json.loads((ROOT/"r29n/observation.json").read_text()),"frozen execution regression")
    rows=[]
    def ok(n):rows.append(n);print("PASS distribution trust",n,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29o-",dir=ROOT) as td:
        base=Path(td);iso=base/"isolated";iso.mkdir(mode=0o700)
        exe=iso/B.name;exe.write_bytes(B.read_bytes());exe.chmod(0o500)
        art=iso/"release";art.write_bytes(RELEASE.read_bytes())
        mf=iso/"manifest";proposal=iso/"proposal"
        def root(n):p=base/n;p.mkdir(mode=0o700);return p
        t,c,m,a=(root(n) for n in ("trust","control","managed","anchor"))
        p1=make(1,1,1,None,[(1,"A")]);p2=make(2,1,2,p1,[(1,"A"),(1,"B")])
        p3=make(3,2,2,p2,[(2,"A"),(1,"B")]);p4=make(4,2,3,p3,[(2,"A"),(1,"B"),(1,"C")])
        p5=make(5,3,3,p4,[(2,"A"),(2,"B"),(1,"C")])
        for p in (p1,p2,p3,p4,p5):Ed25519PublicKey.from_public_bytes(ROOT_PUB).verify(p[P_BODY:],p[:P_BODY])
        require(p1==(HERE/"initial.policy").read_bytes(),"initial exact")
        ok("independent root signature oracle")
        def run(args,files,raw=b"",code=0,inj=None,lock=False,env=None,extra=False):
            fds=[]
            try:
                for p in files:fds.append(os.open(p,os.O_RDONLY|os.O_NOFOLLOW))
                if extra:fds.append(os.open("/dev/null",os.O_RDONLY))
                require(fds==list(range(3,3+len(fds))),"caller FDs")
                if lock:fcntl.flock(fds[0],fcntl.LOCK_EX|fcntl.LOCK_NB)
                q=subprocess.run([str(exe),*args],pass_fds=tuple(fds),input=raw,env={} if env is None else env,
                                 capture_output=True,cwd=iso,timeout=45,preexec_fn=(lambda:F.fault(*inj)) if inj else None)
                require(q.returncode==code and not q.stderr,f"{args} / {inj}: {q.returncode} {q.stderr!r}")
                if code:require(not q.stdout,"refusal output")
                return q.stdout
            finally:
                for fd in reversed(fds):os.close(fd)
        def admin(cmd,d=t,record=None,**kw):
            if record is not None:proposal.write_bytes(record);files=(d,proposal)
            else:files=(d,)
            return run([cmd],files,**kw)
        def verify(raw,d=t,**kw):
            mf.write_bytes(raw);return run(["verify"],(art,mf,d),**kw)
        def exec_release(args,raw=b"",dirs=(m,),signed=None,**kw):
            mf.write_bytes(signed if signed is not None else manifest(3,"C"))
            return run(["run",*args],(art,mf,t,*dirs),raw,**kw)
        def inv(d):
            return sorted((str(p.relative_to(d)),p.lstat().st_ino,p.lstat().st_mode,p.lstat().st_size,p.lstat().st_mtime_ns,
                           hashlib.sha256(p.read_bytes()).hexdigest() if stat.S_ISREG(p.lstat().st_mode) else "")
                          for p in d.rglob("*"))
        def refuse_policy(label,record,cmd="trust-update",d=t,**kw):
            before=inv(d);admin(cmd,d,record,code=1,**kw);require(inv(d)==before,"policy mutation on refusal");ok(label)
        def refuse_manifest(label,b,d=t):
            before=inv(d);verify(b,d,code=1);require(inv(d)==before,"verification mutation");ok(label)
        def resign(body):return bytes(body)+signer("root").sign(bytes(body))
        refuse_manifest("uninitialized trust refuses manifest",manifest(1,"A"))
        refuse_policy("initial epoch cannot be skipped",p2,"trust-init")
        bad=bytearray(p1);bad[-1]^=1;refuse_policy("invalid root signature",bad,"trust-init")
        require(admin("trust-init",record=p1)==p1 and admin("trust-status")==p1,"init")
        ok("native policy initialization and exact status")
        refuse_policy("duplicate initialization refused",p1,"trust-init")
        refuse_policy("replayed policy epoch refused",p1)
        require(verify((ROOT/"r29m/release.manifest").read_bytes())==(ROOT/"r29m/release.manifest").read_bytes(),"legacy lab signer")
        ok("root delegate A authorizes exact generation one")
        refuse_manifest("untrusted B key refused",manifest(1,"B"))
        refuse_manifest("unsigned future generation refused",manifest(2,"A"))
        refuse_policy("policy epoch gap refused",p3)
        refuse_policy("wrong predecessor hash refused",make(2,1,2,b"wrong",[(1,"A"),(1,"B")]))
        refuse_policy("active key removed without tombstone refused",make(2,1,2,p1,[(1,"B")]))
        refuse_policy("duplicate delegate rejected",make(2,1,2,p1,[(1,"A"),(1,"A")]))
        refuse_policy("no active delegate rejected",make(2,1,2,p1,[(2,"A")]))
        refuse_policy("parent lock contention",p2,lock=True)
        require(admin("trust-update",record=p2)==p2 and admin("trust-status")==p2,"rotate")
        ok("native append-only policy epoch two adds B")
        require(verify(manifest(2,"B"))==manifest(2,"B") and verify(manifest(1,"A"))==manifest(1,"A"),"overlap")
        ok("active A/B overlap during rotation")
        refuse_policy("new key cannot begin revoked",make(3,2,2,p2,[(1,"A"),(1,"B"),(2,"C")]))
        refuse_policy("generation ceiling regression",make(3,1,1,p2,[(1,"A"),(1,"B")]))
        require(admin("trust-update",record=p3)==p3,"revoke")
        ok("root revokes A and raises minimum generation to two")
        refuse_manifest("revoked A cannot sign current generation",manifest(2,"A"))
        refuse_manifest("active B cannot authorize lower generation",manifest(1,"B"))
        refuse_manifest("active B cannot exceed root ceiling",manifest(3,"B"))
        require(verify(manifest(2,"B"))==manifest(2,"B"),"current")
        ok("active B current generation accepted")
        refuse_policy("revoked A cannot reactivate",make(4,2,3,p3,[(1,"A"),(1,"B")]))
        refuse_policy("minimum generation cannot regress",make(4,1,3,p3,[(2,"A"),(1,"B")]))
        refuse_policy("prior delegate cannot disappear",make(4,2,3,p3,[(2,"A")]))
        refuse_policy("root-signed range inversion rejected",make(4,4,3,p3,[(2,"A"),(1,"B")]))
        b=bytearray(p4[:P_BODY]);struct.pack_into("<Q",b,72,1)
        refuse_policy("root-signed reserved field refused",resign(b))
        b=bytearray(p4[:P_BODY]);b[80+8]^=1
        refuse_policy("root-signed incorrect key ID refused",resign(b))
        require(admin("trust-update",record=p4)==p4,"C add")
        require(verify(manifest(3,"C"))==manifest(3,"C"),"C")
        ok("third delegate C active at authorized generation three")
        require(admin("trust-update",record=p5)==p5,"B revoke")
        refuse_manifest("revoked B refused",manifest(3,"B"))
        refuse_manifest("C generation two below floor refused",manifest(2,"C"))
        require(verify(manifest(3,"C"))==manifest(3,"C"),"final")
        ok("C only active at generation three")
        # Signed alternate release metadata still forbidden.
        b=bytearray(manifest(3,"C")[:544]);b[48]^=1
        refuse_manifest("authorized delegate cannot widen frozen artifact profile",bytes(b)+signer("C").sign(bytes(b)))
        require(sorted(x.name for x in t.iterdir())==[f".distribution.{i}" for i in range(1,6)],"append-only")
        require(all((t/f".distribution.{i}").read_bytes()==p for i,p in enumerate((p1,p2,p3,p4,p5),1)),"history exact")
        ok("append-only signed history retained byte-identical")
        # Actual authenticated deployment/installed signed state under rotated key.
        before=(inv(m),inv(c))
        exec_release(["rc1","stage"],signed=manifest(2,"B"),code=1)
        require((inv(m),inv(c))==before,"revoked run mutated")
        ok("revoked/old manifest blocks actual native installation")
        for i in (1,2):
            require(exec_release(["rc"+str(i),"stage"]).startswith(b"STAGED ") and exec_release(["rc"+str(i),"publish"]).startswith(b"PUBLISHED "),"deploy")
            ok("rotated delegate authenticated RC"+str(i)+" deployment")
        require(exec_release(["bootstrap","install"],dirs=(c,))==b"","bootstrap")
        def launch(cmd,raw=b""):return exec_release(["bootstrap","launch",cmd],raw,dirs=(c,m,a))
        kr=O.keyring_record(m,a,1,[(1,1,O.release_public("A"))])
        an=O.anchor_record(m,a,1,kr)
        require(launch("keyring-bootstrap",kr+an)==kr,"keyring")
        def slot(i):
            if not i:return bytes(56)
            st=(m/E.DEST[i]).stat();return struct.pack("<QQQ",i,st.st_dev,st.st_ino)+bytes.fromhex(E.PIN[i])
        def state(g,cur,prev=0):return O.state_record(m,g,1,O.release_signer("A"),slot(cur),slot(prev))
        s1=state(1,1);a2=O.anchor_record(m,a,2,kr,state=s1)
        require(launch("activate",s1+a2)==s1,"activate")
        s2=state(2,2,1);a3=O.anchor_record(m,a,3,kr,state=s2)
        require(launch("upgrade",s2+a3)==s2,"upgrade")
        require(launch("core-version")==b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n","core")
        s3=state(3,1);a4=O.anchor_record(m,a,4,kr,state=s3)
        require(launch("rollback",s3+a4)==s3,"rollback")
        ok("rotated distribution key authorizes separate signed DBES lifecycle")
        # A fixed journal bound is enforced, no wrap or overwrite.
        last=p5
        for i in range(6,9):
            p=make(i,3,3,last,[(2,"A"),(2,"B"),(1,"C")]);require(admin("trust-update",record=p)==p,"capacity");last=p
        refuse_policy("bounded journal refuses ninth epoch",make(9,3,3,last,[(2,"A"),(2,"B"),(1,"C")]))
        require(admin("trust-status")==last,"max status");ok("eight epochs validated end-to-end")
        # Removing a middle record/giving unsafe or altered policy refuses.
        path=t/".distribution.3";saved=base/"saved";path.rename(saved)
        refuse_manifest("journal gap refuses release",manifest(3,"C"))
        path.symlink_to(saved);refuse_manifest("journal symlink refuses release",manifest(3,"C"))
        path.unlink();saved.rename(path)
        path.chmod(0o644);refuse_manifest("journal wrong mode refuses release",manifest(3,"C"));path.chmod(0o600)
        raw=path.read_bytes();path.write_bytes(raw[:-1]+bytes([raw[-1]^1]));refuse_manifest("journal signature corruption refuses",manifest(3,"C"));path.write_bytes(raw)
        # Actual fault-recovery cases on isolated fresh journals.
        for label,inj in (("file-sync",(74,6)),("rename",(316,5))):
            d=root(label);admin("trust-init",d,p1,code=1,inj=inj)
            require((d/".distribution.pending").read_bytes()==p1,"pending full")
            refuse_manifest(label+" pending refuses authorization",manifest(1,"A"),d)
            require(admin("trust-recover",d)==p1 and admin("trust-status",d)==p1,"recover")
            ok(label+" exact pending recovery")
        d=root("partial");admin("trust-init",d,p1,code=1,inj=(1,6))
        require((d/".distribution.pending").stat().st_size==0,"partial pending")
        before=inv(d);admin("trust-recover",d,code=1);require(inv(d)==before,"partial recover")
        require(admin("trust-quarantine",d)==b"QUARANTINED\n" and (d/".distribution.quarantine").stat().st_size==0,"quarantine")
        require(admin("trust-init",d,p1)==p1,"fresh init")
        ok("partial pending preserved and fresh initialization")
        d=root("postcommit");admin("trust-init",d,p1,code=1,inj=(74,5))
        require(admin("trust-status",d)==p1 and not (d/".distribution.pending").exists(),"uncertain commit")
        ok("postcommit parent sync failure exact committed journal")
        before=inv(d);admin("trust-sync",d,code=1,inj=(74,None));require(inv(d)==before,"sync failure changed journal")
        require(admin("trust-sync",d)==p1 and inv(d)==before,"exact trust journal resync")
        ok("actual journal resync after uncertain publication")
        admin("trust-update",d,p2,code=1,inj=(316,5))
        require((d/".distribution.1").read_bytes()==p1 and (d/".distribution.pending").read_bytes()==p2,"update pending")
        refuse_manifest("interrupted rotation blocks authorization",manifest(1,"A"),d)
        require(admin("trust-recover",d)==p2 and admin("trust-status",d)==p2,"rotation recovered")
        ok("interrupted root policy rotation recovery")
        require(verify(manifest(1,"A"),d)==manifest(1,"A"),"committed verification")
        with tempfile.TemporaryDirectory(prefix="pz-r29o-",dir="/dev/shm") as ram:
            d=Path(ram);require(d.stat().st_dev!=t.stat().st_dev,"tmpfs")
            require(admin("trust-init",d,p1)==p1 and admin("trust-update",d,p2)==p2 and verify(manifest(2,"B"),d)==manifest(2,"B"),"tmpfs")
            ok("real tmpfs trust journal and rotation")
        require(exe.read_bytes()==B.read_bytes() and art.read_bytes()==RELEASE.read_bytes(),"exact artifacts")
        ok("native gate and release bytes unchanged")
    return dict(schema="PZDBES-DISTRIBUTION-TRUST-1",status="PASS",scope="public lab; cooperative append-only bounded signed journal",
                inherited_checks=inherited["inherited_checks"]+len(inherited["execution_checks"]),trust_checks=rows)
if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(result,f,indent=2);f.write("\n")
