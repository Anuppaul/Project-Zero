# R28-BI: Native desktop session integration

## Objective

Integrate the interactive authorized native X11 publisher and explicit
named recovery dispatcher without an external interpreter orchestrating
the runtime. Preserve both actual initial publication and final workflow
status; initial post-link uncertainty can enter fresh recovery but can
never be silently upgraded to a clean session status.

## Native artifacts

| Executable | Bytes | Role |
|---|---:|---|
| R28-BI desktop-session | 34,757 | Sealed embedded leased publisher, guarded dispatch, status report |
| R28-BH intent-dispatch | 26,181 | FD10 checked and sealed before GUI |
| R28-BG recovery-workflow | 37,381 | FD9 checked before GUI, independently re-admitted and sealed by BH |
| R28-BF workflow-coordinator | 46,205 | FD8 checked before GUI, independently re-admitted and sealed downstream |
| Total | 144,524 | Native runtime; no compiler/assembler/interpreter |

BI SHA-256:
`45481a2a3206f6f478eb5761c792a0a19f9d32dbafc207ec3978aaf4b253cd85`.
The verified publisher receives only connected authorized display,
cookie and original two authorities. Parent releases its copies at
fork; recovery receives neither cookie nor display. The actual publisher
wait must be normal 0 or 8 and complete empty output; only then is
BH dispatched under the same absolute cutoff. BH normal 0/10 and
complete bounded report required. Canonical outer report records both
actual exits and exact nested workflow JSON; 0 only when both 0.
Transport report, not new authenticated receipt.

## Verification

28 groups: 17 native, 5 actual private Xorg, 6 installed native author.
Independent byte oracle compares original GUI capture, journal, both
evidence tiers and complete report. All four publisher/workflow status
combinations under actual sync injection; 0-row and 64-byte names.
Pinned image mutation/refusal, journal-only and no-replace outcomes,
actual exec denials and transport failure, cancellation/deadline/SIGKILL.
Actual private Xorg summary/profile with clean and uncertain publisher,
authorized cookie, wrong-cookie refusal with no evidence. Exact native
author wire, ELF and duplicate-save refusal. See [ABI](../r28bi/ABI.md),
[native tests](../r28bi/tests.txt), [Xorg](../r28bi/xorg.txt),
[author](../r28bi/author.txt), [verification](../r28bi/verify.txt).

## Acceptance boundary

Caller supplies authorized connection and cookie and four explicit
directory authorities; no desktop discovery, credential inference,
logging or policy bypass. Private Xorg tests use generated lab cookies,
not a human witness or owner-local desktop. Native publication lease
ends before fresh planner admission, so no atomic multi-stage
transaction or authenticated proof of original identity against
uncooperative same-UID substitution. No automatic retry after refusal,
rollback, overwrite or proof of physical durability. Frozen releases
and 2,993 external acceptance baseline unchanged. Physical owner
desktop, hosted AI, accessibility and production certification remain
open. Next: R28-BJ owner-local authorized session admission and
acceptance packet hardening, distinct from external certification.
