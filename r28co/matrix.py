"""Cross-milestone acceptance inventory; no production authority or runtime."""
import argparse,collections,hashlib,json,sys
from pathlib import Path
import qualify as Q
ROOT=Q.ROOT;HERE=Q.HERE
def need(x,msg):
    if not x:raise ValueError(msg)
def audit(d,source_count,arts):
    need(d["schema"]=="PZDBES-FINAL-QUALIFICATION-LAB-1" and d["baseline_commit"]==Q.BASE,"scope/commit")
    need(d["production"]=="NOT_ACCEPTED" and d["gate_promoted"] is False and d["project_complete"] is False and d["owner_physical_acceptance"] is False and d["external_review_observed"] is False,"false promotion")
    need(d["source_files_verified"]==source_count and d["artifacts"]==arts,"source or literal identity")
    need(d["prior_gate_replay_exit"]==d["latest_strict_exit"]==3,"strict gate")
    need(set(d["suites"])==set(Q.SUITES) and d["case_groups"]==sum(Q.SUITES.values())==528,"suite inventory")
    for n,count in Q.SUITES.items():
        old=Q.jsonread(ROOT/n/"observation.json");r=d["suites"][n]
        expect=dict(schema=old["schema"],cases=count,case_ids_sha256=Q.sha(json.dumps(Q.cases(old),separators=(",",":")).encode()),semantic_audit="PASS",fresh_replay="PASS")
        need(r==expect,"suite "+n)
    h=d["host"];need(h["kernel"]=="Linux" and isinstance(h["arch"],str) and h["arch"],"host shape")
    for n in ("display_configured","wayland_configured","kvm_device_present"):need(type(h[n]) is bool,"host shape")
    need(h["private_unix_bind"] in ("AVAILABLE","BLOCKED"),"unknown host disposition")
    if h["private_unix_bind"]=="BLOCKED":need(type(h["private_unix_errno"]) is int and h["private_unix_errno"]>0,"probe error")
    return d
