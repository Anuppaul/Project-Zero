# R28-AD — export backpressure and controlled partial-prefix evidence

Bounded cloud evidence extension, not a release or acceptance gate. The pinned
12,349-byte R28-W Inventory Tally v7 remains unchanged. Six tests run that exact
image with actual full FIFO and loopback TCP sinks (IPv4/IPv6): bounded timeout,
no exported bytes on failure, successful later retry, and delayed drain while an
export is pending. Each checks exact prior filler, exact new rows, no extra data,
reset, successful close and unchanged borrowed descriptor flags.

Ten additional test groups use a **test-only** 12,365-byte literal-native probe.
The only instruction changes are two request-size caps: when the remaining
length is 21, request 7 instead; subsequent requests are unchanged (14 bytes).
Both real kernel transfer mechanisms are exercised: splice to pipe/FIFO and
sendto to UNIX stream/IPv4/IPv6. A restrictive child seccomp filter can deny
only the second 14-byte transfer to stdout with EPERM. Actual sink bytes prove
the first seven bytes escaped; UI status, subsequent actions/exports, reset and
resize prove the partial latch prevents additional output. Unrestricted probe
cases reconstruct exact repeated 21-byte rows.

The synthetic display peer is not physical Xorg. The test-only probe is not
admitted to any production catalog or publisher. This proves controlled positive
prefix progress, not naturally occurring short syscall results on the frozen
21-byte request. No ptrace or synthetic positive syscall return is used.
No claims of external gate closure, physical witness, or production readiness.

## Reproduce

From repository root: `./r28ad/verify.sh` (Linux x86-64, Python 3, chroot,
user/network namespace and restrictive seccomp support). No compiler/assembler
or Git CLI is used. The optional `--new-only` skips the prior correction replay;
`--require-external` returns 3 because independent acceptance is still blocked.
