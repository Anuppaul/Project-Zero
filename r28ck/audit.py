"""Verify exact recorded inventory, statuses, and artifact identity."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text());b=(R/"dbes-recovery-state").read_bytes()
    need(len(b)==6795 and bytes.fromhex((R/"dbes-recovery-state.hex").read_text())==b,"literal identity")
    need(d["schema"]=="PZDBES-RECOVERY-STATE-LAB-1" and d["artifact"]==dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()) and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False,"identity/claim boundaries")
    q={r["case"]:r for r in d["cases"]};need(len(q)==len(d["cases"])==36,"case inventory")
    def chk(n,**kw):need(q[n]==dict(case=n,**kw),n)
    for n,a,c,p,s in (
        ("empty",0,0,0,0),("empty_sync",1,0,0,0),("intent",0,3,1,0),("partial_intent",0,4,1,1),
        ("symlink",0,4,1,1),("directory",0,4,4,4),("hardlink",0,4,2,2),("wrong_file_mode",0,4,2,2),
        ("oversize",0,4,4,4),("short_final",0,4,8,8),("capture_stage",0,2,6,0),("archives_only",0,0,112,0),
        ("actual_final",1,1,8,0),("mixed_final_capture",1,2,10,0),("final_with_archive",0,1,40,0),
        ("actual_root_crash_inventory",1,2,2,0),("postunlink_reconciled",1,1,8,0),("actual_stale_intent",1,3,1,0),
        ("actual_intent_archive",1,0,16,0),("actual_recovered_final",0,1,24,0)):
        chk(n,exit=0,action=a,classification=c,present=p,suspect=s)
    for n,c in (("wrong_ack",1),("missing_ack",1),("extra",1),("wrong_selector",1),("regular_stdout",1),("opath",1),("wrong_mode",1),("shared_ofd_busy",40),("flock_fault",41),("lookup_fault",43),("sync_fault",44),("actual_live_lease",40)):
        chk(n,exit=c,no_report=True)
    chk("second_sample_disagreement",exit=45,no_report=True,site_injected=True)
    chk("actual_root_crash_retry",root_exit=50,retry_exact=True)
    chk("actual_postunlink_fault",exit=56,site_injected=True,site_rip=0x400b96,unknown_confirm=8,retry_collision=24,final_preserved=True)
    chk("authority_unchanged",verified=True)
    print("36 actual recovery-state groups; exact post-unlink site fault; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
