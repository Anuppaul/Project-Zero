"""External stored live evidence consistency audit."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text())
    for name,key,size in (("dbes-lab-worker","worker",2086),("dbes-lab-supervisor","supervisor",6716)):
        b=(R/name).read_bytes();need(d[key+"_bytes"]==len(b)==size and d[key+"_sha256"]==hashlib.sha256(b).hexdigest(),"artifact identity")
    need(d["schema"]=="PZDBES-LAB-SUPERVISOR-FAILURE-1" and d["authority_unchanged"] is True and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False,"claim boundaries")
    rows=d["cases"];expected={"success":(0,0,1,0,1,0),"cpu-soft":(1,24,0,0,0,10),"cpu-hard":(1,9,0,0,0,10),"empty":(3,0,0,0,0,10),"short-inspect":(3,0,1,0,0,10),"short":(3,0,1,0,0,10),"stderr":(3,0,1,1,0,10),"oversize":(3,0,1048577,0,0,10),"late-reap":(2,0,1,0,0,11),"wall":(2,9,0,0,0,11)}
    need([r["case"] for r in rows]==[*expected,"delivery_failure"],"case inventory")
    for r in rows:
        n=r["case"];need(r["frozen_recovery"] is True and r["frozen_verifier_rejected_lab"] is True,"recovery")
        if n=="delivery_failure":
            need(r["supervisor_exit"]==14 and r["partial_bytes"]==100 and r["child_zombie_while_parent_stopped"] is True,"delivery")
        else:
            need(tuple(r[k] for k in ("outcome","raw_wait","stdout_bytes","stderr_bytes","payload_bytes","supervisor_exit"))==expected[n],"outcome")
            need((r["elapsed_ns"]>=r["deadline_ms"]*1000000)==(r["outcome"]==2),"elapsed")
        if n in ("cpu-soft","cpu-hard","late-reap","wall","delivery_failure"):
            q=r["worker_readback"];need(q==dict(cpu_soft=1,cpu_hard=1 if n=="cpu-hard" else 2,seals=63,no_new_privs=True,worker_sha256=d["worker_sha256"]),"worker readback")
        if n in ("cpu-soft","cpu-hard"):need(r["supervisor_wait4_user_s"]+r["supervisor_wait4_system_s"]>=.8,"CPU evidence")
        if n=="late-reap":need(r["child_zombie_while_parent_stopped"] is True,"late reap")
    print("11 actual lab stimulus groups, 11 frozen recoveries, 11 lab receipt/frame refusals, unchanged authority; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
