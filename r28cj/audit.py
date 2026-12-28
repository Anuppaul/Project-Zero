"""Validate evidence inventory and immutable native artifact identity."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text());art={}
    for n,size in (("dbes-marked-lifecycle-guardian",44506),("dbes-lab-marked-lifecycle-guardian",4543),("dbes-marked-receipt-quarantine",1849),("dbes-marked-receipt-confirm",4317)):
        b=(R/n).read_bytes();need(len(b)==size and bytes.fromhex((R/(n+".hex")).read_text())==b,"artifact");art[n]=dict(bytes=size,sha256=hashlib.sha256(b).hexdigest())
    need(d["schema"]=="PZDBES-MARKED-GUARDIAN-LAB-1" and d["artifacts"]==art and d["authority_unchanged"] is True and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False,"claim boundary")
    q={r["case"]:r for r in d["cases"]};need(len(q)==len(d["cases"])==28,"inventory")
    def check(n,**want):need(all(q[n][k]==v for k,v in want.items()),n)
    for n,source in (("initial_authority","initial_authority"),("final_authority","initial_authority"),("initial_build","initial_build"),("initial_inspect","initial_inspect")):
        check(n,exit=0,verified=True,marker_removed=True,payload_sha256=q[source]["payload_sha256"])
    check("clean_confirmation",exit=0)
    for n in ("as","fsize","nofile","timeout"):
        check(n,exit=11 if n=="timeout" else 10,verified=True,marker_removed=True,payload_sha256=hashlib.sha256(b"").hexdigest())
        for pre,s in (("retry_","initial_build"),("inspect_","initial_inspect")):check(pre+n,exit=0,verified=True,marker_removed=True,payload_sha256=q[s]["payload_sha256"])
    check("postcommit",exit=26,marker_removed=True,unknown_confirm=8)
    for n in ("marker_file_sync","marker_directory_sync","marker_unlink_fault"):check(n,exit=55,retry_blocked=True,owner_quarantine=True,retry_exact=True)
    for n in ("empty","malformed","symlink","directory"):check(n,exit=54,recovery_blocked=True)
    check("owner_restrictions",wrong_ack=1,wrong_inode=2,collision=3,preserved=True)
    for lab in (False,True):check(("lab" if lab else "real")+"_guardian_loss",guardian_exit=-9,lease_released=True,marker_retained=True,writer_blocked=True,recovery_blocked=True,owner_quarantine=True,retry_exact=True,live_orphan_observed=lab)
    print("28 actual marked guardian groups; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
