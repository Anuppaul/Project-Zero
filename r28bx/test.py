"""Offline evidence checks for actual recorded samples; no fake live measurements."""
import copy
import json
from report import ROOT,summarize
def main():
    recorded=json.loads((ROOT/"r28bx/observation.json").read_bytes())
    runs=recorded["runs"]
    assert summarize(runs)==recorded
    checks=["actual three-run evidence and summaries exact"]
    def reject(label,modify):
        bad=copy.deepcopy(runs);modify(bad)
        try:summarize(bad)
        except (ValueError,KeyError,TypeError):checks.append(label)
        else:raise AssertionError(label)
    reject("missing sample run refused",lambda a:a.pop())
    reject("wire regression refused",lambda a:a[0]["results"][0].update(status="FAIL"))
    reject("missing PSS refused",lambda a:a[0]["measurements"][0]["memory"].pop("pss_kib"))
    reject("zero RSS refused",lambda a:a[0]["measurements"][0]["memory"].update(rss_kib=0))
    reject("invalid PSS refused",lambda a:a[0]["measurements"][0]["memory"].update(pss_kib=2**40))
    reject("unresolved mapping refused",lambda a:a[0]["measurements"][1].update(unresolved_mapped_files=1))
    reject("ELF logical byte mismatch refused",lambda a:a[0]["measurements"][1].update(elf_logical_bytes=0))
    def hash_change(a):
        m=a[0]["measurements"][1]
        next(e for e in m["elf_files"] if e["scope"]=="candidate")["sha256"]="0"*64
    reject("candidate mapped ELF hash mismatch refused",hash_change)
    reject("phase substitution refused",lambda a:a[0]["measurements"][1].update(label="fake"))
    reject("host absolute path refused",lambda a:next(e for e in a[0]["measurements"][0]["elf_files"] if e["scope"]=="host").update(name="/private/path"))
    assert recorded["production"]=="NOT_ACCEPTED" and recorded["gate_promoted"] is False
    checks.append("production disposition unchanged")
    for label in checks:print(label+": PASS")
    print(len(checks),"evidence groups passed")
if __name__=="__main__":main()
