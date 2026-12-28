"""External stored recovery evidence consistency check."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text())
    for name,key,size in (("dbes-receipt-quarantine","quarantine",1255),("dbes-receipt-confirm","confirm",3967)):
        b=(R/name).read_bytes();need(d[key+"_bytes"]==len(b)==size and d[key+"_sha256"]==hashlib.sha256(b).hexdigest(),"artifact identity")
    need(d["schema"]=="PZDBES-OWNER-RECOVERY-LAB-1" and d["authority_unchanged"] is True and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False,"claim boundary")
    rows=d["cases"];q={r["case"]:r for r in rows}
    expected={
      "known_success":0,"unknown_success":8,"wrong_exit":2,"wrong_selector":2,"unknown_exit_suffix":1,"confirm_sync_fault":5,
      "confirm_opath":1,"confirm_wrong_ack":1,"confirm_ack_suffix":1,"known_negative":0,
      "postcommit_success":26,"postcommit_success_unknown_resync":8,"postcommit_negative":26,"postcommit_negative_unknown_resync":8,
      "actual_capture_fault":34,"actual_stage_signal":-25,"capture_quarantine":0,"stage_quarantine":0,"quarantine_sync_fault":5,
      "capture_collision":3,"stage_collision":3,"different_inode":2,"absent_name":2,"symlink_name":2,"hardlink_source":1,"wrong_mode":1,
      "write_fd":1,"opath_dir":1,"wrong_ack":1,"ack_suffix":1,"oversize":1,"confirm_other_inode":4,"confirm_missing":4,"confirm_symlink":4,
      "confirm_hardlink":1,"confirm_mode":1,"confirm_tampered":2,"confirm_partial":2,"confirm_write_fd":1}
    need(len(q)==len(rows)==39 and {n:r["exit"] for n,r in q.items()}==expected,"case inventory")
    for n in ("postcommit_success","postcommit_negative"):
        need(q[n]["injected"] is True and q[n]["final_present"] is True and q[n+"_unknown_resync"]["unchanged"] is True and q[n+"_unknown_resync"]["retry_collision_preserved"] is True and q[n]["source_sha256"]==q[n+"_unknown_resync"]["source_sha256"],"actual uncertainty")
    for n,size in (("actual_capture_fault",1048736),("actual_stage_signal",100)):need(q[n]["injected"] is True and q[n]["source_bytes"]==size,"actual stale source")
    for n in ("capture_quarantine","stage_quarantine","quarantine_sync_fault"):need(q[n]["preserved"] is True and q[n]["retry_exact"] is True,"archive and retry")
    for n in ("capture_collision","stage_collision"):need(q[n]["preserved"] is True,"collision")
    for n in ("known_success","known_negative","unknown_success","confirm_sync_fault"):need(q[n]["unchanged"] is True,"confirmation")
    print("39 actual owner recovery groups; actual injected postcommit exit26, stale capture/stage, preserved quarantine, unknown exit8; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
