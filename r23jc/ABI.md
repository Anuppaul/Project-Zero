# R23-J-C relative candidate contract — superseded

**Retained negative design evidence:** see [absolute timerfd ABI](../r23jc-abs/ABI.md). The relative ppoll timespec can become stale between its sampling and syscall entry.

CLI, path, stage name, generation normalization, canonical state format, target allowlist, sealed tool and direct-child death contract of [J-B](../r23jb/ABI.md) and [J-A](../r23ja/ABI.md) unchanged. No new option, configurable timeout or extra runtime dependency.

## Budget and status

One immutable 10,000,000,000 ns budget using Linux CLOCK_MONOTONIC (does not include system suspend), initialized after initial argc/stdio/signal setup and before argument normalization. Checked signed nanosecond arithmetic, invalid clock or overflow fail closed. Lock admission checks remaining time before and after LOCK_SH|LOCK_NB; EWOULDBLOCK sleeps at most 10 ms or remaining budget using clock_nanosleep then resamples; EINTR retries with fresh remaining time. No busy spin under ordinary contention, no fairness or exact 10 ms wake guarantee.

Same deadline checked before verifier and launcher forks and by the direct child immediately before execveat. Parent samples remaining time to build a relative ppoll timespec for pidfd; timeout/EINTR resample rather than restart a full budget. POLLIN required and observation must be before expiry; otherwise timeout kills and reaps live/outstanding direct child. Non-timeout pidfd/poll/clock errors with a child outstanding take kill/reap refusal path. Readiness observed and checked before expiry permits ordinary status even if reap/cleanup completes after the deadline. Direct child can run between final time check and exec; no atomic deadline fence.

| Phase at expiration | Status | Fixed stderr (after J-B prefix) |
|---|---:|---|
| Shared-lock admission (before/after acquisition) | 125 | parent lock admission timed out |
| Before verifier fork or during verifier wait | 125 | profile verification timed out |
| Before launcher fork or during target wait | 126 | target timed out; effects may be committed |

Clock initialization failure uses 125 and fixed category monotonic deadline initialization. Other ordinary I/J-A/J-B refusal and sealed target status/output policy unchanged. Child pre-exec failure silent; target code 125/126 can still arise independently of coordinator timeout. Timeout diagnostics remain best-effort, not guaranteed writable. Parent death, INT/TERM reset/unblock, kill/reap and inherited-lock behavior from J-A retained.

## Limits

This is **not** a universal hard real-time execution limit. Blocking openat2, metadata, filesystem read/write, fork, close, signal/kill, wait4, or stderr may overrun the budget; blocking filesystem syscalls are not made interruptible here. Checks prevent new child work at the next observed boundary, with scheduling and kernel-delivery races. A stopped coordinator cannot observe expiry or take action until resumed (unless killed); readiness observed after expiry is classified timeout even if the target committed and exited earlier. Timeout may coexist with completed data; no rollback or descendant revocation. Lock remains held through child cleanup. No hostile-namespace sandbox, production signing, hardware validation, physical durability or production framework/OS claim. Static ELF Linux x86-64; additional kernel calls clock_gettime, clock_nanosleep, ppoll, no shared runtime libraries. External setup and probes unchanged in scope.
