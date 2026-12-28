"""Exact recorded inventory and immutable artifact audit, external only."""
import hashlib,json,signal,sys
from pathlib import Path
from layout import PINS,RUNTIME
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text());b=(R/"dbes-compatible-release-bootstrap").read_bytes();artifact=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    need(len(b)==136509 and bytes.fromhex((R/"dbes-compatible-release-bootstrap.hex").read_text())==b,"literal identity")
    need(b.endswith(b"".join((R.parent/p).read_bytes() for p,_,_ in PINS)),"embedded component identity")
    members=lambda pins:[dict(name=Path(p).name,bytes=n,sha256=h) for p,n,h in pins]
    manifest=json.loads((R/"MANIFEST.json").read_text())
    need(manifest==dict(schema="PZDBES-COMPATIBLE-RELEASE-1",bootstrap=artifact,control=members(PINS),runtime=members(RUNTIME),production="NOT_ACCEPTED"),"manifest")
    need(d["schema"]=="PZDBES-COMPATIBLE-HANDOFF-LAB-1" and d["artifact"]==artifact and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False and d["owner_physical_acceptance"] is False,"claim boundary")
    q={r["case"]:r for r in d["cases"]};need(len(q)==len(d["cases"])==55,"inventory")
    def chk(n,**kw):need(q[n]==dict(case=n,**kw),n)
    for n,c in (("empty_verify",3),("unknown_selector",1),("resync_missing_ack",1),("resync_wrong_ack",1),("install_extra",1),("wrong_control_mode",1),("opath_control",1),("shared_control_lock",40),("control_flock_fault",41),("install",0),("verify",0),("duplicate_install",2),("resync",0)):
        chk(n,exit=c)
    for n,s in (("handoff_disabled",1),("handoff_active",2),("after_owner_release_quarantine",2),("postrollback_disabled",1),("resynced_control_handoff",2)):chk(n,exit=0,state=s,record_exact=True)
    for n,c in (("runtime_missing",3),("active_missing",2),("aliased_parents",1),("runtime_is_control_tree",1),("regular_stdout",1),("wrong_runtime_mode",1),("opath_runtime",1),("shared_runtime_lock",40),("runtime_flock_fault",41),("live_runtime_busy",40),("real_release_intent_block",54),("postrollback_active_refusal",2),("old_manager",3),("same_size_dispatch",3),("extra_control",3),("missing_helper",3),("runtime_mixed_unmarked",3),("runtime_extra",3),("runtime_symlink",3),("runtime_other_state",2),("runtime_stage",2),("runtime_marker_symlink",54),("runtime_marker_empty",54),("stale_control_stage",2)):
        chk(n,exit=c,no_report=True)
    chk("installed_control_dispatch",verified=True,payload_sha256="1413fe490ed48988f6eebd739e0cc66f673b6904bd3e14f66997739e2eec3a80")
    chk("installed_inspect",verified=True,payload_sha256="d2e8c3fb98a2fec0e4fec4a5910b4d4cd5fd1ed592f72e2786300aba27b081b1")
    chk("installed_root_crash_recovery",exit=50,retry_exact=True)
    chk("installed_release_recovery",retry_exact=True);chk("authority_unchanged",verified=True)
    for n,c in (("control_file_sync",4),("control_rename_fault",4),("control_partial_signal",-signal.SIGXFSZ)):chk(n,exit=c,stage_preserved=True)
    chk("control_postcommit_sync",exit=5,exact_preserved=True,resync_success=True)
    for n in ("truncated","magic","scope","pin"):chk("decoder_"+n,rejected=True)
    print("51 native compatibility groups + 4 external decoder refusals; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
