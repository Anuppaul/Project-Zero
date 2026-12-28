"""Recorded resource-limit observations and actual replay validation."""
import copy
import json
from pathlib import Path
import sys
from limits import ROOT,GOOD,need

FAILURES=[
 ("address_space_exhaustion",dict(GOOD,**{"as":2097152})),
 ("regular_output_file_limit",dict(GOOD,fsize=524288)),
 ("descriptor_limit",dict(GOOD,nofile=128)),
 ("blocked_input_deadline",GOOD)]
EMPTY="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

def check_result(r,profile):
    need(r["profile"]==profile and r["readbacks"],"profile not observed")
    need(all(x["soft_and_hard"]==profile and x["image_kind"] in ("dispatcher","sealed_memfd") for x in r["readbacks"]),"bad native limit readback")
    need(type(r["exit_code"]) is int and type(r["stdout_bytes"]) is int and r["stdout_bytes"]>=0 and len(r["stdout_sha256"])==64,"result format")

def audit(data):
    need(data["schema"]=="PZDBES-NATIVE-RESOURCE-LIMIT-LAB-1" and data["normal_profile"]==GOOD,"schema/profile")
    need(data["authority_unchanged"] is True and data["managed_modified"] is False and data["gate_promoted"] is False and data["production"]=="NOT_ACCEPTED","authority boundary")
    need(data["cpu_exhaustion"]=="NOT_TESTED" and data["cgroup_limit"] in ("UNAVAILABLE","NOT_TESTED"),"unsupported scope")
    cases=data["cases"]
    expected=["initial_bounded_build"]
    for label,_ in FAILURES:expected.extend([label,"recovery_after_"+label])
    need([r["case"] for r in cases]==expected,"case inventory")
    clean=cases[0]["build"]["stdout_sha256"];report=cases[0]["inspect"]["stdout_sha256"]
    for i,r in enumerate(cases):
        if i%2==0:
            for k,size,digest,selector in (("build",1048576,clean,"author-build-v2"),("inspect",80,report,"author-inspect")):
                x=r[k];check_result(x,GOOD)
                need(x["selector"]==selector and x["exit_code"]==0 and x["stdout_bytes"]==size and x["stdout_sha256"]==digest
                     and x["stderr_bytes"]==0 and x["deadline_killed"] is False,"recovery not exact")
        else:
            label,profile=FAILURES[(i-1)//2];x=r["failure"];check_result(x,profile)
            need(x["selector"]=="author-build-v2" and x["exit_code"]!=0 and x["stdout_sha256"]!=clean
                 and r["failed_output_discarded"] is True,"failure admitted")
            if x["stdout_bytes"]==0:need(x["stdout_sha256"]==EMPTY,"empty output digest")
            if label=="regular_output_file_limit":need(x["stdout_bytes"]<=profile["fsize"],"file limit")
            if label=="blocked_input_deadline":
                need(x["deadline_killed"] is True and x["exit_code"]==-9 and x["stdout_bytes"]==0
                     and any(y["image_kind"]=="sealed_memfd" for y in x["readbacks"]),"deadline proof absent")
            else:need(x["deadline_killed"] is False,"misclassified deadline")
    return dict(cases=len(cases),successful_native_operations=10,limit_failures=4,recoveries=4,
                build_sha256=clean,inspect_sha256=report,production=data["production"])

def main():
    data=json.loads((ROOT/"r28bz/observation.json").read_bytes())
    summary=audit(data)
    if len(sys.argv)==2:
        live=json.loads(Path(sys.argv[1]).read_bytes())
        need(audit(live)==summary,"actual replay semantic mismatch")
        print("actual replay semantic evidence matches")
        return
    checks=["nine actual resource and recovery scenarios"]
    def reject(label,modify):
        q=copy.deepcopy(data);modify(q)
        try:audit(q)
        except (ValueError,KeyError,TypeError):checks.append(label)
        else:raise AssertionError(label)
    reject("missing kernel readback refused",lambda q:q["cases"][1]["failure"].update(readbacks=[]))
    reject("incorrect hard/soft limit refused",lambda q:q["cases"][1]["failure"]["readbacks"][0]["soft_and_hard"].update(**{"as":GOOD["as"]}))
    reject("false successful limit-exceeded output refused",lambda q:q["cases"][1]["failure"].update(exit_code=0))
    reject("file bound breach refused",lambda q:q["cases"][3]["failure"].update(stdout_bytes=1048576))
    reject("missing deadline kill refused",lambda q:q["cases"][7]["failure"].update(deadline_killed=False))
    reject("changed recovery image refused",lambda q:q["cases"][8]["build"].update(stdout_sha256="0"*64))
    reject("changed authority refused",lambda q:q.update(authority_unchanged=False))
    reject("unsupported CPU exhaustion claim refused",lambda q:q.update(cpu_exhaustion="PASS"))
    reject("production promotion refused",lambda q:q.update(production="ACCEPTED"))
    for label in checks:print(label+": PASS")
    print(len(checks),"evidence groups passed")

if __name__=="__main__":main()
