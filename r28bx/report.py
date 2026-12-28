"""Observed measurements, not deterministic thresholds or acceptance."""
import collections
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parent.parent
LABELS=["idle_interpreter","initialized_server","after_workload_before_shutdown"]
FIELDS=["rss_kib","pss_kib","private_kib","swap_kib","peak_rss_kib"]
def require(ok,msg):
    if not ok:raise ValueError(msg)
def validate(runs):
    old=json.loads((ROOT/"r28br/wire-observation.json").read_bytes())["cases"]
    bom=json.loads((ROOT/"r28bw/sbom.json").read_bytes())
    expected={e["path"]:(e["bytes"],e["sha256"]) for p in bom["packages"] for e in p["elf_files"]}
    require(len(runs)==3,"sample count")
    for run in runs:
        require(run["results"]==old and len(old)==63,"wire regression")
        require([m["label"] for m in run["measurements"]]==LABELS,"sample phases")
        for m in run["measurements"]:
            require(set(m["memory"])==set(FIELDS) and all(type(v) is int and v>=0 for v in m["memory"].values()),"memory format")
            a=m["memory"]
            require(a["rss_kib"]>0 and a["pss_kib"]>0 and a["pss_kib"]<=a["rss_kib"] and a["private_kib"]<=a["rss_kib"] and a["peak_rss_kib"]>0,"memory consistency")
            require(m["unresolved_mapped_files"]==0 and m["elf_files"] and m["elf_logical_bytes"]==sum(e["bytes"] for e in m["elf_files"]),"loader evidence unresolved")
            candidate=[]
            for e in m["elf_files"]:
                require(type(e["bytes"]) is int and e["bytes"]>0 and len(e["sha256"])==64 and e["scope"] in ("candidate","host"),"mapped file shape")
                if e["scope"]=="candidate":
                    prefix="lib/python3.12/site-packages/"
                    require(e["name"].startswith(prefix),"candidate mapping outside site")
                    name=e["name"][len(prefix):]
                    require(expected.get(name)==(e["bytes"],e["sha256"]),"candidate ELF identity mismatch")
                    candidate.append(name)
                else:require("/" not in e["name"],"private host path")
            require(len(set(candidate))==len(candidate),"duplicate candidate ELF")
            if m["label"]=="idle_interpreter":require(not candidate,"idle loaded candidate ELF")
            else:require(candidate,"server candidate ELF absent")
    return bom

def summarize(runs):
    bom=validate(runs)
    summary={}
    for i,label in enumerate(LABELS):
        samples=[r["measurements"][i] for r in runs]
        summary[label]=dict(metrics_kib={k:dict(min=min(m["memory"][k] for m in samples),median=statistics.median(m["memory"][k] for m in samples),max=max(m["memory"][k] for m in samples)) for k in FIELDS},
                            mapped_elf_counts=[len(m["elf_files"]) for m in samples],
                            mapped_elf_logical_bytes=[m["elf_logical_bytes"] for m in samples],
                            candidate_elf_counts=[sum(e["scope"]=="candidate" for e in m["elf_files"]) for m in samples])
    return dict(schema="PZDBES-CANDIDATE-PROCESS-FOOTPRINT-1",scope="SAME_HOST_OWNED_WIRE_SERVER_PROCESSES_ONLY",
                candidate_identity=bom["package_tree_identity"],wire_cases_per_run=63,repeats=3,summary=summary,runs=runs,
                production="NOT_ACCEPTED",gate_promoted=False,managed_modified=False)
if __name__=="__main__":
    tmp,out=map(Path,sys.argv[1:])
    runs=[json.loads((tmp/f"run-{i}.json").read_bytes()) for i in (1,2,3)]
    data=summarize(runs)
    out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print(json.dumps(data["summary"],sort_keys=True,indent=2))
