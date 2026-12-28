"""External qualification of atomic publication; actual frozen receipts only for positive cases."""
import fcntl,hashlib,json,os,resource,signal,stat,struct,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28ce"
sys.path.insert(0,str(ROOT/"r28cb"))
from test import invoke,MODES,large_request
EXE=HERE/"dbes-receipt-publish";VER=ROOT/"r28cc/dbes-receipt-verify"
FINAL="receipt.pzrsup";STAGE=".pz-receipt.stage"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def native_verify(b,m,c,base,expected=0):
    with tempfile.TemporaryFile(dir=base) as f:
        f.write(b);f.flush()
        p=subprocess.run([VER,MODES[m][0],str(c)],stdin=f,capture_output=True,env={},timeout=5)
        need(p.returncode==expected and not p.stdout and not p.stderr,"frozen verifier")
def start(base,dest,b,m,c,*,fdshape="directory",limit=None):
    handles=[];fds=[]
    try:
        f=tempfile.TemporaryFile(dir=base);handles.append(f);f.write(b);f.flush()
        out=tempfile.TemporaryFile(dir=base);err=tempfile.TemporaryFile(dir=base);handles.extend((out,err))
        if fdshape=="directory":dfd=os.open(dest,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        elif fdshape=="opath":dfd=os.open(dest,os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)
        elif fdshape=="file":dfd=os.open(dest,os.O_RDONLY|os.O_CLOEXEC)
        elif fdshape=="missing":dfd=None
        else:raise ValueError("fd shape")
        if dfd is not None:fds.append(dfd)
        actual=[]
        for x in (f.fileno(),out.fileno(),err.fileno())+((dfd,) if dfd is not None else ()):
            dup=fcntl.fcntl(x,fcntl.F_DUPFD_CLOEXEC,10);actual.append(dup);fds.append(dup)
        actions=[(os.POSIX_SPAWN_DUP2,x,i) for i,x in enumerate(actual)]
        if dfd is None:actions.append((os.POSIX_SPAWN_CLOSE,3))
        oldlim=resource.getrlimit(resource.RLIMIT_FSIZE);oldsig=signal.getsignal(signal.SIGXFSZ)
        if limit is not None:
            signal.signal(signal.SIGXFSZ,signal.SIG_IGN)
            resource.setrlimit(resource.RLIMIT_FSIZE,(limit,oldlim[1]))
        try:pid=os.posix_spawn(str(EXE),[str(EXE),MODES[m][0],str(c)],{},file_actions=actions)
        finally:
            if limit is not None:
                resource.setrlimit(resource.RLIMIT_FSIZE,oldlim);signal.signal(signal.SIGXFSZ,oldsig)
        return pid,handles
    except BaseException:
        for h in handles:h.close()
        raise
    finally:
        for fd in fds:os.close(fd)
def finish(job):
    pid,hs=job
    try:
        end=time.monotonic()+5
        while True:
            got,status=os.waitpid(pid,os.WNOHANG)
            if got:break
            if time.monotonic()>=end:
                os.kill(pid,signal.SIGKILL);os.waitpid(pid,0);raise TimeoutError("publisher watchdog")
            time.sleep(.001)
        for h in hs[1:]:
            h.seek(0);need(h.read(1024)==b"","unexpected publisher output")
        return os.waitstatus_to_exitcode(status)
    finally:
        for h in hs:h.close()
def launch(base,dest,b,m,c,**kwargs):return finish(start(base,dest,b,m,c,**kwargs))
def exact(dest,b):
    p=dest/FINAL;s=p.lstat()
    need(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_nlink==1 and s.st_uid==os.geteuid() and p.read_bytes()==b,"published bytes/mode")
    need(not (dest/STAGE).exists() and not (dest/STAGE).is_symlink(),"stage residue")
def absent(dest):need(not (dest/FINAL).exists() and not (dest/FINAL).is_symlink() and not (dest/STAGE).exists() and not (dest/STAGE).is_symlink(),"unexpected publication or stage residue")
def main(base,out):
    exe=EXE.read_bytes();need(bytes.fromhex((HERE/"dbes-receipt-publish.hex").read_text())==exe,"literal match")
    need(exe[:16]==b"\x7fELF\x02\x01\x01"+b"\0"*9 and struct.unpack_from("<HHIQQQIHHHHHH",exe,16)==(2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0),"ELF")
    need(struct.unpack_from("<IIQQQQQQ",exe,64)==(1,5,0,0x400000,0x400000,len(exe),len(exe),4096),"RX")
    need(struct.unpack_from("<IIQQQQQQ",exe,120)==(0x6474e551,6,0,0,0,0,0,16),"NX")
    rows=[];req,lit=large_request(base)
    def actual(m,raw=b"",stall=False):
        b,c=invoke(base,MODES[m][0],raw,stall=stall);native_verify(b,m,c,base);return b,c
    auth,ac=actual(2);build,bc=actual(0,req);image=build[128:-32];need(len(image)==1048576 and image[288:]==lit,"build")
    inspect,ic=actual(1,image)
    cases=[("actual_build",build,0,bc),("actual_inspect",inspect,1,ic),("actual_authority",auth,2,ac)]
    for label,m in (("actual_as",3),("actual_fsize",4),("actual_nofile",5),("actual_timeout",6)):
        b,c=actual(m,b"" if m==6 else req,m==6);need(c==(11 if m==6 else 10),"actual failure status");cases.append((label,b,m,c))
    with tempfile.TemporaryDirectory(dir=base) as root:
        root=Path(root)
        def folder(label):
            d=root/label;d.mkdir(mode=0o700);return d
        for label,b,m,c in cases:
            d=folder(label);code=launch(base,d,b,m,c);need(code==0,label);exact(d,b);native_verify((d/FINAL).read_bytes(),m,c,base)
            rows.append(dict(case=label,publisher_exit=code,supervisor_exit=c,published_bytes=len(b),published_sha256=sha(b),stage_absent=True))
        # Existing destination and stage objects, including symlinks, remain untouched.
        for name,kind,target in [(FINAL,"regular",b"old"),(FINAL,"symlink",None),(FINAL,"directory",None),(FINAL,"hardlink",None),(STAGE,"regular",b"stale"),(STAGE,"symlink",None),(STAGE,"directory",None)]:
            label=("final" if name==FINAL else "stage")+"_"+kind;d=folder(label);p=d/name
            sentinel=root/(label+"_sentinel");sentinel.write_bytes(b"sentinel")
            if kind=="regular":p.write_bytes(target)
            elif kind=="symlink":p.symlink_to(sentinel)
            elif kind=="hardlink":os.link(sentinel,p)
            else:p.mkdir()
            before=p.lstat();c=launch(base,d,build,0,bc);after=p.lstat()
            need(c==4 and (before.st_dev,before.st_ino,before.st_mode)==(after.st_dev,after.st_ino,after.st_mode),"collision")
            need(sentinel.read_bytes()==b"sentinel","sentinel mutated")
            if kind=="regular":need(p.read_bytes()==target,"collision bytes")
            other=d/(STAGE if name==FINAL else FINAL);need(not other.exists() and not other.is_symlink(),"unexpected other name")
            rows.append(dict(case=label,publisher_exit=c,existing_preserved=True))
        invalid=[("truncated",build[:-1],0,bc),("trailing",build+b"x",0,bc),("empty_input",b"",0,bc),("wrong_selector",build,1,bc),("wrong_exit",build,0,10)]
        for off,label in ((0,"magic"),(64,"pin"),(96,"payload_digest"),(128,"payload"),(len(build)-1,"header_digest")):
            b=bytearray(build);b[off]^=1;invalid.append((label,bytes(b),0,bc))
        b=bytearray(build);struct.pack_into("<I",b,24,9);b[-32:]=hashlib.sha256(b[:128]).digest();invalid.append(("semantic_rehash",bytes(b),0,bc))
        b=bytearray(build);b[:8]=b"PZRSLAB1";b[-32:]=hashlib.sha256(b[:128]).digest();invalid.append(("lab_magic_rehash",bytes(b),0,bc))
        for label,b,m,c in invalid:
            d=folder(label);code=launch(base,d,b,m,c);need(code==2,label);absent(d);rows.append(dict(case=label,publisher_exit=code,final_absent=True,stage_absent=True))
        for label,shape in (("wrong_mode","directory"),("opath","opath"),("missing_fd","missing"),("not_directory","file")):
            d=folder(label)
            if label=="wrong_mode":d.chmod(0o755)
            target=d
            if shape=="file":target=d/"file";target.write_bytes(b"sentinel")
            c=launch(base,target,build,0,bc,fdshape=shape);need(c==1,label);absent(d)
            rows.append(dict(case=label,publisher_exit=c,final_absent=True,stage_absent=True))
        # Actual kernel file-size interruption; initial short write then EFBIG, no final.
        for cap in (0,100,524288):
            label="file_limit_"+str(cap);d=folder(label);c=launch(base,d,build,0,bc,limit=cap);need(c==5,label);absent(d)
            need(launch(base,d,build,0,bc)==0,"recovery publication");exact(d,build)
            rows.append(dict(case=label,publisher_exit=c,precommit_stage_cleaned=True,recovery_exact=True,file_limit=cap))
        # Two actual distinct same-selector receipts; each race admits at most one.
        other,oc=actual(0,req);need(oc==0 and other!=build,"distinct receipts")
        for i in range(6):
            label="concurrent_"+str(i);d=folder(label);a=start(base,d,build,0,bc);b=start(base,d,other,0,oc)
            # Read current final only if it is already visible; it must be an exact complete receipt.
            seen=0
            for _ in range(12):
                try:data=(d/FINAL).read_bytes();need(data in (build,other),"partial visibility");seen+=1
                except FileNotFoundError:pass
                time.sleep(.001)
            codes=[finish(a),finish(b)];need(sorted(codes)==[0,4],"concurrent outcomes")
            winner=build if codes[0]==0 else other;exact(d,winner)
            rows.append(dict(case=label,publisher_exits=codes,observed_complete_reads=seen,published_sha256=sha(winner),stage_absent=True))
    after,_=actual(2);need(after[128:-32]==auth[128:-32],"authority drift")
    out.write_text(json.dumps(dict(schema="PZDBES-NATIVE-ATOMIC-RECEIPT-LAB-1",publisher_bytes=len(exe),publisher_sha256=sha(exe),cases=rows,authority_unchanged=True,production="NOT_ACCEPTED",gate_promoted=False),indent=2,sort_keys=True)+"\n")
    print(len(rows),"actual publication case groups",flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
