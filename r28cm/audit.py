"""External exact evidence audit and artifact identity."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text());art={}
    for n,s in (("dbes-active-release-dispatch",66152),("dbes-lifetime-release-manager",62486),("dbes-release-intent-quarantine",1656)):
        b=(R/n).read_bytes();need(len(b)==s and bytes.fromhex((R/(n+".hex")).read_text())==b,n);art[n]=dict(bytes=s,sha256=hashlib.sha256(b).hexdigest())
    need(d["schema"]=="PZDBES-ACTIVE-DISPATCH-LAB-1" and d["artifacts"]==art and d["authority_unchanged"] is True and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False,"artifact/claim boundary")
    q={r["case"]:r for r in d["cases"]};need(len(q)==len(d["cases"])==41,"inventory")
    def chk(n,**kw):need(q[n]==dict(case=n,**kw),n)
    for n,c in (("disabled_refusal",61),("unknown",60),("guard_extra",60),("guard_bad",60),("confirm_bad_exit",60),("quarantine_bad_ack",60),("state_wrong_ack",60),("no_selector",60),("parent_alias",60),("active_alias",60),("shared_ofd_busy",64),("lease_fault",65),("seal_fault",63),("installed_confirm",0),("unknown_exit_confirm",8),("data_intent_quarantine",0),("tree_mixed_unselected",62),("tree_extra",62),("tree_symlink",62),("mixed_state",61),("empty_marker",66),("symlink_marker",66),("directory_marker",66)):
        chk(n,exit=c)
    auth=q["initial_authority"]["payload_sha256"]
    for n,h in (("initial_authority",auth),("final_authority",auth),("initial_build","1413fe490ed48988f6eebd739e0cc66f673b6904bd3e14f66997739e2eec3a80"),("initial_inspect","d2e8c3fb98a2fec0e4fec4a5910b4d4cd5fd1ed592f72e2786300aba27b081b1")):chk(n,exit=0,verified=True,payload_sha256=h)
    for n in ("installed_snapshot","installed_reconcile"):chk(n,exit=0,report_exact=True)
    for n in ("as","fsize","nofile","timeout"):chk("negative_"+n,exit=11 if n=="timeout" else 10,verified=True,payload_sha256=hashlib.sha256(b"").hexdigest())
    chk("data_recovery_exact",verified=True)
    for n in ("release_sync_fault","release_file_sync","release_unlink_fault"):chk(n,exit=67,blocked=True,owner_quarantine=True)
    chk("release_postunlink",exit=68,site_injected=True,final_preserved=True,unknown_confirm=8,owner_resync=True)
    chk("release_quarantine_refusals",wrong_ack=1,wrong_inode=2,collision=3,preserved=True)
    for loss in (False,True):chk("dispatcher_loss" if loss else "live_runtime",exit=-9 if loss else 50,verified_sealed_installed=True,live_transition_blocked=True,descendants_gone=True,release_marker_retained=loss,exact_retry=True)
    print("41 actual release-dispatch groups; real dispatcher loss; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
