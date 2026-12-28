"""External outcome and owned-child qualification; never a runtime dependency."""
import fcntl, hashlib, json, os, signal, struct, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
HERE=ROOT/"r28cb"
sys.path.insert(0,str(ROOT/"r28bz"))
from limits import large_request
from layout import MODES, PIN
EXE=HERE/"dbes-resource-supervisor"
def sha(b):return hashlib.sha256(b).digest()
def need(ok,why):
    if not ok:raise ValueError(why)
def parse(b,code,mode):
    need(len(b)>=160,"truncated")
    magic,v,h,m,o,w,d,n,e,p,t,g,s=struct.unpack_from("<8s6I4Q32s32s",b)
    need((magic,v,h,m,d)==(b"PZRSUP01",1,128,mode,MODES[mode][2]),"header")
    need(w<=0xffff and ((w&127)==0 and w<=0xff00 or 1<=w&127<=64 and w<=255),"wait status")
    need(n<=4194304 and e<=4194304 and p<=1048576 and len(b)==160+p,"bounds")
    payload=b[128:-32]
    need(g.hex()==PIN and sha(payload)==s and sha(b[:128])==b[-32:],"hash")
    valid=0<n<=1048576 and e==0 and (m!=1 or n==80) and (m!=2 or n==712)
    if o==0:need(w==0 and p==n and valid and t<d*1000000 and code==0,"success semantics")
    elif o==1:need(w!=0 and not p and t<d*1000000 and code==10,"failure semantics")
    elif o==2:need(not p and t>=d*1000000 and code==11,"deadline semantics")
    elif o==3:need(w==0 and not valid and not p and t<d*1000000 and code==10,"invalid output")
    else:raise ValueError("outcome")
    return payload,dict(selector=MODES[m][0],outcome=o,raw_wait=w,deadline_ms=d,elapsed_ns=t,stdout_bytes=n,stderr_bytes=e,payload_bytes=p,payload_sha256=s.hex(),supervisor_exit=code)
def invoke(base,selector,raw=b"",stall=False,shape="valid",missing=False,extra=()):
    fds=[];dirs=[];pipe=None
    with tempfile.TemporaryFile(dir=base) as inp,tempfile.NamedTemporaryFile(dir=base) as out,tempfile.TemporaryFile(dir=base) as err:
        inp.write(raw);inp.seek(0)
        if stall:pipe=os.pipe2(os.O_CLOEXEC)
        if shape=="mode":os.fchmod(out.fileno(),0o644)
        if shape=="nonempty":out.write(b"sentinel");out.flush();out.seek(0)
        if shape=="offset":out.seek(1)
        try:
            dirs=[os.open(base/x,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC) for x in ("administrative","managed","anchor")]
            for fd in (pipe[0] if pipe else inp.fileno(),out.fileno(),err.fileno(),*dirs):
                fds.append(fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,10))
            actions=[(os.POSIX_SPAWN_DUP2,fd,i) for i,fd in enumerate(fds)]
            if missing:actions.append((os.POSIX_SPAWN_CLOSE,5))
            pid=os.posix_spawn(str(EXE),[str(EXE),selector,*extra],{},file_actions=actions)
            start=time.monotonic(); observed=set()
            try:
                while True:
                    got,status,_=os.wait4(pid,os.WNOHANG)
                    if got:break
                    if stall:
                        for proc in Path("/proc").iterdir():
                            if not proc.name.isdigit():continue
                            try:
                                status_text=(proc/"status").read_text()
                                parent=next(x for x in status_text.splitlines() if x.startswith("PPid:")).split()[1]
                                if int(parent)!=pid:continue
                                path=os.readlink(proc/"exe")
                                if "memfd:pz-control-sealed-tool" in path:observed.add(int(proc.name))
                            except (OSError,StopIteration,ValueError):pass
                    if time.monotonic()-start>8:raise TimeoutError("external watchdog")
                    time.sleep(.001)
            except BaseException:
                try:os.kill(pid,signal.SIGKILL)
                except ProcessLookupError:pass
                os.waitpid(pid,0);raise
            out.seek(0);b=out.read(1048737);err.seek(0);e=err.read(65537)
            need(not e,"unexpected supervisor stderr")
            if stall:need(observed and all(not Path("/proc",str(c)).exists() for c in observed),"owned delegate not observed/reaped")
            return b,os.waitstatus_to_exitcode(status)
        finally:
            for fd in fds+dirs:os.close(fd)
            if pipe:
                for fd in pipe:os.close(fd)
