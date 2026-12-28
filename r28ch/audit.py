"""External stored actual lease observation consistency check."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text())
    expected_artifacts={}
    for name,n in (("dbes-leased-supervised-publish",40291),("dbes-leased-receipt-quarantine",1508),("dbes-leased-receipt-confirm",4220)):
        b=(R/name).read_bytes();need(len(b)==n,"size");expected_artifacts[name]=dict(bytes=n,sha256=hashlib.sha256(b).hexdigest())
    need(d["schema"]=="PZDBES-COOPERATIVE-DIRECTORY-LEASE-LAB-1" and d["artifacts"]==expected_artifacts and d["authority_unchanged"] is True and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False,"identity and claim boundary")
    rows=d["cases"];q={r["case"]:r for r in rows}
    expected={"writer_baseline":0,"confirm_baseline":0,"confirm_unbound":8,"writer_shared_ofd":40,"quarantine_shared_ofd":40,"confirm_shared_ofd":40,"writer_alias_inode":40,"independent_directory":0,"quarantine_after_release":0,"confirm_after_release":0,"live_writer_vs_writer":40,"live_writer_vs_quarantine":40,"live_writer_vs_confirm":40,"live_writer_terminal_release":11,"confirm_negative_after_release":0,"live_confirm_vs_writer_resume":40,"live_confirm_vs_writer_kill":40,"writer_lease_fault":41,"quarantine_lease_fault":41,"confirm_lease_fault":41,"lease_fault_recovery":0}
    need(len(rows)==len(q)==21 and {n:r["exit"] for n,r in q.items()}==expected,"case inventory")
    for n in ("writer","quarantine","confirm"):need(q[n+"_shared_ofd"]["same_caller_ofd"] is True,"shared OFD")
    for n in ("writer","quarantine","confirm"):need(q["live_writer_vs_"+n]["actual_flock_readback"] is True,"live writer")
    for n,c in (("resume",0),("kill",-9)):
        r=q["live_confirm_vs_writer_"+n];need(r["actual_flock_readback"] is True and r["lease_released"] is True and r["verified"] is True and r["recovery_exit"]==c,"live recovery")
    need(q["live_writer_terminal_release"]["lease_released"] is True and q["live_writer_terminal_release"]["verified"] is True,"writer release")
    need(q["quarantine_after_release"]["archive_preserved"] is True and q["lease_fault_recovery"]["archive_preserved"] is True,"archive")
    print("21 actual lease groups; shared OFD refusal, live writer/recovery exclusion and release, three flock faults; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
