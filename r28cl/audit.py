"""Verify exact bundle, inventory, recorded failure groups and claim boundary."""
import hashlib,json,signal,sys
from pathlib import Path
from layout import PINS
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text());b=(R/"dbes-marked-release-candidate").read_bytes()
    artifact=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    payload=[dict(name=Path(n).name,bytes=s,sha256=h) for n,s,h in PINS]
    need(len(b)==62400 and bytes.fromhex((R/"dbes-marked-release-candidate.hex").read_text())==b and b.endswith(b"".join((R.parent/n).read_bytes() for n,_,_ in PINS)),"literal bundle")
    manifest=json.loads((R/"MANIFEST.json").read_text())
    need(manifest==dict(schema="PZDBES-MARKED-RELEASE-1",manager=artifact,payload=payload,install_mode="0500",production="NOT_ACCEPTED"),"manifest")
    need(d["schema"]=="PZDBES-MARKED-RELEASE-LAB-1" and d["artifact"]==artifact and d["payload"]==payload and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False,"evidence boundary")
    q={r["case"]:r for r in d["cases"]};need(len(q)==len(d["cases"])==45,"inventory")
    def chk(n,**kw):need(q[n]==dict(case=n,**kw),n)
    for n,c in (("empty_verify",3),("empty_activate",3),("empty_rollback",3),("unknown_selector",1),("missing_ack",1),("wrong_ack",1),("extra_arg",1),("opath",1),("wrong_parent_mode",1),("shared_ofd_busy",40),("flock_fault",41),("install",0),("verify_disabled",0),("duplicate_install",2),("activate",0),("verify_active",0),("duplicate_activate",2),("wrong_state_verify",2),("rollback",0),("verify_rollback",0),("reactivate",0),("tampered_rollback",3),("stage_existing",2),("disabled_symlink",2),("active_directory",2)):
        chk(n,exit=c)
    chk("installed_build_confirm_state",verified=True,payload_sha256="1413fe490ed48988f6eebd739e0cc66f673b6904bd3e14f66997739e2eec3a80")
    chk("installed_inspect",verified=True,payload_sha256="d2e8c3fb98a2fec0e4fec4a5910b4d4cd5fd1ed592f72e2786300aba27b081b1")
    chk("installed_quarantine_retry",verified=True,marker_preserved=True,retry_exact=True)
    chk("reactivated_exact",verified=True,authority_unchanged=True)
    for n in ("mixed_unmarked","same_size_tamper","extra_file","missing_file","symlink_file","hardlink_file","wrong_file_mode"):
        chk(n,verify_exit=3,activate_exit=3,unchanged_state=True)
    for n,c in (("file_sync_fault",4),("stage_sync_fault",4),("rename_install_fault",4),("partial_write_signal",-signal.SIGXFSZ)):
        chk(n,exit=c,stage_retained=True,subsequent_refusal=True)
    for n in ("activation_rename_fault","rollback_rename_fault"):chk(n,exit=4,source_preserved=True)
    for n in ("install_parent_sync","activate_parent_sync","rollback_parent_sync"):chk(n,exit=5,destination_exact=True,resync_fault=4,resync_success=0)
    print("45 actual native candidate groups; exact installed execution; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
