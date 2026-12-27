# R28-BL — Independent evidence audit and external readiness

Status: bounded cloud qualification, not physical or production acceptance.

The pinned R28-AB 27 gate dispositions stay unchanged. Historical evidence
inventory validates all 26 referenced files and ten separately pinned
recent/historical inputs; 2,993 historical supported lab groups remain
unchanged (2,903 plus 90 AB groups). The later candidate qualification
groups are not added to this baseline or to external acceptance.

The [readiness matrix](../r28bl/readiness.json) distinguishes technical
readiness from external status: 12 LAB_VERIFIED, 4 LAB_PARTIAL, 4 BLOCKED,
5 OPEN, 1 DEFERRED, 1 NOT_STARTED. No percentage or release promotion.

The read-only complete archive audit takes the independently trusted owner
pin, externally retained latest checkpoint and one private challenge/packet
pair per signed review. It uses frozen BK signature verification, twice
rechecks portable BJ contents with native bundle inspection, binds nonce,
challenge and manifest against the signed record, and rechecks ledger
and checkpoint. A recorded origin review is not a newly reproduced origin
check. Both reviewed and rejected valid candidates remain distinguished.

Eleven [test groups](../r28bl/tests.txt) use ephemeral lab keys and actual
private Xorg BJ candidate through frozen BK regression. A deliberately false
binding signed using both lab keys passes the cryptographic ledger parser
but fails the complete archive audit. Other cases test missing/extra/swap,
packet mutation, symlink, mode, stale checkpoint and strict gate refusal.

No new native runtime, no real credentials, no human/source authentication,
no external acceptance. The shared verification implementation is not a
second cryptographic implementation. The externally retained latest owner
checkpoint and trustworthy local custody are mandatory. Strict audit
returns 3 on success, not an acceptance certificate.

Run `./r28bl/verify.sh` or `./r28bl/verify.sh --new-only`; see
[contract](../r28bl/CONTRACT.md), [owner workflow](../r28bl/OWNER.md),
and [verification](../r28bl/verify.txt).

Next actionable gate: actual owner-authorized target desktop/session and
independent review, followed by outstanding externally supported
accessibility, durability, hosted/client, dependency/legal/security and
production obligations. Do not fabricate evidence or start production/OS
work on the basis of laboratory results alone.
