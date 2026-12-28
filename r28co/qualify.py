"""External read-only qualification of frozen native suites. No new runtime."""
import argparse,hashlib,json,os,platform,signal,socket,stat,struct,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;HERE=ROOT/"r28co"
SUITES={f"r28c{k}":n for k,n in zip("abcdefghijklmn",(15,22,112,11,39,36,39,21,28,28,36,45,41,55))}
BUILD="1413fe490ed48988f6eebd739e0cc66f673b6904bd3e14f66997739e2eec3a80"
INSPECT="d2e8c3fb98a2fec0e4fec4a5910b4d4cd5fd1ed592f72e2786300aba27b081b1"
BASE="749393c0e511726a75096cf879fd84e357ed94d9"
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def jsonread(p):return json.loads(p.read_bytes())
def run(args,cwd=ROOT,expected=0):
    # Existing reviewed test harnesses own/clean their children and per-case watchdogs.
    # Outer limit is a hard qualification failure, never a reason to promote a gate.
    p=subprocess.Popen(args,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
    try:b,_=p.communicate(timeout=240)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid,signal.SIGKILL);p.communicate();raise TimeoutError(str(args[0]))
    if p.returncode!=expected:
        print(b.decode(errors="replace")[-1600:],file=sys.stderr,flush=True)
        raise ValueError(str(args[0])+" exit "+str(p.returncode))
    return b
def pin_paths():
    a=[f"{s}/{n}" for s in SUITES for n in ("SHA256SUMS","SOURCE-SHA256SUMS","observation.json","replay.sh","audit.py","verify.sh")]
    a+=["r28ab/gate-audit.json","r28bv/readiness.json","r28bv/matrix.py","r28bw/sbom.json","r28bx/observation.json","r28by/observation.json","r28bs/observation.json","r28ac-fix/README.md","r28cn/OWNER.md","r28cn/MANIFEST.json"]
    return sorted(a)
def pins():
    d=jsonread(HERE/"PINS.json");need(d["baseline_commit"]==BASE and sorted(d["files"])==pin_paths(),"pin inventory")
    for n,m in d["files"].items():
        p=ROOT/n;b=p.read_bytes()
        need(len(b)==m["bytes"] and sha(b)==m["sha256"] and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==m["git_blob"],"pinned source "+n)
    return d
def verify_sources():
    # Merge immutable manifest paths rather than rerun redundant hashing.
    entries={}
    def add(line,base):
        h,n=line.split("  ",1);p=(base/n).resolve();need(p.is_relative_to(ROOT) and p.is_file(),"manifest path")
        r=str(p.relative_to(ROOT));need(r not in entries or entries[r]==h,"conflicting manifest "+r);entries[r]=h
    for s in SUITES:
        for line in (ROOT/s/"SOURCE-SHA256SUMS").read_text().splitlines():add(line,ROOT)
        for line in (ROOT/s/"SHA256SUMS").read_text().splitlines():add(line,ROOT/s)
    for n,h in entries.items():need(sha((ROOT/n).read_bytes())==h,"source SHA "+n)
    return len(entries)
def artifacts():
    a={}
    for s in SUITES:
        for p in sorted((ROOT/s).glob("*.hex")):
            exe=p.with_suffix("");need(exe.is_file() and exe.stat().st_mode&0o111,"executable "+str(exe))
            b=exe.read_bytes();need(bytes.fromhex(p.read_text())==b,"literal "+str(exe))
            need(b[:16]==b"\x7fELF\x02\x01\x01"+bytes(9) and struct.unpack_from("<HHIQQQIHHHHHH",b,16)==(2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0),"ELF header "+str(exe))
            need(struct.unpack_from("<IIQQQQQQ",b,64)==(1,5,0,0x400000,0x400000,len(b),len(b),4096),"RX load "+str(exe))
            need(struct.unpack_from("<IIQQQQQQ",b,120)==(0x6474e551,6,0,0,0,0,0,16),"NX stack "+str(exe))
            a[str(exe.relative_to(ROOT))]=dict(bytes=len(b),sha256=sha(b))
    need(len(a)==25,"artifact count")
    return a
