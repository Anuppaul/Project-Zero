# R22-B — Absolute monotonic network transaction deadline
Frozen baseline: R22-A loopback TCP, one connection, 4-byte BE length <=4096,
payload, half-close, 12-byte BE length/FNV-1a response and EOF.
Problem: per-call socket timeouts reset on every fragment; accept retries can
also reset. Client transaction starts after stdin collection, before connect;
server transaction starts just before READY, covering accept, request, EOF,
response. Local stdin/stdout are outside network timeout (READY write may block).
One fixed 1-second CLOCK_MONOTONIC budget, no extension on partial progress,
EINTR or spurious readiness. Nonblocking TCP, poll only on EAGAIN or pending
connect, recompute remaining each time; positive success requires final check.
Keep R22-A wire, exit statuses, port range, localhost bind and size limits.
No peer auth, protocol version, long-running multi-client, or OS claims.
Acceptance: independent legacy wire oracle, both sides fragmented under budget,
slow trickle and accept+request split over budget, stalled EOF and accept,
interop R22-A, byte reconstruction, bounded latency (scheduler tolerance),
matched optimized dynamic/static C with equivalent deadline, report wins/losses.
Native instructions authored as literal hex, Python packs relocations/ELF only.
