"""External owned-child native and process-tree lab measurement."""
import collections
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parent.parent
ACTIVE="project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64"
OVERLAY="project-zero-dbes-host-overlay-1.1.0-lab.1-linux-x86_64"
# Deliberately generous illustrative lab envelopes, not production requirements.
BUDGET={"native_wall_ms":5000,"native_wait4_maxrss_kib":65536,"wire_wall_ms":90000,"sampled_tree_rss_kib":524288}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()

def native_sample(pid):
    root=Path("/proc")/str(pid)
    try:
        before=os.readlink(root/"exe")
        name=Path(before).name
        if not (name=="dbes-control-run" or name.startswith("memfd:")):return None
        fields=(root/"stat").read_text().rsplit(") ",1)[1].split()
        values={}
        for line in (root/"smaps_rollup").read_text().splitlines():
            if line.startswith(("Rss:","Pss:")):
                k,v=line.split(":",1);values[k]=int(v.split()[0])
        after=(root/"stat").read_text().rsplit(") ",1)[1].split()
        if before!=os.readlink(root/"exe") or fields[19]!=after[19] or set(values)!={"Rss","Pss"} or values["Rss"]<=0:return None
        return dict(rss_kib=values["Rss"],pss_kib=values["Pss"],image_kind="sealed_memfd" if name.startswith("memfd:") else "dispatcher")
    except (OSError,ValueError,IndexError,KeyError):return None

def direct(base,selector,raw):
    c,p,a=map(lambda n:base/n,("administrative","managed","anchor"))
    exe=c/OVERLAY/"r28l/dbes-control-run"
    fds=[]
    with tempfile.TemporaryFile(dir=base) as inp,tempfile.TemporaryFile(dir=base) as out,tempfile.TemporaryFile(dir=base) as err:
        inp.write(raw);inp.seek(0)
        directories=[os.open(x,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC) for x in (c,p,a)]
        try:
            for fd in (inp.fileno(),out.fileno(),err.fileno(),*directories):
                fds.append(fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,10))
            actions=[(os.POSIX_SPAWN_DUP2,fd,i) for i,fd in enumerate(fds)]
            start=time.monotonic_ns()
            pid=os.posix_spawn(str(exe),[str(exe),selector],{},file_actions=actions)
            samples=[]
            try:
                while True:
                    observed,status,usage=os.wait4(pid,os.WNOHANG)
                    if observed:break
                    if time.monotonic_ns()-start>5_000_000_000:
                        raise TimeoutError("native deadline")
                    sample=native_sample(pid)
                    if sample is not None:samples.append(sample)
                    time.sleep(0.001)
            except BaseException:
                try:os.kill(pid,signal.SIGKILL)
                except ProcessLookupError:pass
                try:os.waitpid(pid,0)
                except ChildProcessError:pass
                raise
            elapsed=(time.monotonic_ns()-start)/1e6
            out.seek(0);b=out.read(2*1024*1024+1);err.seek(0)
            need(os.waitstatus_to_exitcode(status)==0 and err.read()==b"","native operation failed")
            return b,dict(selector=selector,input_bytes=len(raw),input_sha256=sha(raw),output_bytes=len(b),output_sha256=sha(b),
                          wall_ms=round(elapsed,3),wait4_maxrss_kib=usage.ru_maxrss,
                          live_samples=samples,
                          user_cpu_ms=round(usage.ru_utime*1000,3),system_cpu_ms=round(usage.ru_stime*1000,3))
        finally:
            for fd in fds+directories:os.close(fd)

def native_trials(base):
    active=base/"managed"/ACTIVE
    sdk=active/"sdk"
    workloads=[]
    for version,name in [(1,"native-relay"),(2,"text-fingerprint")]:
        workloads.append((f"v{version}-{name}",version,(sdk/"requests"/(name+".pzs")).read_bytes(),(sdk/"examples"/name).read_bytes()))
    # Same non-executed literal 1 MiB boundary request as the frozen wire suite.
    cat=(sdk/"catalogs/catalog.pzc").read_bytes()
    lit=b"\x0f\x0b"+bytes(1048576-288-2)
    request=b"PZSDK01\0"+struct.pack("<8I",1,len(cat),1,0,0,0,len(lit),0)+cat+struct.pack("<6I",0,0,len(lit),len(lit),1,0)+hashlib.sha256(lit).digest()+lit
    workloads.append(("v2-1mib-literal",2,request,None))
    rows=[]
    for name,version,raw,expected in workloads:
        for _ in range(3):
            b,build=direct(base,f"author-build-v{version}",raw)
            if expected is not None:need(b==expected,"native build differs")
            else:need(len(b)==1048576 and b[288:]==lit,"boundary build differs")
            report,inspect=direct(base,"author-inspect",b)
            need(len(report)==80 and report[:8]==b"PZINSP01" and struct.unpack_from("<I",report,8)[0]==0 and struct.unpack_from("<I",report,16)[0]==len(b),"native inspect differs")
            rows.append(dict(workload=name,build=build,inspect=inspect))
    return rows

def proc(pid,expected_start):
    root=Path("/proc")/str(pid)
    stat=(root/"stat").read_text()
    fields=stat.rsplit(") ",1)[1].split()
    start=fields[19]
    need(start==expected_start,"PID changed since enumeration")
    status=(root/"status").read_text()
    values={line.split(":",1)[0]:line.split(":",1)[1].strip() for line in status.splitlines() if ":" in line}
    # Zombies have no process address space; record as a missed/raced sample.
    need(fields[0]!="Z" and "VmRSS" in values,"unavailable RSS")
    rss=int(values["VmRSS"].split()[0])
    # Classify by observed executable basename only, no raw host paths.
    name=Path(os.readlink(root/"exe")).name
    role="node" if name=="node" else "python" if name.startswith("python") else "other"
    if name.startswith("memfd:") or name.startswith("dbes-"):role="native"
    need((root/"stat").read_text().rsplit(") ",1)[1].split()[19]==start,"PID reuse")
    return rss,role

