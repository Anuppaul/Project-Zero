"""External functional lifecycle smoke on disposable local release trees."""
import csv, fcntl, hmac, os, struct, subprocess as sp, sys, tempfile
from pathlib import Path
import catalog as C
from verify_release import check_archive, check_tree

R, ROOT = C.R, C.ROOT
STATE = ".pz-dbes-active-v1"
VERSION = b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n"

def main(dest):
    rows=[]
    def ok(label): rows.append((label,"PASS"))
    def deploy(parent, exe, cmd, data=b""):
        fd=os.open(parent,os.O_DIRECTORY)
        try:
            assert fd==3
            p=sp.run([exe,cmd],input=data,pass_fds=(fd,),capture_output=True,timeout=35)
            assert p.returncode==0 and not p.stderr,(cmd,p)
            return p.stdout
        finally: os.close(fd)
    def publish(parent, exe, profile):
        assert deploy(parent,exe,"stage",profile.bundle()[0]).startswith(b"STAGED ")
        assert deploy(parent,exe,"publish").startswith(b"PUBLISHED ")
        assert deploy(parent,exe,"inspect").startswith(b"OBSERVED_PUBLISHED ")
        ok("stage/publish/inspect "+profile.DEST)
    with tempfile.TemporaryDirectory() as td:
        parent=Path(td)/"parent"; parent.mkdir(mode=0o700)
        key=os.urandom(32)
        profiles={1:C.A,2:C}
        def slot(v):
            if v==0:return struct.pack("<QQQ",0,0,0)+bytes(32)
            profile=profiles[v]; st=(parent/profile.DEST).stat()
            return struct.pack("<QQQ",v,st.st_dev,st.st_ino)+bytes.fromhex(profile.CHASH)
        def record(gen,current,previous=0):
            st=parent.stat()
            current_slot=slot(current)
            body=b"PZDBAC02"+struct.pack("<Q",gen)+current_slot[:8]+struct.pack("<QQ",st.st_dev,st.st_ino)+current_slot[8:]+slot(previous)
            assert len(body)==144
            return body+hmac.digest(key,body,"sha256")
        def legacy(gen):
            st=parent.stat(); target=(parent/C.A.DEST).stat()
            body=struct.pack("<8s6Q",b"PZDBAC01",gen,1,st.st_dev,st.st_ino,target.st_dev,target.st_ino)+bytes.fromhex(C.A.CHASH)
            return body+hmac.digest(key,body,"sha256")
        def run(cmd,data=b"",want=None,exe=R/"dbes-transition",code=0):
            fd=os.open(parent,os.O_DIRECTORY)
            k=os.memfd_create("local-test-key",os.MFD_ALLOW_SEALING)
            try:
                assert (fd,k)==(3,4)
                os.write(k,key);fcntl.fcntl(k,getattr(fcntl,"F_ADD_SEALS",1033),15)
                p=sp.run([exe,cmd],input=data,pass_fds=(fd,k),capture_output=True,timeout=35)
                assert p.returncode==code and p.stderr==b"" and (want is None or p.stdout==want),(cmd,p.returncode,p.stdout[:80],p.stderr)
                return p.stdout
            finally:os.close(k);os.close(fd)
        publish(parent,ROOT/"r28b/dbes-deploy",C.A)
        publish(parent,R/"dbes-deploy-rc2",C)
        f,d,_=check_archive(C.bundle()[0],C.CHASH)
        check_tree(parent/C.DEST,f,d);ok("native published RC2 exact tree")
        run("status",want=b"EMPTY\n");ok("fresh state")
        one=legacy(1);run("activate",one,one,exe=ROOT/"r28c/dbes-activate");ok("actual RC1 activation")
        run("status",want=one);ok("legacy state compatibility")
        two=record(2,2,1);run("upgrade",two,two);run("status",want=two);ok("RC1 to RC2 upgrade")
        run("core-version",want=VERSION);ok("RC2 active Core version")
        root=parent/C.DEST
        run("core-build",(root/"r25g/fixtures/forward.pzir").read_bytes(),(root/"r25g/fixtures/streamdigest-v2.elf").read_bytes());ok("RC2 active Core build")
        three=record(3,1);run("rollback",three,three);run("status",want=three);ok("RC2 to RC1 rollback")
        run("core-version",want=VERSION);ok("RC1 restored Core version")
        four=record(4,0);run("rollback",four,four);run("status",want=four);ok("RC1 deactivation")
        five=record(5,2);run("activate",five,five);run("status",want=five);ok("direct RC2 activation")
        run("core-version",want=VERSION);ok("direct RC2 Core version")
        six=record(6,0);run("rollback",six,six);run("status",want=six);ok("RC2 deactivation")
        check_tree(parent/C.DEST,f,d);ok("RC2 release remains exact")
    with Path(dest).open("w",newline="") as f:csv.writer(f).writerows([("case","result"),*rows])
    print(f"{len(rows)} RC2 lifecycle functional checks passed")

if __name__=="__main__":main(sys.argv[1])
