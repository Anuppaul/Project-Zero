import copy
import json
from pathlib import Path
import sys
from test import HERE,GOOD,GUARD_SHA,PAYLOAD_SHA,DELEGATE_SHA,need
FAULTS=[("as_refusal",dict(GOOD,**{"as":2097152})),("fsize_refusal",dict(GOOD,fsize=524288)),("nofile_refusal",dict(GOOD,nofile=128)),("external_deadline",GOOD)]
SETUP=[("unknown_selector",64),("extra_argv",64),("missing_authority_fd",65),("inherited_hard_no_raise",66),("inherited_soft_no_raise",66)]
def readback(r,profile,required=True):
    if required:need(r["readbacks"],"missing native readback")
    for x in r["readbacks"]:
        need(x["soft_and_hard"]==profile and x["no_new_privs"] is True and x["unrelated_fd_closed"] is True and x["seals"]==63,"authority/readback mismatch")
        if x["image_kind"]=="embedded_dispatcher":expected=(PAYLOAD_SHA,25357)
        elif x["image_kind"]=="sealed_delegate":expected=(DELEGATE_SHA,65712)
        else:raise ValueError("unexpected executable")
        need((x["executable_sha256"],x["executable_bytes"])==expected,"sealed executable mismatch")
def audit(data):
    need(data["schema"]=="PZDBES-NATIVE-RESOURCE-GUARD-LAB-1" and data["guard_sha256"]==GUARD_SHA and data["guard_bytes"]==27980 and data["embedded_dispatcher_sha256"]==PAYLOAD_SHA,"guard identity")
    need(data["authority_unchanged"] is True and data["production"]=="NOT_ACCEPTED" and data["gate_promoted"] is False and data["managed_modified"] is False,"authority boundary")
    need(data["native_wall_supervisor"] is False and data["cpu_exhaustion_tested"] is False and data["artifact_corruption_refusals"]==3,"scope")
    expected=["initial_build"]
    for label,_ in FAULTS:expected.extend([label,"recovery_"+label])
    expected.extend(n for n,_ in SETUP);expected.append("final_build")
    rows=data["cases"];need([r["case"] for r in rows]==expected,"case inventory")
    clean=rows[0]["build"]["stdout_sha256"];report=rows[0]["inspect"]["stdout_sha256"]
    profiles=dict(FAULTS);setup=dict(SETUP)
    observed=set()
    for r in rows:
        name=r["case"]
        if "build" in r:
            for key,selector,size,digest in [("build","build-v2",1048576,clean),("inspect","inspect",80,report)]:
                x=r[key];readback(x,GOOD,required=(key=="build"))
                need(x["selector"]==selector and x["exit_code"]==0 and x["stderr_bytes"]==0 and x["stdout_bytes"]==size and x["stdout_sha256"]==digest and x["deadline_killed"] is False,"recovery mismatch")
                observed.update(y["image_kind"] for y in x["readbacks"])
        else:
            x=r["failure"]
            if name in setup:
                need(x["exit_code"]==setup[name] and x["stdout_bytes"]==x["stderr_bytes"]==0 and x["readbacks"]==[],"setup refusal")
            else:
                readback(x,profiles[name])
                need(x["exit_code"]!=0 and x["stdout_sha256"]!=clean and r["failed_output_discarded"] is True,"failed output admitted")
                if name=="fsize_refusal":need(x["stdout_bytes"]<=524288,"file bound")
                if name=="external_deadline":
                    need(x["exit_code"]==-9 and x["deadline_killed"] is True and x["stdout_bytes"]==0 and any(y["image_kind"]=="sealed_delegate" for y in x["readbacks"]),"external deadline")
                else:need(x["deadline_killed"] is False,"unexpected deadline")
    need(observed=={"embedded_dispatcher","sealed_delegate"},"independent live image evidence absent")
    return dict(cases=len(rows),build_sha256=clean,inspect_sha256=report,setup_refusals=5,constrained_refusals=4,recoveries=4,production=data["production"])
def main():
    data=json.loads((HERE/"observation.json").read_bytes())
    summary=audit(data)
    if len(sys.argv)==2:
        need(audit(json.loads(Path(sys.argv[1]).read_bytes()))==summary,"fresh replay mismatch")
        print("actual fresh guard semantic replay matched")
        return
    tests=["15 actual native guard case groups"]
    def reject(label,fn):
        d=copy.deepcopy(data);fn(d)
        try:audit(d)
        except (ValueError,KeyError,TypeError):tests.append(label)
        else:raise AssertionError(label)
    reject("guard identity substitution refused",lambda d:d.update(guard_sha256="0"*64))
    reject("live executable substitution refused",lambda d:d["cases"][0]["build"]["readbacks"][0].update(executable_sha256="0"*64))
    reject("seal downgrade refused",lambda d:d["cases"][0]["build"]["readbacks"][0].update(seals=31))
    reject("limit readback substitution refused",lambda d:d["cases"][0]["build"]["readbacks"][0]["soft_and_hard"].update(nofile=1024))
    reject("unrelated FD retention refused",lambda d:d["cases"][0]["build"]["readbacks"][0].update(unrelated_fd_closed=False))
    reject("changed recovery output refused",lambda d:d["cases"][-1]["build"].update(stdout_sha256="0"*64))
    reject("setup authority bypass refused",lambda d:next(r for r in d["cases"] if r["case"]=="inherited_soft_no_raise")["failure"].update(exit_code=0))
    reject("false native wall supervision refused",lambda d:d.update(native_wall_supervisor=True))
    reject("production promotion refused",lambda d:d.update(production="ACCEPTED"))
    for t in tests:print(t+": PASS")
    print(len(tests),"evidence groups passed")
if __name__=="__main__":main()
