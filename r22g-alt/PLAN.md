# R22-G frozen experiment (supplemental R22-G-ALT)
Parent df49cdf1f84e172e936ad5223af146765d5a1120, 23 December 2026.
Hypothesis: a reusable native client progress engine can multiplex up to 16 connected
PZE1 transfers in one process without losing exact receipt/EOF checks or per-session
deadline fairness and can reduce process overhead relative to R22-E clients.
Frozen comparators: original R22-E process clients in bound mode and equivalent
optimized dynamic/static C mux clients using the same source framing, scheduling and
ordered output. R22-E uses individual stdin and raw receipt files; wire equivalent,
local I/O semantics not identical. No requirement to force a benchmark win.

Acceptance before marking lab verified:
- Literal native instructions only; layout + relocation tooling; preserve immutable
  bootstrap (SHA256 e54586d1b226b13686410f78d37337c9e2a77d41fb7f3580a746b3eb8b0b4114).
- Independent POD state ABI, <=4096 body bytes and at most one nonblocking network
  syscall per progress call, clock before/after, one second from init, no reset.
- Source framing: exactly N uint64 lengths and corresponding body bytes in order
  (interleaved length/body), each <=1 MiB; no trailing data. All source input read
  before adopting sessions. Malformed input rejects before sending any data.
- Emit ordered 24-byte index/status/length/digest records after all network sessions
  terminate. Validate exact typed receipt, every field, EOF; peer failure isolated.
- Independent wire oracle, boundary sizes, 16 max sessions, fragmentation,
  malformed/truncated/wrong hash/extra bytes, absent EOF, blocked sender, staggered
  expiry, guards and descriptor/invocation errors; actual R22-E and R22-F1 interop.
- Two repeats, 1/8/16 sessions, empty/64KiB/1MiB, 8 matched 4-way groups per cell,
  rotated order, one CPU, verify source and record every trial. Separate startup
  first header and held receipt RSS/PSS, file and shared mapped dependency footprint.
- Lab only; no physical Ubuntu, real remote trust, durable IO, or release claim.

Reconciliation after execution: canonical R22-G published independently at 50b6e336a3a7134bdb60582b56619359e1b57274. Preserve this alternate separately; additional matched pairs solely for comparison, not a new production claim.