def main(base,out):
    exe=EXE.read_bytes()
    need(exe[-27980:]==(ROOT/"r28ca/dbes-resource-guard").read_bytes() and sha(exe[-27980:]).hex()==PIN,"embedded identity")
    need(bytes.fromhex((HERE/"dbes-resource-supervisor.hex").read_text())==exe,"literal match")
    rows=[];req,lit=large_request(base)
    def run(label,m,raw=b"",stall=False,outcome=0):
        b,code=invoke(base,MODES[m][0],raw,stall)
        print(label,code,len(b),flush=True)
        payload,r=parse(b,code,m);need(r["outcome"]==outcome,"unexpected outcome")
        rows.append(dict(case=label,owned_delegate_observed_and_reaped=True,**r) if stall else dict(case=label,**r))
        return payload,b
    auth,_=run("authority_before",2)
    def build(label):
        image,receipt=run(label,0,req)
        need(len(image)==1048576 and image[288:]==lit,"build content")
        report,_=run(label+"_inspect",1,image)
        need(report[:8]==b"PZINSP01" and struct.unpack_from("<I",report,8)[0]==0 and struct.unpack_from("<I",report,16)[0]==len(image),"inspect content")
        return image,receipt
    clean,receipt=build("initial")
    for label,m in [("as",3),("fsize",4),("nofile",5),("timeout",6)]:
        _,_=run(label,m,b"" if m==6 else req,stall=m==6,outcome=2 if m==6 else 1)
        if m==6:need(rows[-1]["raw_wait"]==9,"timeout expected SIGKILL")
        if m==4:need(rows[-1]["stdout_bytes"]<=524288,"fsize bound")
        need(build("recovery_"+label)[0]==clean,"recovery drift")
    for label,selector,kw,expected in [
        ("unknown","unknown",{},b""),("extra","build-v2",{"extra":("extra",)},b""),
        ("missing","build-v2",{"missing":True},b""),("mode","build-v2",{"shape":"mode"},b""),
        ("nonempty","build-v2",{"shape":"nonempty"},b"sentinel"),("offset","build-v2",{"shape":"offset"},b"")]:
        b,code=invoke(base,selector,req,**kw);need(code==1 and b==expected,"admission refusal")
        rows.append(dict(case=label,supervisor_exit=code))
    need(run("authority_after",2)[0]==auth,"authority drift")
    mutations=[receipt[:-1],receipt+b"x"]
    for off in (0,64,96,128,len(receipt)-1):
        b=bytearray(receipt);b[off]^=1;mutations.append(bytes(b))
    b=bytearray(receipt);struct.pack_into("<I",b,24,9);b[-32:]=sha(b[:128]);mutations.append(bytes(b))
    for b in mutations:
        try:parse(b,0,0)
        except ValueError:pass
        else:raise AssertionError("invalid receipt accepted")
    out.write_text(json.dumps(dict(schema="PZDBES-NATIVE-RESOURCE-SUPERVISOR-LAB-1",supervisor_bytes=len(exe),supervisor_sha256=sha(exe).hex(),cases=rows,receipt_refusals=len(mutations),authority_unchanged=True,production="NOT_ACCEPTED",gate_promoted=False),indent=2,sort_keys=True)+"\n")
    print(len(rows),"actual case groups;",len(mutations),"receipt refusals")
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
