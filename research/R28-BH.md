# R28-BH: Native intent selection and workflow dispatch

## Objective

Remove caller-computed recovery intent from the bounded R28-BG workflow
without turning an inventory into unrestricted automatic recovery. The
caller selects one explicit basename; the native R28-AO planner's
complete canonical report is parsed, and only its matching eligible
retry-resync token can reach native BG. Busy, missing, invalid and
ambiguous observations fail closed. No recovery is initiated by a
nonzero planner exit.

## Artifacts and architectural result

| Native image | Bytes | Role |
|---|---:|---|
| R28-BH intent-dispatch | 26,181 | Embedded sealed AO, strict parser, guarded dispatch |
| R28-BG recovery-workflow | 37,381 | Exact SHA-256 checked FD9 source, sealed copy |
| R28-BF workflow-coordinator | 46,205 | Exact checked FD8 source, independently re-admitted and sealed by BG |
| Total | 109,767 | All runtime orchestration native machine bytes |

BH SHA-256: `61e4015ee377354e3f6de60729dec578284d1230c49824b314450e43106cf27b`.
Native author wire and hex reproduce the executable exactly. Python
is only external layout, test and byte verification; there is no
compiler, assembler, shell, interpreter, new receipt or executable
path fallback at runtime.

## Evidence

25 groups: 15 native, 4 actual private Xorg, 6 installed native-author.
Real planner output up to 256 maximal canonical matched names; 257th
fails. Independent token and two-tier receipt/JSON oracle. Actual
exec denial, image pin errors, post-admission source mutations and
same-byte target replacement between planning and dispatch (verified
stale non-success). Native parser malformed/duplicate/unsorted checks
use temporary test-only images with native synthetic output stubs
and never alter the release pin. Both publication no-replace
boundaries, cancellation, deadline, SIGKILL and report delivery fault
are distinguished. Actual summary/profile GUI clean and uncertain
publication, active lease refusal and subsequent native dispatch.
See [ABI](../r28bh/ABI.md), [native tests](../r28bh/tests.txt),
[Xorg](../r28bh/xorg.txt), [author](../r28bh/author.txt),
[verification](../r28bh/verify.txt).

## Boundary and next step

Explicit basename and four directory authorities still provided by
caller. Initial GUI remains separate. Planner leases are released
before recovery; downstream guarded token admission is mandatory.
A changed BF source may refuse dispatch. Final report consistency
is delegated to exact pinned BG and BF with actual normal wait and
bounded EOF. No automatic retry, overwrite, rollback, authenticated
provenance, physical durability, hosted or owner certification.
Frozen releases and 2,993 external acceptance baseline unchanged.
Next: R28-BI native desktop-session integration and acceptance-boundary
qualification, not production promotion.
