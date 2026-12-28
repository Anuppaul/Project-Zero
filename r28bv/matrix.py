"""External evidence audit. No runtime, gate promotion or deployment path."""
import argparse
import collections
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "r28bl"))
import evidence_audit as prior

# Categories describe the next necessary evidence, not acceptance.
TASKS = {
    "search-characterization": ("MIXED", "Repeat matched target measurements and finish optimization"),
    "core-functional": ("LAB_SCOPE", "Preserve versioned core; universal generation not established"),
    "sdk-functional": ("LAB_SCOPE", "Preserve tested Linux x86-64 SDK subset"),
    "independent-apps": ("MIXED", "Target desktop, accessibility and matched comparison"),
    "native-authoring": ("LAB_SCOPE", "Stay within pinned supported catalog and authority model"),
    "current-node-wire": ("LAB_SCOPE", "Local protocol evidence only; not provider behavior"),
    "codex-discovery": ("LAB_SCOPE", "Installed discovery evidence only; thread separate"),
    "codex-thread": ("EXTERNAL", "Actual supported read-only thread; no bypass"),
    "hosted-model": ("EXTERNAL", "Actual provider artifact with independently reviewable provenance"),
    "flat-delivery": ("MIXED", "Target environment qualification and production trust"),
    "runtime-security": ("MIXED", "Independent threat review and explicit trust boundary"),
    "dependency-record": ("MIXED", "Authorized managed discrepancy resolution; exact target closure; upstream tag trust"),
    "dependency-footprint": ("MIXED", "Target process memory and loader measurements; no unavailable-as-zero"),
    "legal-vulnerability": ("MIXED", "Candidate license/SBOM inventory and independent legal/security review"),
    "production-signing": ("OWNER_EXTERNAL", "Owner trust root, private custody, revocation, freshness"),
    "physical-desktop": ("OWNER_EXTERNAL", "Actual local session and independent owner witness"),
    "accessibility": ("OWNER_EXTERNAL", "Authorized target compositor and assistive-technology evaluation"),
    "physical-durability": ("OWNER_EXTERNAL", "Independent safe disposable-device durability evaluation"),
    "final-fair-comparison": ("DEFERRED", "After functional release; use matched workload/resources"),
    "original-os": ("DEFERRED", "Only after accepted DBES phase 5; VM-only original architecture"),
    "native-application-workflow": ("MIXED", "Target execution and general integration; no auto physical claim"),
    "native-export-sinks": ("MIXED", "Real supported kernel short-transfer evidence where feasible"),
    "actual-local-display-path": ("OWNER_EXTERNAL", "Authorized real target local display path"),
    "native-sealed-supervision": ("LAB_SCOPE", "No arbitrary execution or hostile same-UID exclusion"),
    "native-report-publication": ("MIXED", "Target filesystem and independent durability evidence"),
    "native-admission-receipt": ("LAB_SCOPE", "Consistency only; authenticated origin requires separate ledger"),
    "authenticated-evidence-ledger": ("OWNER_EXTERNAL", "Owner-approved root, real reviewer and retained checkpoint"),
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def load_pinned(root=ROOT):
    pins = json.loads((ROOT/"r28bv/pins.json").read_bytes())
    return {name: (json.loads(raw) if name.endswith(".json") else raw)
            for name, sha in pins.items() for raw in [prior.repo_read(root,name,sha)]}


def reconcile(d, historical):
    def j(name): return d[name]
    h = j("r28bl/readiness.json")
    need(h == historical, "historical matrix mismatch")
    gates = h["gates"]
    need(len(gates) == len(TASKS) == 27 and set(TASKS) == {r["gate"] for r in gates}, "gate inventory")
    need(h["dbes_production"] == "NOT_ACCEPTED" and h["project_complete"] is False, "historic acceptance")
    ca = j("r28bp/ca-observation.json"); pub = j("r28bo/publisher-observation.json")
    old_tag = j("r28bo/tag-observation.json"); tag = j("r28bv/tag-recheck.json")
    need(ca["upstream_wheel_sha256"] == pub["artifact_sha256"] and pub["publisher_attestation_independently_verified"] is True, "wheel provenance")
    need(ca["installation_authorization_verified"] is False and ca["certificate_validity_or_trust_policy_verified"] is False, "CA scope")
    need(all(tag[k] == old_tag[k] for k in ("repository","ref","tag_object","target_type","commit","github_tag_signature_verified","github_tag_signature_reason"))
         and tag["commit"] == pub["source_commit"] and tag["github_tag_signature_verified"] is False, "tag scope changed")
    closure = j("r28br/closure.json"); mat = j("r28br/materialized.json"); osv = j("r28bs/observation.json")
    versions = lambda rows: {p["name"]:p["version"] for p in rows}
    need(len(closure["packages"]) == len(mat["packages"]) == len(osv["packages"]) == 29
         and len(versions(closure["packages"])) == 29
         and versions(closure["packages"]) == versions(mat["packages"]) == versions(osv["packages"])
         and closure["edge_count"] == 47 and closure["all_active_specifiers_satisfied"] is True, "candidate closure")
    pubs = j("r28br/publisher-observation.json")["artifacts"]
    need({p["name"]:p["version"] for p in pubs} == {n:versions(closure["packages"])[n] for n in ("mcp","pyjwt")}
         and all(p["official_cli_exit"] == 0 for p in pubs), "candidate provenance")
    need(osv["results_complete"] is True and osv["candidate_advisory_reference_count"] == 0
         and all(p["advisory_references"] == [] for p in osv["packages"])
         and osv["comprehensive_security_verified"] is False and osv["managed_candidate_deployed"] is False, "OSV scope")
    hist = j("r28bs-a/observation.json")
    need(hist["historical_references"] == 34 and hist["historical_alias_groups"] == 20
         and hist["groups_no_complete_recorded_fixed_event"] == 1
         and osv["historical_groups_without_complete_fixed_event"] == 1, "historical advisory scope")
    bt = j("r28bt/observation.json"); bu = j("r28bu/observation.json")
    need(bt["identity"] == bu["identity"] and bt["files"] == mat["copied_file_count"] == 973
         and len(bt["checks"]) == len(bu["checks"]) == 27, "recovery binding")
    need(bt["final_state"]["selected"] == bu["original_state"]["selected"] == bu["restored_state"]["selected"] == "DISABLED"
         and bu["authority"] == "SYNTHETIC_LAB_ONLY", "recovery scope")
    jwt = j("r28bs-b/candidate.json"); wire = j("r28br/wire-observation.json")
    need(jwt["version"] == versions(closure["packages"])["pyjwt"] and jwt["test_count"] == jwt["reused_options_refused_count"] == 112
         and len(wire["cases"]) == 63 and wire["old_cases_exact_match"] is True, "local protocol evidence")
    for x in (mat,bt,bu):
        need(x["managed_modified"] is False and x["production"] == "NOT_ACCEPTED", "managed scope")
    for x in (ca,pub,closure,mat,osv,hist):
        need(x["dependency_gate"] == "BLOCKED", "dependency gate")
    need(j("r28bu/verify.txt").splitlines()[-1] == b"R28-BU: verified same-host backup-only recovery rehearsal; production NOT_ACCEPTED.", "recovery transcript")
    updates = {
      "dependency-record": "Exact certifi wheel and publisher attestation; updated 29-package closure; CA authorization and upstream tag signature remain unresolved",
      "legal-vulnerability": "Authorized historical candidate OSV: zero references returned; one historical group lacks complete fixed event; no legal/security certification",
      "current-node-wire": "63 isolated candidate cases exact; 63 restored candidate cases exact",
      "flat-delivery": "973 package files; same-host private installation, disabled rollback and backup-only restoration; not portable or production",
    }
    rows = [dict(gate=r["gate"],phase=r["phase"],status=r["status"],category=TASKS[r["gate"]][0],
                 next_evidence=TASKS[r["gate"]][1],recent_progress=updates.get(r["gate"],"No new acceptance evidence"))
            for r in gates]
    return dict(schema="PZDBES-RELEASE-GATE-CONSOLIDATION-1",scope="PINNED_HISTORICAL_AND_LAB_EVIDENCE",
                historical_supported_lab_baseline=h["historical_supported_lab_baseline"],status_counts=dict(collections.Counter(r["status"] for r in rows)),
                category_counts=dict(collections.Counter(r["category"] for r in rows)),gates=rows,
                candidate=dict(packages=29,dependency_edges=47,files=973,identity=bt["identity"],historical_osv_returned_references=0,
                               historical_missing_fixed_event_groups=1,tag_signature_verified=False,tag_signature_reason=tag["github_tag_signature_reason"],
                               managed_deployment_authorized=False,production_backup_verified=False),
                next_cloud_action="Candidate license/SBOM inventory and bounded dependency footprint evidence",
                owner_action="Actual authorized physical/reviewer and production target evidence; separate managed change authorization",
                gate_promoted=False,new_external_acceptance_passes=0,production="NOT_ACCEPTED",project_complete=False)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--require-production",action="store_true")
    args=p.parse_args()
    try:
        out=reconcile(load_pinned(),prior.matrix())
        print(json.dumps(out,indent=2,sort_keys=True))
        return 3 if args.require_production else 0
    except (OSError,ValueError,TypeError,KeyError):
        print("Gate audit refused",file=sys.stderr)
        return 1

if __name__=="__main__":
    sys.exit(main())
