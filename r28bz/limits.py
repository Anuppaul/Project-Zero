"""External lab-only resource-limit qualification of frozen native dispatcher.

Uses util-linux prlimit as external setup, never a delivered runtime.
Only known fixed selectors are executed, candidate bytes never executed.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import struct
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parent.parent
ACTIVE="project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64"
OVERLAY="project-zero-dbes-host-overlay-1.1.0-lab.1-linux-x86_64"
PRLIMIT="/usr/bin/prlimit"
GOOD={"as":67108864,"fsize":4194304,"nofile":512,"cpu":2,"core":0}
NAMES={"as":"Max address space","fsize":"Max file size","nofile":"Max open files","cpu":"Max cpu time","core":"Max core file size"}
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()

def observe(pid,profile):
    """Actual /proc hard and soft readback while native executable is alive."""
    root=Path("/proc")/str(pid)
    try:
        before=os.readlink(root/"exe")
        name=Path(before).name
        if not (name=="dbes-control-run" or name.startswith("memfd:")):return None
        observed={}
        lines=(root/"limits").read_text().splitlines()
        for k,n in NAMES.items():
            line=next(x for x in lines if x.startswith(n+" "))
            cols=line[len(n):].split()
            if cols[0]!=str(profile[k]) or cols[1]!=str(profile[k]):
                raise ValueError("kernel limit readback mismatch")
            observed[k]=int(cols[0])
        if before!=os.readlink(root/"exe"):return None
        return dict(image_kind="sealed_memfd" if name.startswith("memfd:") else "dispatcher",
                    soft_and_hard=observed)
    except (OSError,StopIteration,IndexError):return None

def invoke(base,selector,raw,profile,stall=False):
    need(selector in ("author-build-v2","author-inspect","author-authority-snapshot"),"selector")
    need(set(profile)==set(GOOD) and all(type(v) is int and v>=0 for v in profile.values()),"profile")
    c,p,a=[base/n for n in ("administrative","managed","anchor")]
    exe=c/OVERLAY/"r28l/dbes-control-run"
    fds=[];directories=[];write_end=None
    # Regular private temporary output is essential for kernel RLIMIT_FSIZE.
    with tempfile.TemporaryFile(dir=base) as inp,tempfile.TemporaryFile(dir=base) as out,tempfile.TemporaryFile(dir=base) as err:
        inp.write(raw);inp.seek(0)
        if stall:
            input_fd,write_end=os.pipe2(os.O_CLOEXEC)
        else:input_fd=inp.fileno()
        try:
            directories=[os.open(x,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC) for x in (c,p,a)]
            for fd in (input_fd,out.fileno(),err.fileno(),*directories):
                fds.append(fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,10))
            actions=[(os.POSIX_SPAWN_DUP2,fd,i) for i,fd in enumerate(fds)]
            cmd=[PRLIMIT,*[f"--{k}={v}:{v}" for k,v in profile.items()],"--",str(exe),selector]
            pid=os.posix_spawn(PRLIMIT,cmd,{},file_actions=actions)
            start=time.monotonic()
            readbacks=[];killed=False
            try:
                while True:
                    got,status,usage=os.wait4(pid,os.WNOHANG)
                    if got:break
                    seen=observe(pid,profile)
                    if seen is not None and seen not in readbacks:readbacks.append(seen)
                    elapsed=time.monotonic()-start
                    if stall and elapsed>=0.25:
                        need(any(x["image_kind"]=="sealed_memfd" for x in readbacks),"stall did not reach sealed native child")
                        os.kill(pid,signal.SIGKILL);killed=True
                        got,status,usage=os.wait4(pid,0);break
                    if elapsed>=5:raise TimeoutError("unexpected native deadline")
                    time.sleep(.001)
            except BaseException:
                try:os.kill(pid,signal.SIGKILL)
                except ProcessLookupError:pass
                try:os.waitpid(pid,0)
                except ChildProcessError:pass
                raise
            out.seek(0);b=out.read(4194305);err.seek(0);e=err.read(65537)
            need(len(b)<=4194304 and len(e)<=65536,"capture bound")
            result=dict(selector=selector,profile=profile,readbacks=readbacks,exit_code=os.waitstatus_to_exitcode(status),
                        stdout_bytes=len(b),stdout_sha256=sha(b),stderr_bytes=len(e),deadline_killed=killed)
            return b,result
        finally:
            for fd in fds+directories:os.close(fd)
            if stall:os.close(input_fd);os.close(write_end)

def large_request(base):
    sdk=base/"managed"/ACTIVE/"sdk"
    cat=(sdk/"catalogs/catalog.pzc").read_bytes()
    lit=b"\x0f\x0b"+bytes(1048576-288-2)
    request=b"PZSDK01\0"+struct.pack("<8I",1,len(cat),1,0,0,0,len(lit),0)+cat+struct.pack("<6I",0,0,len(lit),len(lit),1,0)+hashlib.sha256(lit).digest()+lit
    return request,lit

def main(base,out):
    req,lit=large_request(base)
    records=[]
    def success(label):
        image,r=invoke(base,"author-build-v2",req,GOOD)
        need(r["exit_code"]==0 and r["stderr_bytes"]==0 and len(image)==1048576 and image[288:]==lit and r["readbacks"],"bounded build failed")
        report,t=invoke(base,"author-inspect",image,GOOD)
        need(t["exit_code"]==0 and t["stderr_bytes"]==0 and len(report)==80 and report[:8]==b"PZINSP01" and struct.unpack_from("<I",report,8)[0]==0 and struct.unpack_from("<I",report,16)[0]==len(image),"bounded inspect failed")
        records.append(dict(case=label,build=r,inspect=t))
        return image
    authority,before=invoke(base,"author-authority-snapshot",b"",GOOD)
    need(before["exit_code"]==0 and len(authority)==712,"authority before")
    clean=success("initial_bounded_build")
    print("64 MiB AS bounded native build and inspect passed",flush=True)
    cases=[("address_space_exhaustion",dict(GOOD,**{"as":2097152}),False),
           ("regular_output_file_limit",dict(GOOD,fsize=524288),False),
           ("descriptor_limit",dict(GOOD,nofile=128),False),
           ("blocked_input_deadline",GOOD,True)]
    for label,profile,stall in cases:
        b,r=invoke(base,"author-build-v2",b"" if stall else req,profile,stall)
        print(label,"status",r["exit_code"],"bytes",r["stdout_bytes"],"readbacks",len(r["readbacks"]),flush=True)
        need(r["exit_code"]!=0 and b!=clean and r["readbacks"],"limit not observed or refusal missing")
        if label=="regular_output_file_limit":
            need(len(b)<=profile["fsize"] and r["exit_code"]!=0,"output bound failed")
        if stall:need(r["deadline_killed"] and r["exit_code"]==-signal.SIGKILL and not b,"deadline failure")
        records.append(dict(case=label,failure=r,failed_output_discarded=True))
        need(success("recovery_after_"+label)==clean,"recovery changed")
    after,a=invoke(base,"author-authority-snapshot",b"",GOOD)
    need(a["exit_code"]==0 and after==authority,"authority changed")
    data=dict(schema="PZDBES-NATIVE-RESOURCE-LIMIT-LAB-1",scope="EXTERNAL_PRLIMIT_OWNED_NATIVE_CHILD_ONLY",
              normal_profile=GOOD,cases=records,authority_unchanged=True,production="NOT_ACCEPTED",
              gate_promoted=False,managed_modified=False,cpu_exhaustion="NOT_TESTED",cgroup_limit="UNAVAILABLE" if not Path("/sys/fs/cgroup").is_dir() else "NOT_TESTED")
    out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print(len(records),"resource/recovery cases passed; production NOT_ACCEPTED")
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
