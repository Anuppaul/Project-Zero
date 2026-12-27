# R28-BT: Isolated candidate distribution and rollback qualification

29 packages, 47 dependency edges, 973 files (29,218,074 bytes), canonical package-tree identity, private distribution and fresh venv installation; 27 qualification checks including 112 JWT and 63 stdio cases, stale-state and tamper refusal, injected pre-rename failure, rollback to DISABLED. This external same-host lab harness does not launch services, modify the managed environment, certify physical/accessibility readiness or authorize production.

## Evidence

- [Scope and replay](../r28bt/README.md)
- [Observed results](../r28bt/observation.json)
- [Verification output](../r28bt/verify.txt)
- [Owner boundary](../r28bt/OWNER.md)

The rollback is to disabled, not a restored production environment. The qualification concerns an owner-private same-host package tree and cooperative pointer operations; no crash/power-loss durability or full runtime trust attestation. Next milestone: owner-facing deployment decision and restore protocol, with no managed changes.
