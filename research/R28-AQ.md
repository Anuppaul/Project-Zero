# R28-AQ — Native guarded recovery outcome reporting

[Candidate](../r28aq/README.md) · [ABI](../r28aq/ABI.md) ·
[Outcome tests](../r28aq/tests.txt) · [Actual private Xorg](../r28aq/xorg.txt) ·
[Installed native author](../r28aq/author.txt) · [Verification](../r28aq/verify.txt).

New literal native static ELF 9,285 bytes, SHA-256
`131a0966ea6b2c630a12376034b775350c05efe17222d627355e09004f1f2709`.
Retains guarded exact token admission, exclusive directory leases,
independent journal and bundle, ordered four syncs with repeated checks
and final exact held-bundle reread. Emits one native 208-byte PZWOUT01
record binding supplied token, name, actual directory authority, status,
phase counts and last recheck, with SHA-256 over preceding 176 bytes.

| Evidence | Groups |
|---|---:|
| Outcome/admission/fault/race/sink | 26 |
| Actual private Xorg | 4 |
| Installed native author | 6 |
| Total | 36 |

Independent complete-byte oracle verifies successful, stale, invalid,
busy, preflight I/O and uncertain outcomes. All four sync failures and
all four post-sync mutation barriers distinguished; final reread failure
does not report success. Actual FIFO, full pipe, closed pipe, write
denial, output barrier and SIGKILL; status 14 means delivery failure,
not necessarily recovery failure. No output for invalid preflight
or fatal crash before write; missing receipt is unknown. No target
namespace changes, auto cleanup, authenticated log or durability claim.

Frozen releases and 2,993 acceptance baseline unchanged. Physical,
hosted, accessibility, production acceptance remain open.

Next candidate: R28-AR independent native outcome-record admission and
semantic verification against explicit caller expectations and observed
process status; no acceptance promotion from an unkeyed receipt alone.
