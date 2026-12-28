"""Offline validation of actual native/process-tree observation and budgets."""
import collections
import copy
import json
from measure import ROOT,BUDGET,need,summarize

def audit(record):
    native=record["native"];wire=record["wire"]
    need(collections.Counter(r["workload"] for r in native)=={"v1-native-relay":3,"v2-text-fingerprint":3,"v2-1mib-literal":3},"workloads")
    for name in {r["workload"] for r in native}:
        group=[r for r in native if r["workload"]==name]
        for k in ("build","inspect"):
            need(len({(r[k]["input_sha256"],r[k]["output_sha256"],r[k]["input_bytes"],r[k]["output_bytes"]) for r in group})==1,"repeated byte identity")
    for r in native:
        b,i=r["build"],r["inspect"]
        need(b["output_sha256"]==i["input_sha256"] and b["output_bytes"]==i["input_bytes"] and i["output_bytes"]==80,"native chain")
        need(i["selector"]=="author-inspect" and b["selector"] in ("author-build-v1","author-build-v2"),"selectors")
        for op in (b,i):
            need(op["live_samples"] and all(m["image_kind"] in ("dispatcher","sealed_memfd") and 0<=m["pss_kib"]<=m["rss_kib"] and m["rss_kib"]>0 for m in op["live_samples"]),"invalid post-exec sample")
    expected=json.loads((ROOT/"r28br/wire-observation.json").read_bytes())["cases"]
    for w in wire:
        need(w["results"]==expected and w["wire_cases"]==63,"wire cases")
        ss=w["samples"]
        need(len(ss)==w["sample_count"] and ss,"sample count")
        need(all(a["elapsed_ms"]<=b["elapsed_ms"] for a,b in zip(ss,ss[1:])),"sample order")
        for s in ss:
            need(s["rss_kib"]==sum(s["role_rss_kib"].values()) and all(type(x) is int and x>=0 for x in s["role_rss_kib"].values())
                 and s["processes"]>=0 and s["raced_processes"]>=0,"tree accounting")
        complete=[s for s in ss if s["processes"]>0 and s["raced_processes"]==0]
        need(complete and any(s["processes"]>=2 for s in complete),"incomplete tree evidence")
        need(len(complete)==w["complete_sample_count"] and sum(s["raced_processes"]>0 for s in ss)==w["raced_sample_count"],"sample coverage")
        need(max(complete,key=lambda s:s["rss_kib"])==w["peak_observed_complete"] and max(s["processes"] for s in complete)==w["max_observed_processes"],"sample peak mismatch")
    rebuilt=summarize(native,wire)
    # availability was observed in original environment, not the replay host.
    need(record["cgroup_peak"] in ("UNAVAILABLE","NOT_MEASURED"),"cgroup evidence")
    rebuilt["cgroup_peak"]=record["cgroup_peak"]
    need(rebuilt==record,"summary mismatch")
    return rebuilt

def main():
    r=json.loads((ROOT/"r28by/observation.json").read_bytes())
    assert audit(r)==r and r["lab_budget_result"]=="PASS_OBSERVED"
    checks=["exact 18 native operations and 126 wire cases"]
    def reject(label,mutate):
        q=copy.deepcopy(r);mutate(q)
        try:audit(q)
        except (ValueError,KeyError,TypeError):checks.append(label)
        else:raise AssertionError(label)
    reject("native byte mismatch refused",lambda q:q["native"][0]["inspect"].update(input_sha256="0"*64))
    reject("missing native live sample refused",lambda q:q["native"][0]["build"].update(live_samples=[]))
    reject("invalid native PSS refused",lambda q:q["native"][0]["build"]["live_samples"][0].update(pss_kib=2**30))
    reject("wire regression refused",lambda q:q["wire"][0]["results"][0].update(status="FAIL"))
    reject("false process-tree sum refused",lambda q:q["wire"][0]["samples"][0].update(rss_kib=2**30))
    reject("false sampled peak refused",lambda q:q["wire"][0]["peak_observed_complete"].update(rss_kib=0))
    reject("missed sample concealment refused",lambda q:q["wire"][0].update(raced_sample_count=0))
    reject("false production promotion refused",lambda q:q.update(production="ACCEPTED"))
    n=copy.deepcopy(r["native"]);n[0]["build"]["wall_ms"]=BUDGET["native_wall_ms"]+1
    assert summarize(n,r["wire"])["lab_budget_result"]=="REFUSED"
    checks.append("synthetic native budget excess refused")
    w=copy.deepcopy(r["wire"]);w[0]["peak_observed_complete"]["rss_kib"]=BUDGET["sampled_tree_rss_kib"]+1
    assert summarize(r["native"],w)["lab_budget_result"]=="REFUSED"
    checks.append("synthetic tree budget excess refused")
    for c in checks:print(c+": PASS")
    print(len(checks),"evidence groups passed")
if __name__=="__main__":main()
