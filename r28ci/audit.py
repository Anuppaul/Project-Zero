"""External stored actual lifecycle evidence consistency check."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text());a={}
    for n,size in (("dbes-lifecycle-guardian",43411),("dbes-lab-lifecycle-guardian",3508),("dbes-lab-orphan-worker",453)):
        b=(R/n).read_bytes();need(len(b)==size,"artifact size");a[n]=dict(bytes=size,sha256=hashlib.sha256(b).hexdigest())
    need(d["schema"]=="PZDBES-LIFECYCLE-GUARDIAN-LAB-1" and d["artifacts"]==a and d["authority_unchanged"] is True and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False,"identity/claim boundary")
    rows=d["cases"];q={r["case"]:r for r in rows};need(len(rows)==len(q)==28,"inventory")
    for n in ("initial_authority","final_authority"):
        r=q[n];need(r["exit"]==0 and r["verified"] is True and r["payload_sha256"]==q["initial_authority"]["payload_sha256"],"authority")
    for n in ("initial","recovery_as","recovery_fsize","recovery_nofile","recovery_timeout"):
        for suffix in ("_build","_inspect"):
            key=n+suffix if n=="initial" or suffix=="_inspect" else n
            r=q[key];need(r["exit"]==0 and r["verified"] is True and r["lease_released"] is True and r["payload_sha256"]==q["initial"+suffix]["payload_sha256"],"recovery")
    for n in ("as","fsize","nofile","timeout"):need(q[n]["exit"]==(11 if n=="timeout" else 10) and q[n]["verified"] is True and q[n]["lease_released"] is True,"negative")
    for n,c in (("shared_ofd_refusal",40),("unknown",30),("extra",30),("lab_selector_on_real",30),("real_selector_on_lab",30),("flock_fault",41),("subreaper_fault",42)):need(q[n]["exit"]==c,"admission")
    need(q["postcommit_uncertainty"]["exit"]==26 and q["postcommit_uncertainty"]["final_present"] is True and q["postcommit_uncertainty"]["lease_released"] is True,"postcommit")
    r=q["real_writer_crash"];need(r["exit"]==50 and all(r[k] is True for k in ("actual_nested_pids_reaped","lease_released","stale_capture_quarantined","retry_exact")),"real crash")
    for n,c in (("lab_orphan_crash",50),("lab_orphan_deadline",51),("lab_orphan_normal_exit",52)):
        r=q[n];need(r["exit"]==c and all(r[k] is True for k in ("adopted_live_child_observed","lease_held_after_root_reaped","writer_blocked","recovery_blocked","orphan_reaped","lease_released","retry_exact")),"lab orphan")
    print("28 actual guardian groups, real writer crash and three distinct lab orphan drains; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
