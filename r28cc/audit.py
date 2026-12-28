"""External stored observation consistency check."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text());exe=(R/"dbes-receipt-verify").read_bytes()
    need(d["schema"]=="PZDBES-NATIVE-RECEIPT-VERIFY-LAB-1" and d["verifier_bytes"]==len(exe)==2936 and d["verifier_sha256"]==hashlib.sha256(exe).hexdigest(),"identity")
    need(d["authority_unchanged"] is True and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False,"claim scope")
    counts={"actual":16,"actual_negative":32,"admission":5,"synthetic_invalid":43,"synthetic_valid":16}
    rows=d["cases"];need(len(rows)==112 and len({r["case"] for r in rows})==112 and d["counts"]==counts,"inventory")
    need({k:sum(r["kind"]==k for r in rows) for k in counts}==counts and all(r["kind"] in counts for r in rows),"counts")
    for r in rows:
        need(r["verifier_exit"]==({"actual":0,"actual_negative":2,"admission":1,"synthetic_invalid":2,"synthetic_valid":0}[r["kind"]]),"verifier exit")
    q={r["case"]:r for r in rows}
    for n in ("authority_before","authority_after"):need(q[n]["bytes"]==872 and q[n]["supervisor_exit"]==0,"authority")
    for n in ("initial","recovery_as","recovery_fsize","recovery_nofile","recovery_timeout"):
        need(q[n]["bytes"]==1048736 and q[n]["supervisor_exit"]==0 and q[n+"_inspect"]["bytes"]==240 and q[n+"_inspect"]["supervisor_exit"]==0,"recovery")
    for n in ("as","fsize","nofile","timeout"):need(q[n]["supervisor_exit"]==(11 if n=="timeout" else 10) and q[n]["bytes"]==160,"failure")
    for n in ("invalid_empty","deadline_late_reap_zero"):need(q[n]["kind"]=="synthetic_valid","synthetic distinction")
    for r in rows:
        if r["kind"]=="actual":
            for suffix in ("_wrong_selector","_wrong_exit"):
                need(q[r["case"]+suffix]["kind"]=="actual_negative","actual mismatch")
    print("112 native tests: 16 actual, 32 actual mismatches, 16 synthetic valid, 43 synthetic invalid, 5 admission; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
