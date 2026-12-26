# R28-G — native exact 1.1 laboratory lifecycle
This is a separate lifecycle domain for the unchanged
[R28-F candidate](../r28f/dist/). It does not authorize activation.

Two static literal x86-64 executables: dbes-deploy and dbes-recovery.
The externally authored byte layouts adapt prior R28-B code with a
larger disjoint buffer layout, exact mixed directory permissions,
cooperative tree locks and digest metadata checks. Private SHA-256
cap derivative is explicitly isolated from the canonical SDK.
No compiler, assembler or runtime Python dependency.

See [ABI](ABI.md) and [research report](../research/R28-G.md).
Run `./r28g/verify.sh` from the repo to reconstruct both native
executables byte-for-byte, verify pinned inputs and run the native
lifecycle tests. Requires Linux x86-64 with unprivileged user
namespace chroot, sealed memfd, pidfd, timerfd, close_range, flock,
renameat2 no-replace, fsync and external Python 3 for testing.
The tests use disposable directories within the checkout, not an
installed production release. Probe builds are external test-only
and never distributed as installers.
