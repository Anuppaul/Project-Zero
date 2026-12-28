# R28-BU: Owner decision and backup-only recovery rehearsal

Same-host external lab decision and backup-only recovery: 27 checks including exact independent backup, fail-closed scope/state/integrity refusals, deliberately corrupted original installation and distribution, fresh disabled restore, interrupted restore refusal, 112 restored JWT and 63 stdio cases. No managed changes or production authorization; the backup covers only the pinned candidate package tree.

## Evidence

- [Scope and replay](../r28bu/README.md)
- [Observed results](../r28bu/observation.json)
- [Verification output](../r28bu/verify.txt)
- [Owner decision contract](../r28bu/OWNER.md)

No service/configuration/data restoration, off-host backup, power-loss recovery, production approval or independent physical acceptance is claimed. Next: consolidate outstanding owner gates and distinguish cloud-verifiable gaps from owner-only blockers.
