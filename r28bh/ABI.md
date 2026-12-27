# R28-BH native intent dispatch ABI

`intent-dispatch.elf name first-publication-name second-publication-name seconds`

Caller explicitly chooses one canonical 1..64-byte ASCII basename,
not a token, wildcard or arbitrary executable. Both publication names
use the same grammar; seconds canonical decimal 1..3600. FD1 blocking
writable pipe; FD4 bundle, FD5 authority journal, FD6 first publication,
FD7 second publication: four distinct readable owner directories without
group/other write. FD8 must be the exact blocking read-only regular
46,205-byte R28-BF image, SHA-256
`a989e9bed5997da03e635eb668d6a2d50fd1e32c1055d0f920124af3be0d6a32`.
FD9 must be the exact blocking read-only regular 37,381-byte R28-BG
image, SHA-256
`80f6a1a30845622b0952f37aa8fc2ef33de2ce1102f6d047149e889f7e2e2727`.
No caller stdin; close unrelated FD10+. Bounded pread preserves
caller OFD offsets/flags; source atime may change.

Both source lengths and SHA-256 checked before planner launch. BG
copied to private sealed memfd (mask 15 and verified seals); exact
embedded 18,693-byte R28-AO similarly sealed. BF remains held,
read-only and is independently re-read, hash-checked and sealed by BG
before recovery; mutation of BF after initial admission may refuse
dispatch instead of executing different bytes. Planner receives no
FD6/7/8. All child programs use native execveat, private captured
stdout, actual owned-child wait4, deadline and cancellation checks.

Require planner actual normal exit zero, complete EOF, up to 65,536
bytes of canonical PZWPLAN1 output. Strict byte parser enforces exact
field order and framing, at most 256 rows, strictly ascending unique
canonical names, exact state/pair/action relationship, null for
ineligible rows, lowercase 64-hex only for eligible rows, exact final
newline and EOF. Only the exact expressly selected retry-resync
row is dispatched; missing/ineligible rows are not retried or
substituted. The planner releases its leases before BG; BG re-admits
the token and authorities, so a stale observation cannot be upgraded
to success. No operation-wide lease or atomic snapshot is claimed.

BG receives name, selected token, two publication names, seconds and
the still held BF source descriptor. Accept actual normal BG exit 0
or 10 with complete bounded output, final name prefix and final
directory identity recheck; remaining report consistency is delegated
to the exact pinned BG/ BF implementations. Forward exact BG report
without new receipt format. Parent absolute CLOCK_MONOTONIC deadline
covers both stages; nested children get same original seconds limit.

| Exit | Meaning |
|---:|---|
| 0 | Complete checked workflow success |
| 10 | Complete checked workflow verified non-success |
| 1 | Invocation, initial authority or source shape invalid |
| 3 | Setup, I/O, changed authority or cleanup failure |
| 4 | Absolute deadline |
| 5 | Planner failed, busy or exceeded capture bound |
| 6 | Planner report malformed |
| 7 | Selected intent missing or ineligible |
| 8 | Workflow failed or output invalid |
| 9 | Image length, read or digest mismatch |
| 14 | Final report delivery failed |
| 130/143 | SIGINT/SIGTERM cancellation |

Exit 8, 10, 14 or cancellation may leave completed evidence or
performed syncs; require actual exit and complete report. No rollback,
automatic retry, cleanup of existing evidence, GUI launch, authenticated
provenance or physical durability claim.
