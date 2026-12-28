"""External stored actual replay evidence consistency check."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text());b=(R/"dbes-supervised-publish").read_bytes()
    need(d["schema"]=="PZDBES-INTEGRATED-SUPERVISED-PUBLICATION-LAB-1" and d["pipeline_bytes"]==len(b)==40070 and d["pipeline_sha256"]==hashlib.sha256(b).hexdigest(),"identity")
    need(d["authority_unchanged"] is True and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False,"claim boundary")
    rows=d["cases"];q={r["case"]:r for r in rows};need(len(rows)==len(q)==36,"inventory")
    for n in ("initial_authority","final_authority"):
        r=q[n];need(r["pipeline_exit"]==r["outcome"]==r["raw_wait"]==0 and r["published_bytes"]==872 and r["payload_sha256"]==q["initial_authority"]["payload_sha256"],"authority")
    for n in ("initial","recovery_as","recovery_fsize","recovery_nofile","recovery_timeout"):
        for suffix,size in (("_build",1048736),("_inspect",240)):
            key=(n+suffix if n=="initial" else n if suffix=="_build" else n+suffix)
            r=q[key];need(r["pipeline_exit"]==r["outcome"]==r["raw_wait"]==0 and r["published_bytes"]==size and r["payload_sha256"]==q["initial"+suffix]["payload_sha256"],"recovery")
    for n in ("as","fsize","nofile","timeout"):
        r=q[n];need(r["pipeline_exit"]==(11 if n=="timeout" else 10) and r["outcome"]==(2 if n=="timeout" else 1) and r["raw_wait"]!=0 and r["published_bytes"]==160,"negative publication")
    need(q["timeout"]["raw_wait"]==9,"inner kill")
    for n in ("unknown","caller_exit","missing_dest","same_authority","opath","not_directory","wrong_mode"):need(q[n]["pipeline_exit"]==30,"admission")
    for n in ("capture_regular","capture_symlink","stage_regular","stage_symlink","final_regular","final_symlink"):need(q[n]["pipeline_exit"]==(32 if n.startswith("capture") else 24) and q[n]["preserved"] is True,"name collision")
    need(q["setup_limit"]["pipeline_exit"]==31,"setup refusal")
    for n,c in (("supervisor_signal",33),("outer_deadline",35)):need(q[n]["pipeline_exit"]==c and q[n]["injected_child_reaped"] is True and "supervisor" in q[n]["observed_sealed_children"],"intervention")
    need(q["outer_deadline"]["elapsed_s"]>=8,"outer deadline")
    need({k for r in rows for k in r.get("observed_sealed_children",[])}=={"supervisor","publisher"},"component readbacks")
    for i in range(4):
        r=q["concurrent_"+str(i)];need(sorted(r["pipeline_exits"]) in ([0,24],[0,32]) and r["final_exact"] is True and r["payload_sha256"]==q["initial_build"]["payload_sha256"],"race")
    print("36 actual integrated groups: 16 genuine, 7 admission, 6 collisions, 1 setup refusal, 2 interventions, 4 races; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