def matrix(d,source_count,arts):
    audit(d,source_count,arts)
    ab=Q.jsonread(ROOT/"r28ab/gate-audit.json");bv=Q.jsonread(ROOT/"r28bv/readiness.json")
    need(ab["dbes_production"]==bv["production"]=="NOT_ACCEPTED" and bv["gate_promoted"] is False and bv["project_complete"] is False and bv["historical_supported_lab_baseline"]==2993 and bv["new_external_acceptance_passes"]==0,"frozen gate boundary")
    identities=lambda g:[(x["gate"],x["phase"],x["status"]) for x in g]
    need(identities(ab["gates"])==identities(bv["gates"]) and len(bv["gates"])==27,"frozen gate inventory")
    counts=dict(collections.Counter(g["status"] for g in bv["gates"]));need(counts==bv["status_counts"]==ab["status_counts"],"frozen gate count")
    sb=Q.jsonread(ROOT/"r28bw/sbom.json");bx=Q.jsonread(ROOT/"r28bx/observation.json");by=Q.jsonread(ROOT/"r28by/observation.json");osv=Q.jsonread(ROOT/"r28bs/observation.json")
    candidate=bv["candidate"]
    need(candidate["identity"]==sb["package_tree_identity"]==bx["candidate_identity"] and (sb["package_count"],sb["dependency_edge_count"],sb["file_count"],sb["logical_file_bytes"])==(29,47,973,29218074),"optional identity")
    need(sb["legal_review"]=="NOT_PERFORMED" and sb["security_certification"] is False and bx["managed_modified"] is False and by["managed_modified"] is False,"optional boundary")
    need(osv["candidate_packages"]==29 and osv["candidate_advisory_reference_count"]==0 and osv["comprehensive_security_verified"] is False and osv["dependency_gate"]=="BLOCKED" and osv["installation_authorization_verified"] is False and osv["historical_groups_without_complete_fixed_event"]==1,"historical screen boundary")
    need(all(x["production"]=="NOT_ACCEPTED" and x["gate_promoted"] is False for x in (sb,bx,by,osv)),"scope")
    progress={
      "native-authoring":"Fresh R28-CA..CN: fixed native resource guard/supervisor, receipt pipeline and isolated exact authoring recovery",
      "flat-delivery":"Fresh R28-CL..CN: digest-pinned embedded controller, exact install, rollback, dispatch, control/runtime handoff; unsigned and cooperative",
      "runtime-security":"Fresh R28-CA..CN: limits, seals, owned-child wait, exact verification, independent leases, persistent intents; no hostile same-UID or broad containment",
      "native-sealed-supervision":"Fresh CA/CB/CD/CF/CI/CJ/CM cases: observed sealed chains, owned signals, drain, orphan stimulus and bounded failure/recovery",
      "native-report-publication":"Fresh CE/CF/CG/CJ/CK: actual atomic publication, no-overwrite, stale capture/stage recovery and fsync-only uncertainty; no physical power-loss evidence",
      "native-admission-receipt":"Fresh CC verifier test set plus CE..CN exact receipt and owner handoff; unsigned, no independently authenticated provenance",
      "dependency-record":"Historical exact wheel and isolated 29 package SBOM, still unapproved managed CA discrepancy",
      "legal-vulnerability":"Historical authorized zero returned OSV advisory references for candidate, one historical unresolved fixed-event group; SBOM declarations only; no fresh query",
      "dependency-footprint":"Historical same-host 189 wire cases and 126 wire + 18 native operations with bounded observed resources; no production peak guarantee",
      "current-node-wire":"Historical isolated and restored candidate wire evidence, not live external provider",
      "actual-local-display-path":"Current cloud private AF_UNIX probe "+d["host"]["private_unix_bind"]+"; no target acceptance",
      "physical-desktop":"Current cloud has no authorized physical witness; prior owner-reported mismatch not independently verified",
      "physical-durability":"Current cloud KVM device present="+str(d["host"]["kvm_device_present"])+"; no disposable physical power-loss evaluation",
    }
    gates=[{**g,"co_evidence":progress.get(g["gate"],"No new gate-specific external acceptance evidence")} for g in bv["gates"]]
    return dict(schema="PZDBES-FINAL-ACCEPTANCE-MATRIX-1",baseline_commit=Q.BASE,scope="FRESH_FROZEN_NATIVE_LAB_REPLAY_AND_HISTORICAL_EXTERNAL_GATE_INVENTORY",historical_supported_lab_baseline=2993,source_files_verified=source_count,static_literal_artifacts=len(arts),fresh_suite_replays=len(Q.SUITES),fresh_case_groups=528,fresh_counts_are_not_additive=True,prior_gate_replay_exit=3,latest_strict_exit=3,gate_status_counts=counts,gates=gates,optional_candidate=dict(candidate,logical_file_bytes=sb["logical_file_bytes"],native_elf_count=sb["native_elf_count"],native_elf_bytes=sb["native_elf_bytes"],historical_wire_server_cases=bx["repeats"]*bx["wire_cases_per_run"],historical_tree_wire_cases=by["wire_cases"],historical_native_operations=by["native_operations"],cgroup_peak=by["cgroup_peak"],sbom_legal_review=sb["legal_review"],fresh_osv_query=False),host=d["host"],production="NOT_ACCEPTED",gate_promoted=False,project_complete=False,new_external_acceptance_passes=0,authenticated_owner_review=False,owner_physical_acceptance=False,next_feasible="External owner-authorized target acceptance and independent production trust/review; do not promote a gate from lab evidence alone.")
def main():
    p=argparse.ArgumentParser();p.add_argument("--observation",type=Path,default=HERE/"observation.json");p.add_argument("--require-production",action="store_true");a=p.parse_args()
    try:
        Q.pins();out=matrix(Q.jsonread(a.observation),Q.verify_sources(),Q.artifacts())
        print(json.dumps(out,indent=2,sort_keys=True));return 3 if a.require_production else 0
    except (ValueError,KeyError,TypeError,OSError) as e:print("Acceptance audit refused: "+str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
