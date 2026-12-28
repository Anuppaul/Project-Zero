"""External stored observation consistency check."""
import hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(p):
    d=json.loads(p.read_text());b=(R/"dbes-receipt-publish").read_bytes()
    need(d["schema"]=="PZDBES-NATIVE-ATOMIC-RECEIPT-LAB-1" and d["publisher_bytes"]==len(b)==3990 and d["publisher_sha256"]==hashlib.sha256(b).hexdigest(),"identity")
    need(d["authority_unchanged"] is True and d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False,"claim boundaries")
    rows=d["cases"];q={r["case"]:r for r in rows}
    need(len(q)==len(rows)==39,"inventory")
    for n,size,code in (("actual_build",1048736,0),("actual_inspect",240,0),("actual_authority",872,0),("actual_as",160,10),("actual_fsize",160,10),("actual_nofile",160,10),("actual_timeout",160,11)):
        r=q[n];need(r["publisher_exit"]==0 and r["supervisor_exit"]==code and r["published_bytes"]==size and r["stage_absent"] is True,"actual")
    for n in ("final_regular","final_symlink","final_directory","final_hardlink","stage_regular","stage_symlink","stage_directory"):
        r=q[n];need(r["publisher_exit"]==4 and r["existing_preserved"] is True,"collision")
    for n in ("truncated","trailing","empty_input","wrong_selector","wrong_exit","magic","pin","payload_digest","payload","header_digest","semantic_rehash","lab_magic_rehash"):
        r=q[n];need(r["publisher_exit"]==2 and r["final_absent"] is True and r["stage_absent"] is True,"invalid receipt")
    for n in ("wrong_mode","opath","missing_fd","not_directory"):
        r=q[n];need(r["publisher_exit"]==1 and r["final_absent"] is True and r["stage_absent"] is True,"destination admission")
    for cap in (0,100,524288):
        r=q["file_limit_"+str(cap)];need(r["publisher_exit"]==5 and r["file_limit"]==cap and r["precommit_stage_cleaned"] is True and r["recovery_exact"] is True,"actual file limit")
    for i in range(6):
        r=q["concurrent_"+str(i)];need(sorted(r["publisher_exits"])==[0,4] and r["stage_absent"] is True and 0<=r["observed_complete_reads"]<=12,"race")
    print("39 actual publication case groups: 7 genuine, 7 collisions, 12 invalid, 4 destination, 3 write-failure recoveries, 6 concurrent races; production NOT_ACCEPTED")
if __name__=="__main__":audit(Path(sys.argv[1]) if len(sys.argv)>1 else R/"observation.json")
