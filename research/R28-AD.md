# R28-AD — controlled export progress and real backpressure

Status: bounded cloud verification; supplemental evidence to R28-W/X. R28-AC
remains blocked. No acceptance gate is promoted; 2,993 previously supported
groups remain the cumulative acceptance baseline, excluding correction and probe
evidence.

| Experiment | Executable | Groups |
|---|---|---:|
| Real FIFO, IPv4 and IPv6 full-output deadline and post-drain retry | Frozen v7 | 3 |
| Same transports, drain during pending export | Frozen v7 | 3 |
| Real pipe, FIFO, UNIX socketpair, IPv4 and IPv6 split-request reconstruction | Test-only native probe | 5 |
| Same transports, real 7-byte prefix, restrictive second-call denial and permanent latch | Test-only native probe | 5 |

Frozen v7 SHA-256 is `fd698d3da5f3a257a95de59b823c3ac95488ab46ba806d93138a20e295c47a82`.
Probe SHA-256 is `f9d313ba650735175822ac50d3f0c78e7e5cfa4a7ae97d7f931bdcba0beef5ed`.
The probe's only instruction edits cap first transfer requests at 7 bytes,
allowing the unchanged native progress logic to receive real positive kernel
results. The second request is still 14 bytes. A restrictive seccomp filter
denies the 14-byte stdout transfer in the failure cases with EPERM. No positive
syscall return is fabricated. Neither a naturally short return from the original
21-byte request nor physical desktop acceptance is established. Ptrace was
unavailable in the current cloud environment. Test-only artifacts are not an
approved release or catalog member.

The first run identified a test-oracle coordinate error after resizing from
540x360 to 740x520; the export hit target moves to (355,382). The corrected
sequence tests the actual shifted control. No application change was necessary.

Evidence: [implementation and limitations](../r28ad/README.md),
[tests](../r28ad/tests.txt), [replay](../r28ad/verify.sh),
[literal byte layout](../r28ad/layout.py). Prior R28-AC-FIX replay remains
byte-exact. Physical, accessibility, actual external Codex thread and dependency
provenance are still open; DBES production is NOT_ACCEPTED.