def sample_tree(root):
    # This host does not expose /proc/PID/task/TID/children.
    # Enumerate PPid/starttime from proc stat, then read resource details only
    # for descendants of the owned root. The snapshot is non-atomic.
    starts={};children=collections.defaultdict(list)
    for entry in Path("/proc").iterdir():
        if not entry.name.isdecimal():continue
        try:
            fields=(entry/"stat").read_text().rsplit(") ",1)[1].split()
            pid=int(entry.name);starts[pid]=fields[19]
            children[int(fields[1])].append(pid)
        except (OSError,ValueError,IndexError):continue
    queue=[root];seen=set();by_role=collections.Counter();races=0;count=0
    while queue:
        pid=queue.pop()
        if pid in seen:continue
        seen.add(pid)
        need(len(seen)<=128,"tree bound")
        try:rss,role=proc(pid,starts[pid])
        except (OSError,ValueError,IndexError,KeyError):
            races+=1;continue
        by_role[role]+=rss;count+=1;queue.extend(x for x in children[pid] if x not in seen)
    return dict(rss_kib=sum(by_role.values()),role_rss_kib=dict(by_role),processes=count,raced_processes=races)

def wire_trial(base,python,out,run):
    cmd=["node",str(ROOT/"r28r/wire-client.mjs"),str(base),str(base/f"node-out-{run}"),str(python)]
    with tempfile.TemporaryFile(dir=base) as stdout,tempfile.TemporaryFile(dir=base) as stderr:
        start=time.monotonic_ns()
        child=subprocess.Popen(cmd,stdout=stdout,stderr=stderr,start_new_session=True)
        samples=[]
        try:
            while child.poll() is None:
                now=time.monotonic_ns()
                if now-start>90_000_000_000:raise TimeoutError("wire deadline")
                row=sample_tree(child.pid);row["elapsed_ms"]=round((now-start)/1e6,3)
                samples.append(row)
                time.sleep(0.01)
            wall=round((time.monotonic_ns()-start)/1e6,3)
            need(child.returncode==0,"wire failure")
            stdout.seek(0);data=json.load(stdout)
        finally:
            if child.poll() is None:
                os.killpg(child.pid,signal.SIGKILL);child.wait()
        expected=json.loads((ROOT/"r28br/wire-observation.json").read_bytes())["cases"]
        need(data["results"]==expected and len(expected)==63,"wire cases changed")
        complete=[x for x in samples if x["processes"]>0 and x["raced_processes"]==0]
        need(complete and any(x["processes"]>=2 for x in complete),"tree coverage unavailable")
        peak=max(complete,key=lambda x:x["rss_kib"])
        # Keep all observations, including races; only complete observed samples
        # contribute to the qualification metric, not an atomic system peak.
        return dict(wire_cases=63,wall_ms=wall,sample_count=len(samples),complete_sample_count=len(complete),
                    raced_sample_count=sum(x["raced_processes"]>0 for x in samples),peak_observed_complete=peak,
                    max_observed_processes=max(x["processes"] for x in complete),samples=samples,
                    results=data["results"])

def summarize(native,wire):
    need(len(native)==9 and len(wire)==2,"trial count")
    native_ops=[r[k] for r in native for k in ("build","inspect")]
    need(all(r["wall_ms"]>0 and r["wait4_maxrss_kib"]>0 for r in native_ops),"native metrics unavailable")
    native_max=max(r["wait4_maxrss_kib"] for r in native_ops)
    live=[m for r in native_ops for m in r["live_samples"]]
    need(live and all(r["live_samples"] for r in native_ops),"native post-exec samples unavailable")
    native_wall=max(r["wall_ms"] for r in native_ops)
    tree=max(r["peak_observed_complete"]["rss_kib"] for r in wire)
    wall=max(r["wall_ms"] for r in wire)
    checks={"native_wall":native_wall<=BUDGET["native_wall_ms"],"native_wait4_maxrss":native_max<=BUDGET["native_wait4_maxrss_kib"],
            "wire_wall":wall<=BUDGET["wire_wall_ms"],"sampled_tree_rss":tree<=BUDGET["sampled_tree_rss_kib"]}
    return dict(schema="PZDBES-NATIVE-AND-TREE-LAB-1",scope="OBSERVED_SAME_HOST_LAB_ONLY",native=native,wire=wire,
                native_operations=18,wire_cases=126,native_max_wait4_rss_kib=native_max,
                native_live_sample_count=len(live),native_max_sampled_rss_kib=max(m["rss_kib"] for m in live),
                native_max_sampled_pss_kib=max(m["pss_kib"] for m in live),native_max_wall_ms=native_wall,
                wire_max_sampled_complete_tree_rss_kib=tree,wire_max_wall_ms=wall,lab_budget=BUDGET,budget_checks=checks,
                lab_budget_result="PASS_OBSERVED" if all(checks.values()) else "REFUSED",
                cgroup_peak="UNAVAILABLE" if not Path("/sys/fs/cgroup").is_dir() else "NOT_MEASURED",
                production="NOT_ACCEPTED",gate_promoted=False,managed_modified=False)

def main(base,python,out):
    native=native_trials(base)
    print("18 native build/inspect operations measured",flush=True)
    wire=[]
    for i in (1,2):
        wire.append(wire_trial(base,python,out,i));print("wire run",i,"63 cases",flush=True)
    data=summarize(native,wire)
    need(data["lab_budget_result"]=="PASS_OBSERVED","illustrative budget refused")
    out.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in data.items() if k not in ("native","wire")})
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
