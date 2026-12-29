"""Real native authentication gate negatives and frozen release lifecycle replay."""
import hashlib,importlib.util,json,os,stat,struct,subprocess,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from manifest import PUB,KEY_ID,N,BODY,MANIFEST,ROOT,RELEASE,PARTS,profile
from make_fixture import signer
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("frozen_l",ROOT/"r29l/test.py")
L=importlib.util.module_from_spec(spec);spec.loader.exec_module(L)
F=L.F;require=L.require
B=HERE/"dbes-release-auth"

def main():
    inherited=L.main()
    require(inherited==json.loads((ROOT/"r29l/observation.json").read_text()),"frozen lifecycle drift")
    rows=[]
    def ok(n):rows.append(n);print("PASS auth",n,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29m-",dir=ROOT) as td:
        base=Path(td)
        exe=base/B.name;exe.write_bytes(B.read_bytes());exe.chmod(0o500)
        artifact=base/"candidate";artifact.write_bytes(RELEASE.read_bytes())
        mf=base/"manifest";mf.write_bytes((HERE/"release.manifest").read_bytes())
        original=artifact.read_bytes();valid=mf.read_bytes()
        require(len(original)==N and len(valid)==MANIFEST,"fixture sizes")
        # Independent unpack of exact manifest and exact captured bytes.
        header=struct.unpack_from("<8sIIQQIIII32s16s",valid)
        require(header==(b"PZREL001",1,96,N,1,8,1,1,0,hashlib.sha256(original).digest(),KEY_ID),"header")
        Ed25519PublicKey.from_public_bytes(PUB).verify(valid[BODY:],valid[:BODY])
        off=0
        for i in range(8):
            ident,kind,at,n,digest=struct.unpack_from("<IIQQ32s",valid,96+56*i)
            require(ident==i+1 and at==off and n==PARTS[i][1] and kind==PARTS[i][2] and
                    digest==hashlib.sha256(original[at:at+n]).digest(),"independent segment")
            off+=n
        require(off==N,"partition complete");ok("independent signature and complete segment partition")
        def run(code=0,args=("verify",),paths=(artifact,mf),flags=(os.O_RDONLY,os.O_RDONLY),inj=None,env=None,offset=False,extra=False):
            fds=[]
            try:
                for p,fl in zip(paths,flags):
                    fd=os.open(p,fl|os.O_NOFOLLOW)
                    fds.append(fd)
                    if offset:os.lseek(fd,17,os.SEEK_SET)
                if extra:fds.append(os.open("/dev/null",os.O_RDONLY))
                require(fds==list(range(3,3+len(fds))),"FD ABI")
                p=subprocess.run([str(exe),*args],pass_fds=tuple(fds),input=b"",cwd=base,
                                 env={} if env is None else env,capture_output=True,timeout=25,
                                 preexec_fn=(lambda:F.fault(*inj)) if inj else None)
                require((p.returncode,p.stderr)==(code,b""),f"{args}/{inj}: {p.returncode} {p.stderr!r}")
                require(p.stdout==(valid if code==0 else b""),"exact receipt or no success")
                if offset:require(all(os.lseek(fd,0,os.SEEK_CUR)==17 for fd in fds),"caller offset changed")
                return p.stdout
            finally:
                for fd in reversed(fds):os.close(fd)
        def snapshot(p):
            s=p.stat()
            return (s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,hashlib.sha256(p.read_bytes()).digest())
        def refuse(label,code=1,**kw):
            before=(snapshot(artifact),snapshot(mf))
            run(code=code,**kw)
            require((snapshot(artifact),snapshot(mf))==before,"verification mutated input")
            ok(label)
        def artifact_case(label,raw):
            artifact.write_bytes(raw)
            refuse(label)
            artifact.write_bytes(original)
        def manifest_case(label,raw):
            mf.write_bytes(raw)
            refuse(label)
            mf.write_bytes(valid)
        before=(snapshot(artifact),snapshot(mf))
        require(run()==valid and (snapshot(artifact),snapshot(mf))==before,"read-only")
        ok("isolated offline verification exact 608-byte report")
        run(offset=True);ok("pread preserves shared caller offsets")
        run(env={"LD_PRELOAD":"/no/such/pz.so","LD_LIBRARY_PATH":"/invalid","LD_AUDIT":"/no/audit.so"},extra=True)
        ok("static entry clears hostile loader environment and extra FD")
        for args in ((),("wrong",),("verify","extra"),("verifyx",)):
            refuse("exact selector "+repr(args),args=args)
        refuse("missing release and manifest FDs",paths=())
        refuse("missing manifest FD",paths=(artifact,))
        refuse("O_PATH release refused",flags=(os.O_PATH,os.O_RDONLY))
        refuse("O_PATH manifest refused",flags=(os.O_RDONLY,os.O_PATH))
        refuse("write-only release refused",flags=(os.O_WRONLY,os.O_RDONLY))
        refuse("write-only manifest refused",flags=(os.O_RDONLY,os.O_WRONLY))
        refuse("directory release refused",paths=(base,mf))
        refuse("directory manifest refused",paths=(artifact,base))
        refuse("nonregular release refused",paths=("/dev/null",mf))
        refuse("nonregular manifest refused",paths=(artifact,"/dev/null"))
        refuse("swapped descriptors refused",paths=(mf,artifact))
        for label,inj,code in (("FD admission",(72,3),1),("close extra FDs",(436,5),4),
            ("checker memfd",(319,None),4),("checker write",(1,5),4),("checker execute mode",(91,5),4),
            ("checker seals",(72,5),4),("checker execveat",(322,5),4),
            ("manifest fstat",(5,4),1),("manifest pread",(17,4),1),
            ("release fstat",(5,3),1),("release pread",(17,3),1)):
            refuse(label+" EIO fails closed",code=code,inj=inj)
        artifact_case("empty release refused",b"")
        artifact_case("truncated release refused",original[:-1])
        artifact_case("trailing release byte refused",original+b"x")
        off=0
        for i,(_,n,_) in enumerate(PARTS,1):
            for label,at in (("first",off),("last",off+n-1)):
                b=bytearray(original);b[at]^=1
                artifact_case(f"segment {i} {label} byte alteration refused",bytes(b))
            off+=n
        manifest_case("empty manifest refused",b"")
        manifest_case("truncated manifest refused",valid[:-1])
        manifest_case("trailing manifest byte refused",valid+b"x")
        for pos in (BODY,BODY+63):
            b=bytearray(valid);b[pos]^=1
            manifest_case(f"signature byte {pos-BODY} altered",bytes(b))
        b=bytearray(valid);b[48]^=1
        manifest_case("unsigned digest change refused",bytes(b))
        wrong=Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"PUBLIC DIFFERENT TEST IDENTITY").digest())
        manifest_case("valid signature under wrong root refused",valid[:BODY]+wrong.sign(valid[:BODY]))
        k=signer()
        # Even authentic laboratory signatures cannot widen this frozen profile.
        fields=(("magic",0),("schema",8),("header length",12),("release size",16),
                ("generation",24),("segment count",32),("lab flag",36),("target architecture",40),
                ("reserved word",44),("whole digest",48),("root key ID",80),
                ("component ID",96),("component kind",100),("component offset",104),
                ("component length",112),("component digest",120))
        for label,at in fields:
            body=bytearray(valid[:BODY]);body[at]^=1
            signed=bytes(body)+k.sign(body)
            Ed25519PublicKey.from_public_bytes(PUB).verify(signed[BODY:],signed[:BODY])
            manifest_case("correctly re-signed wrong "+label+" refused",signed)
        body=bytearray(valid[:BODY]);body[96:208]=body[152:208]+body[96:152]
        manifest_case("correctly re-signed reordered components refused",bytes(body)+k.sign(body))
        raw=bytearray(original);raw[-1]^=1
        body=bytearray(valid[:BODY]);body[48:80]=hashlib.sha256(raw).digest()
        last=96+56*7;at,n=struct.unpack_from("<QQ",body,last+8)
        body[last+24:last+56]=hashlib.sha256(raw[at:at+n]).digest()
        artifact.write_bytes(raw);mf.write_bytes(bytes(body)+k.sign(body))
        refuse("alternate artifact with matching lab signature remains outside frozen profile")
        artifact.write_bytes(original);mf.write_bytes(valid)
        # Actual regular immutable memfd inputs are also accepted.
        a=os.memfd_create("release",os.MFD_ALLOW_SEALING);m=os.memfd_create("manifest",os.MFD_ALLOW_SEALING)
        try:
            import fcntl
            require((a,m)==(3,4),"memfd ABI")
            for fd,data in ((a,original),(m,valid)):
                require(os.write(fd,data)==len(data),"memfd write")
                fcntl.fcntl(fd,1033,15);require(fcntl.fcntl(fd,1034)&15==15,"input seals")
            p=subprocess.run([str(exe),"verify"],pass_fds=(a,m),env={},capture_output=True,timeout=25)
            require((p.returncode,p.stdout,p.stderr)==(0,valid,b""),"sealed input")
        finally:os.close(m);os.close(a)
        ok("actual sealed memfd artifact and manifest")
        run();require(exe.read_bytes()==B.read_bytes() and artifact.read_bytes()==original and mf.read_bytes()==valid,"final bytes")
        ok("authenticator and input exact after negative tests")
    return dict(schema="PZDBES-RELEASE-AUTH-1",status="PASS",scope="public lab; exact fixed signed release snapshot",
                inherited_checks=inherited["inherited_checks"]+len(inherited["recovery_checks"]),auth_checks=rows)
if __name__=="__main__":
    os.umask(0o077)
    result=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(result,f,indent=2);f.write("\n")
