"""External observation consistency checks; not an authenticity proof."""
import json,sys
from pathlib import Path
from test import EXE,sha,need
R=Path(__file__).resolve().parent
def audit(p):
    d=json.loads(p.read_text())
    need(d["schema"]=="PZDBES-NATIVE-RESOURCE-SUPERVISOR-LAB-1" and d["supervisor_bytes"]==len(EXE.read_bytes()) and d["supervisor_sha256"]==sha(EXE.read_bytes()).hex(),"identity")
    need(d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False and d["authority_unchanged"] is True and d["receipt_refusals"]==8,"claim boundaries")
    rows=d["cases"];expected=["authority_before","initial","initial_inspect"]
    for n in ("as","fsize","nofile","timeout"):expected.extend((n,"recovery_"+n,"recovery_"+n+"_inspect"))
    expected+=["unknown","extra","missing","mode","nonempty","offset","authority_after"]
    need([r["case"] for r in rows]==expected,"case inventory")
    q={r["case"]:r for r in rows}
    for n in ("as","fsize","nofile"):
        r=q[n];need(r["outcome"]==1 and r["supervisor_exit"]==10 and r["raw_wait"]!=0 and r["payload_bytes"]==0 and r["elapsed_ns"]<2000000000,"resource failure")
    r=q["timeout"];need(r["outcome"]==2 and r["supervisor_exit"]==11 and r["raw_wait"]==9 and r["elapsed_ns"]>=250000000 and r["payload_bytes"]==0 and r["owned_delegate_observed_and_reaped"] is True,"deadline")
    need(q["fsize"]["stdout_bytes"]<=524288,"file ceiling")
    for n in ("initial","recovery_as","recovery_fsize","recovery_nofile","recovery_timeout"):
        for suffix,size in (("",1048576),("_inspect",80)):
            r=q[n+suffix];need(r["outcome"]==r["raw_wait"]==r["supervisor_exit"]==0 and r["payload_bytes"]==r["stdout_bytes"]==size and r["stderr_bytes"]==0 and 0<=r["elapsed_ns"]<2000000000 and r["payload_sha256"]==q["initial"+suffix]["payload_sha256"],"successful recovery")
    for n in ("authority_before","authority_after"):
        r=q[n];need(r["outcome"]==r["raw_wait"]==r["supervisor_exit"]==0 and r["payload_bytes"]==712 and r["payload_sha256"]==q["authority_before"]["payload_sha256"],"authority")
    for n in ("unknown","extra","missing","mode","nonempty","offset"):need(q[n]==dict(case=n,supervisor_exit=1),"admission")
    print("22 case groups; 8 receipt mutations; 4 exact recoveries; owned delegate observed and reaped; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
