# External evidence intake contract

Challenge JSON: exact schema PZDBES-OWNER-REVIEW-1, baseline_commit,
fixed gate ID, 64 lowercase hex nonce, fixed required filenames. Reviewer
keeps original separately. Manifest: schema, exact challenge, claimed_outcome
(PASS_CANDIDATE/BLOCKED/FAIL), ordered files (name, integer size, lowercase
SHA-256). PASS_CANDIDATE uses the gate-specific role set in packet.py;
BLOCKED/FAIL only reason.txt. No automatic gathering or upload.

Manifest creation is exclusive and owner-only; packet verification requires
private effective-UID-owned directory, exact entry set, regular single-link
nonempty bounded files (2 MiB each), descriptor-relative nofollow reads,
stable file identity/size/times while reading, strict UTF-8 JSON with unique
keys and explicit expected names. No arbitrary paths or execution of
submitted binaries. Only pinned existing receipt inspector is executed for
physical receipt checks. Local Xorg requires exact 23+9 group sequence,
Codex actual thread tool groups, hosted artifact replay, and clean installed
RECORD for corresponding candidate. Other evidence requires manual domain
review. File identity does not defend against hostile same-UID mutation after
reading; no recursive traversal, trusted directory grant required.

CLI: challenge and manifest 0 on success, verify 0 on valid evidence
integrity only, 1 malformed/denied, verify --require-acceptance 3 even for
valid evidence; JSON explicitly states authenticated=false,
gate_promoted=false, project_complete=false, DBES NOT_ACCEPTED.
A nonce is not a signature, timestamp or one-time enforcement. Any person
can forge a structurally valid packet, including synthetic evidence with
self-attested observations. No trust root, signer custody, independently
verified provenance, ledger append, or replay history delivered.