def cases(data):
    rows=data["cases"];names=[r["case"] for r in rows];need(len(names)==len(set(names)),"duplicate case")
    return names
def check_live(s,data,old):
    need(data["schema"]==old["schema"] and data["production"]=="NOT_ACCEPTED" and data["gate_promoted"] is False,s+" scope")
    need(len(data["cases"])==SUITES[s] and cases(data)==cases(old),s+" inventory")
    if "authority_unchanged" in old:need(data["authority_unchanged"] is True,s+" authority")
    if s=="r28cn":need(data["owner_physical_acceptance"] is False,s+" owner")
    for k,v in old.items():
        if k in ("artifact","artifacts","payload") or k.endswith("_sha256") or k.endswith("_bytes"):
            need(data[k]==v,s+" artifact pin "+k)
    q={r["case"]:r for r in data["cases"]}
    if s=="r28ca":need(q["initial_build"]["build"]["stdout_sha256"]==BUILD and q["initial_build"]["inspect"]["stdout_sha256"]==INSPECT,s+" payload")
    if s in ("r28cf","r28ci","r28cj","r28cm"):need(q["initial_build"]["payload_sha256"]==BUILD and q["initial_inspect"]["payload_sha256"]==INSPECT,s+" payload")
    if s=="r28cb":need(q["initial_inspect"]["payload_sha256"]==INSPECT,s+" inspect")
    if s in ("r28cl","r28cn"):
        key="installed_build_confirm_state" if s=="r28cl" else "installed_control_dispatch"
        need(q[key]["payload_sha256"]==BUILD and q["installed_inspect"]["payload_sha256"]==INSPECT,s+" payload")
    return dict(schema=data["schema"],cases=SUITES[s],case_ids_sha256=sha(json.dumps(cases(data),separators=(",",":")).encode()),semantic_audit="PASS",fresh_replay="PASS")
def host_probe():
    # No hardware/real display assertion; no login, credential, network or policy changes.
    result=dict(arch=platform.machine(),kernel=platform.system(),display_configured=bool(os.environ.get("DISPLAY")),wayland_configured=bool(os.environ.get("WAYLAND_DISPLAY")),kvm_device_present=Path("/dev/kvm").exists())
    try:
        with tempfile.TemporaryDirectory(dir=ROOT,prefix=".r28co-probe.") as t:
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:sock.bind(t+"/s")
        result["private_unix_bind"]="AVAILABLE"
    except OSError as e:result.update(private_unix_bind="BLOCKED",private_unix_errno=e.errno)
    return result
def main(output):
    pins();source_count=verify_sources();a=artifacts();rows={}
    with tempfile.TemporaryDirectory(prefix=".r28co-live.",dir=ROOT) as td:
        dir=Path(td)
        for s in SUITES:
            p=dir/(s+".json")
            run([str(ROOT/s/"replay.sh"),str(p)])
            data=jsonread(p);old=jsonread(ROOT/s/"observation.json");rows[s]=check_live(s,data,old)
            run([sys.executable,"-B",str(ROOT/s/"audit.py"),str(p)])
            print(s,SUITES[s],"fresh case groups audited",flush=True)
        raw=run([sys.executable,"-B",str(ROOT/"r28bv/matrix.py"),"--require-production"],expected=3)
        need(json.loads(raw)==jsonread(ROOT/"r28bv/readiness.json"),"prior readiness exact");
        # Latest native strict gate reproduced separately, not added to counts.
        run([str(ROOT/"r28cn/verify.sh"),"--require-external"],expected=3)
    need(verify_sources()==source_count and artifacts()==a,"source changed during replay")
    report=dict(schema="PZDBES-FINAL-QUALIFICATION-LAB-1",baseline_commit=BASE,source_files_verified=source_count,artifacts=a,suites=rows,case_groups=sum(SUITES.values()),prior_gate_replay_exit=3,latest_strict_exit=3,host=host_probe(),production="NOT_ACCEPTED",gate_promoted=False,project_complete=False,owner_physical_acceptance=False,external_review_observed=False)
    output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print("528 fresh suite case groups (not unique coverage or new historical acceptance count)",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);a=p.parse_args();need(not a.output.exists(),"output already exists");main(a.output)
