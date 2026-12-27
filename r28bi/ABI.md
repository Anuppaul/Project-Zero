# R28-BI native desktop session ABI

`desktop-session.elf summary|profile name first-publication-name second-publication-name seconds`

Selector exactly summary or profile; three canonical 1..64-byte ASCII
basenames; seconds canonical decimal 1..3600. FD0 explicit cookie
framing as in the frozen native GUI (EOF after zero or 16 bytes);
FD3 authorized connected blocking display socket; FD1 blocking writable
pipe/FIFO. FD4 bundle, FD5 independent journal, FD6 first publication,
FD7 second publication: four distinct readable owner directories,
not group/other writable. FD8/9/10 explicit blocking O_RDONLY regular
files, exact sizes and SHA-256:

| FD | Image | Size | SHA-256 |
|---:|---|---:|---|
| 8 | R28-BF | 46,205 | `a989e9bed5997da03e635eb668d6a2d50fd1e32c1055d0f920124af3be0d6a32` |
| 9 | R28-BG | 37,381 | `80f6a1a30845622b0952f37aa8fc2ef33de2ce1102f6d047149e889f7e2e2727` |
| 10 | R28-BH | 26,181 | `61e4015ee377354e3f6de60729dec578284d1230c49824b314450e43106cf27b` |

No discovery of DISPLAY, XAUTHORITY, credentials or arbitrary paths.
No connection fallback, access-control override or cookie logging.
The caller must lawfully obtain a connected authorized socket and
cookie. Publisher independently admits the actual display/cookie
protocol. Close unrelated FD11+. Bounded pread preserves caller source
OFD offsets/flags; atime may change. Parent uses private stderr
placeholder; publisher stderr is redirected to private report capture.

1. Verify all three exact source images before GUI; seal the checked
   BH copy and exact embedded 27,589-byte R28-AN leased publisher
   (SHA-256 `f20abb3e4bee31f29d2ead997ae8bc5baa333d9f41bea51f535fd805614ebfd0`).
   F_ADD_SEALS=15 and F_GET_SEALS=15. BF/BG remain held read-only
   and are independently read and verified by BH and downstream.
   Later source mutation may refuse recovery after GUI publication.
2. Invoke exact publisher with selector/seconds/name; only it receives
   cookie and connected display, bundle/journal directories but no
   publication directories or BF/BG source descriptors. Parent closes
   its cookie/display references immediately after fork. Actual
   complete EOF with no stdout/stderr and normal raw exit 0 or 8
   (bundle linked but post-link uncertainty) are the only admissible
   transitions. Journal-only, busy, conflict, rejected display,
   cancellation, crash or other failure must not dispatch.
3. Recheck all four directory authorities; invoke sealed BH with
   explicit name, both publication names, seconds and still held
   FD8/FD9. No display or cookie given. BH selects a fresh native
   planner token and delegates precisely its guarded workflow; no
   external token, shell/interpreter or arbitrary executable path.
4. Require actual normal BH exit 0 or 10, complete bounded report
   (at most 2,048 bytes), final publication-name prefix, final newline
   and directory identity recheck. Remaining report consistency
   delegated to exact pinned BH/BG/BF. Emit one canonical JSON line:
   `{"publisher_exit":0,"workflow_exit":0,"workflow":<exact BH JSON object>}`
   where each status is actual normal child exit. Publisher 0/8 and
   BH 0/10 are the only supported combinations. Return 0 only for
   both 0, otherwise 10. A successful retry does not erase prior
   uncertainty. This is transport reporting, not a new durable or
   authenticated receipt format.

Private capture, exact owned-child wait4, native execveat, parent-death
SIGKILL and absolute monotonic deadline across both stages. Nested
programs receive same original seconds limit; parent retains original
cutoff. Signal or delivery interruption can leave already-published
evidence or report prefix.

| Exit | Meaning |
|---:|---|
| 0 | Complete publisher and workflow both normal success |
| 10 | Complete workflow with publisher or workflow non-success preserved |
| 1 | Invalid invocation or initial authority/source access |
| 3 | Setup/I/O, changed authority or cleanup failure |
| 4 | Absolute deadline |
| 5 | Publisher failed; no dispatch (may leave journal or bundle) |
| 6 | Unexpected publisher output |
| 8 | Dispatcher failed or output invalid (may leave evidence) |
| 9 | Exact source size/read/digest mismatch |
| 14 | Final report transport failed |
| 130/143 | SIGINT/SIGTERM cancellation |

Do not interpret report prefix or non-normal exit as completion.
No atomic multi-stage transaction or operation-wide lease: a fresh
planner observation after publisher exit is required. Same-UID
uncooperative substitution of both internally consistent bundle and
journal between stages is outside the trust boundary; the wrapper
does not authenticate original publication identity. No automatic
rollback, overwrite, retry after refusal, external physical/hosted
acceptance, physical durability or accessibility certification.
