"""External fail-closed mutation checks for the new acceptance matrix."""
import copy,json
from pathlib import Path
import qualify as Q
from matrix import matrix
R=Path(__file__).resolve().parent
def main():
    d=Q.jsonread(R/"observation.json");source=Q.verify_sources();art=Q.artifacts();expected=matrix(d,source,art)
    Q.need(expected==Q.jsonread(R/"acceptance.json"),"matrix readback")
    tests=[]
    def reject(n,mutate):
        x=copy.deepcopy(d);mutate(x)
        try:matrix(x,source,art)
        except (ValueError,KeyError,TypeError):tests.append(n)
        else:raise ValueError("accepted "+n)
    reject("production promotion",lambda x:x.update(production="ACCEPTED"))
    reject("gate promotion",lambda x:x.update(gate_promoted=True))
    reject("project complete",lambda x:x.update(project_complete=True))
    reject("owner acceptance",lambda x:x.update(owner_physical_acceptance=True))
    reject("independent reviewer",lambda x:x.update(external_review_observed=True))
    reject("old gate promoted",lambda x:x.update(prior_gate_replay_exit=0))
    reject("new strict gate promoted",lambda x:x.update(latest_strict_exit=0))
    reject("source count substitution",lambda x:x.update(source_files_verified=0))
    reject("artifact SHA substitution",lambda x:next(iter(x["artifacts"].values())).update(sha256="0"*64))
    reject("suite omission",lambda x:x["suites"].pop("r28cn"))
    reject("case count inflation",lambda x:x.update(case_groups=10000))
    reject("suite failed replay",lambda x:x["suites"]["r28cm"].update(fresh_replay="FAIL"))
    reject("suite inventory substitution",lambda x:x["suites"]["r28cn"].update(case_ids_sha256="0"*64))
    reject("baseline substitution",lambda x:x.update(baseline_commit="0"*40))
    for n in tests:print(n+": refused")
    print(len(tests),"external matrix mutation refusals")
if __name__=="__main__":main()
