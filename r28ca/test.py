"""External qualification of directly authored fixed resource guard."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import struct
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parent.parent
HERE=ROOT/"r28ca"
sys.path.insert(0,str(ROOT/"r28bz"))
from limits import GOOD, NAMES, large_request
GUARD=HERE/"dbes-resource-guard"
GUARD_SHA="eb1c379a4588de528942d87732fd8fc4f5ba30bacde0ea65f39f3d4f8375dc4d"
PAYLOAD_SHA="972c55ad6dbcd9984b7f82af5c33958b9e195c247fbe387b8655aa6027b1d749"
DELEGATE_SHA="58534f587eb131246ea539b02891a5f2bd0ed8675e675fd48b08ae56959a310a"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)

def artifact(b):
    need(len(b)==27980 and sha(b)==GUARD_SHA,"guard binary identity")
    need(b[:16]==b"\x7fELF\x02\x01\x01"+b"\0"*9 and struct.unpack_from("<HHIQQQIHHHHHH",b,16)==(2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0),"ELF header")
    need(struct.unpack_from("<IIQQQQQQ",b,64)==(1,5,0,0x400000,0x400000,len(b),len(b),4096),"RX segment")
    need(struct.unpack_from("<IIQQQQQQ",b,120)==(0x6474e551,6,0,0,0,0,0,16),"NX stack")
    payload=b[-25357:]
    need(sha(payload)==PAYLOAD_SHA and payload==(ROOT/"r28l/dbes-control-run").read_bytes(),"embedded payload")

def observe(pid,expected,sentinel):
    root=Path("/proc")/str(pid)
    try:
        before=os.readlink(root/"exe")
        if "memfd:pz-resource-guard-dispatch" in before:kind="embedded_dispatcher"
        elif "memfd:pz-control-sealed-tool" in before:kind="sealed_delegate"
        else:return None
        lines=(root/"limits").read_text().splitlines()
        readback={}
        for k,n in NAMES.items():
            cols=next(x for x in lines if x.startswith(n+" "))[len(n):].split()
            need(cols[0]==str(expected[k]) and cols[1]==str(expected[k]),"kernel readback mismatch")
            readback[k]=int(cols[0])
        status=(root/"status").read_text()
        need(re.search(r"^NoNewPrivs:\s+1$",status,re.M),"no_new_privs absent")
        try:actual=os.stat(root/"fd/400")
        except FileNotFoundError:actual=None
        if actual is not None:need((actual.st_dev,actual.st_ino)!=sentinel,"unrelated inherited FD retained")
        # Independently examine the actual executable memfd, not just the name.
        fd=os.open(root/"exe",os.O_RDONLY|os.O_CLOEXEC)
        try:
            st=os.fstat(fd)
            seals=fcntl.fcntl(fd,1034)
            data=os.pread(fd,st.st_size+1,0)
        finally:os.close(fd)
        if before!=os.readlink(root/"exe"):return None
        expected_hash,expected_bytes=(PAYLOAD_SHA,25357) if kind=="embedded_dispatcher" else (DELEGATE_SHA,65712)
        need(len(data)==st.st_size==expected_bytes and sha(data)==expected_hash and seals==63,"actual sealed executable mismatch")
        return dict(image_kind=kind,soft_and_hard=readback,no_new_privs=True,unrelated_fd_closed=True,
                    executable_sha256=sha(data),executable_bytes=st.st_size,seals=seals)
    except (OSError,StopIteration,IndexError):return None

def invoke(base,selector,raw,profile,stall=False,inherited=None,extra_args=(),missing_fd=False):
    c,p,a=[base/n for n in ("administrative","managed","anchor")]
    fds=[];directories=[];write_end=None
    with tempfile.TemporaryFile(dir=base) as inp,tempfile.TemporaryFile(dir=base) as out,tempfile.TemporaryFile(dir=base) as err,tempfile.TemporaryFile(dir=base) as marker:
        inp.write(raw);inp.seek(0)
        if stall:input_fd,write_end=os.pipe2(os.O_CLOEXEC)
        else:input_fd=inp.fileno()
        try:
            directories=[os.open(x,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC) for x in (c,p,a)]
            for fd in (input_fd,out.fileno(),err.fileno(),*directories,marker.fileno()):
                fds.append(fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,10))
            actions=[(os.POSIX_SPAWN_DUP2,fd,i) for i,fd in enumerate(fds[:6])]
            actions.append((os.POSIX_SPAWN_DUP2,fds[-1],400))
            if missing_fd:actions.append((os.POSIX_SPAWN_CLOSE,5))
            sent=(os.fstat(marker.fileno()).st_dev,os.fstat(marker.fileno()).st_ino)
            cmd=[str(GUARD),selector,*extra_args]
            # Test-only lower inherited soft/hard limit; never normal launch.
            if inherited is not None:
                k,v=inherited;cmd=["/usr/bin/prlimit",f"--{k}={v}","--",*cmd]
            pid=os.posix_spawn(cmd[0],cmd,{},file_actions=actions)
            start=time.monotonic();readbacks=[];killed=False
            try:
                while True:
                    got,status,usage=os.wait4(pid,os.WNOHANG)
                    if got:break
                    if profile is not None:
                        seen=observe(pid,profile,sent)
                        if seen is not None and seen not in readbacks:readbacks.append(seen)
                    elapsed=time.monotonic()-start
                    if stall and elapsed>=.25:
                        need(any(x["image_kind"]=="sealed_delegate" for x in readbacks),"stall not at native delegate")
                        os.kill(pid,signal.SIGKILL);killed=True
                        _,status,_=os.wait4(pid,0);break
                    if elapsed>=5:raise TimeoutError("guard deadline")
                    time.sleep(.001)
            except BaseException:
                try:os.kill(pid,signal.SIGKILL)
                except ProcessLookupError:pass
                try:os.waitpid(pid,0)
                except ChildProcessError:pass
                raise
            out.seek(0);b=out.read(4194305);err.seek(0);e=err.read(65537)
            need(len(b)<=4194304 and len(e)<=65536,"capture bound")
            return b,dict(selector=selector,exit_code=os.waitstatus_to_exitcode(status),stdout_bytes=len(b),stdout_sha256=sha(b),stderr_bytes=len(e),readbacks=readbacks,deadline_killed=killed)
        finally:
            for fd in fds+directories:os.close(fd)
            if stall:os.close(input_fd);os.close(write_end)

def main(base,out):
    b=GUARD.read_bytes();artifact(b)
    need(bytes.fromhex((HERE/"dbes-resource-guard.hex").read_text())==b,"literal hex match")
    for off in (0,176,len(b)-1):
        damaged=bytearray(b);damaged[off]^=1
        try:artifact(bytes(damaged))
        except ValueError:pass
        else:raise AssertionError("corrupt executable accepted")
    req,lit=large_request(base)
    rows=[]
    authority,before=invoke(base,"authority-snapshot",b"",GOOD)
    need(before["exit_code"]==0 and len(authority)==712,"authority snapshot")
    def success(label):
        image,r=invoke(base,"build-v2",req,GOOD)
        print(label,"status",r["exit_code"],"bytes",len(image),"readbacks",len(r["readbacks"]),flush=True)
        need(r["exit_code"]==0 and r["stderr_bytes"]==0 and len(image)==1048576 and image[288:]==lit and r["readbacks"],"bounded build failed")
        report,t=invoke(base,"inspect",image,GOOD)
        need(t["exit_code"]==0 and len(report)==80 and report[:8]==b"PZINSP01" and struct.unpack_from("<I",report,8)[0]==0 and struct.unpack_from("<I",report,16)[0]==len(image),"bounded inspection")
        rows.append(dict(case=label,build=r,inspect=t))
        return image
    clean=success("initial_build")
    for label,selector,profile,stall in [
      ("as_refusal","lab-as2m",dict(GOOD,**{"as":2097152}),False),
      ("fsize_refusal","lab-fsize512k",dict(GOOD,fsize=524288),False),
      ("nofile_refusal","lab-nofile128",dict(GOOD,nofile=128),False),
      ("external_deadline","build-v2",GOOD,True)]:
        bad,r=invoke(base,selector,b"" if stall else req,profile,stall=stall)
        print(label,"status",r["exit_code"],"bytes",len(bad),"readbacks",len(r["readbacks"]),flush=True)
        need(r["exit_code"]!=0 and bad!=clean and r["readbacks"],"negative profile accepted or unobserved")
        if label=="fsize_refusal":need(len(bad)<=524288,"file limit exceeded")
        if stall:need(r["exit_code"]==-9 and r["deadline_killed"] and not bad,"deadline")
        rows.append(dict(case=label,failure=r,failed_output_discarded=True))
        need(success("recovery_"+label)==clean,"recovery drift")
    for label,selector,kwargs,status in [
      ("unknown_selector","unknown",{},64),
      ("extra_argv","build-v2",{"extra_args":("extra",)},64),
      ("missing_authority_fd","build-v2",{"missing_fd":True},65),
      ("inherited_hard_no_raise","build-v2",{"inherited":("nofile","256:256")},66),
      ("inherited_soft_no_raise","build-v2",{"inherited":("nofile","256:512")},66)]:
        bad,r=invoke(base,selector,req,None,**kwargs)
        need(r["exit_code"]==status and not bad and not r["stderr_bytes"],"setup refusal")
        rows.append(dict(case=label,failure=r))
    need(success("final_build")==clean,"final recovery")
    actual,after=invoke(base,"authority-snapshot",b"",GOOD)
    need(after["exit_code"]==0 and actual==authority,"authority changed")
    data=dict(schema="PZDBES-NATIVE-RESOURCE-GUARD-LAB-1",guard_sha256=GUARD_SHA,guard_bytes=len(b),embedded_dispatcher_sha256=PAYLOAD_SHA,
              cases=rows,authority_unchanged=True,artifact_corruption_refusals=3,production="NOT_ACCEPTED",gate_promoted=False,
              native_wall_supervisor=False,cpu_exhaustion_tested=False,managed_modified=False)
    out.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    print(len(rows),"guard case groups passed")
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
