# R28-BL — Independent candidate evidence audit and external readiness

External offline audit only, never a DBES product runtime. The frozen
R28-AB 27-gate dispositions remain exactly unchanged. The matrix reads
26 evidence files referenced by the historical ledger and ten independently
pinned recent/historical inputs, verifies each hash and original size where
available, and preserves the 2,993 historical supported laboratory baseline.
It reports technical readiness separately from acceptance status.

The separate read-only archive audit does not trust a signed ledger as
proof of retained evidence. It requires the owner pin and latest independently
retained checkpoint; for every signed record (including rejection), it
requires a precise challenge and packet, repeats the frozen BJ portable
content verification and independently compares both digests and nonce
to the signed record. A formerly recorded origin check is never represented
as a new origin check. Missing evidence, extra entries, substitution,
bad signature and stale anchor fail closed. The tool shares frozen BK
signature and BJ native-inspection code; it is independent of the review
writer's reported success, not a separate cryptographic implementation.

Eleven lab test groups use ephemeral keys and actual private Xorg lab
candidate through the prior BK/BJ test, including a deliberately signed
incorrect binding which passes chain verification but fails archive audit.
No actual owner/reviewer keys or evidence are shipped. No gate is promoted.

`./r28bl/verify.sh` replays the frozen prior chain; `--new-only` runs the
new bounded cases. `--require-external` deliberately returns 3 on success.
See [CONTRACT](CONTRACT.md), [OWNER](OWNER.md), and [matrix](readiness.json).
