# R23-J-C selected native absolute deadline

CLI, path, generation, exact canonical state, stage/tool/target checks, and parent-death policy of [J-B](../r23jb/ABI.md) and [J-A](../r23ja/ABI.md) unchanged. No new user option or timeout configuration. The initial relative candidate is retained separately; this is the selected implementation.

One 10,000,000,000 ns CLOCK_MONOTONIC deadline initialized after argc/stdio/signal initialization, before argument normalization. Signed checked nanosecond arithmetic. Create one CLOCK_MONOTONIC CLOEXEC timerfd, zero interval, absolute expiration (TFD_TIMER_ABSTIME), arm once. Initialization failure refuses with 125 and category monotonic deadline initialization. CLOCK_MONOTONIC includes ordinary elapsed scheduling time, but excludes system suspend. Extra kernel FD only, not a runtime shared-library dependency.

Shared-lock admission: LOCK_SH|LOCK_NB; check time before and after acquisition. EWOULDBLOCK -> absolute clock_nanosleep to min(sample+10ms, deadline); EINTR -> resample; no stale relative sleep or busy spin in ordinary contention, no fair admission guarantee. Lock release observed on coordinator exit; successful lock held through child cleanup. Blocking filesystem I/O is not made interruptible.

Check same deadline before both forks and by child immediately before execveat, alongside unchanged direct-parent death protection and empty env/FD hygiene. Parent poll waits for pidfd and absolute timerfd with no relative wait timeout; timer POLLIN wins over child readiness, and clock is resampled before accepting pidfd POLLIN. EINTR returns to same deadline; stale pre-wait time sample cannot restart a new wait after expiration (timer already readable). Child is killed and reaped on timeout while outstanding; other poll/pidfd/clock errors after child creation kill/reap and refuse. Timerfd is not consumed/rearmed and closes on exec in child or process exit; observed no leak into target. Readiness observed and checked before expiry permits normal status even if reap/cleanup completes after deadline.

| Expired phase | Status | Fixed stderr (J-B prefix + text + LF) |
|---|---:|---|
| Lock before/after admission | 125 | parent lock admission timed out |
| Before verifier fork or verifier wait | 125 | profile verification timed out |
| Before launcher fork or target wait | 126 | target timed out; effects may be committed |

Other J-B diagnostic/refusal/target status/output rules unchanged. Child preexec refusal silent and target exit 125/126 can arise independently. Best-effort diagnostics are not guaranteed writable. No arbitrary signal/clock syscall error injection was performed. Pre-wait test-only variant stops parent immediately after remaining-time check, verifying absolute timer behavior; not for deployment.

This is not a universal hard real-time limit. Uninterruptible/open/metadata/read/write/fork/close/kill/reap/stderr operations can run past expiry; coordinator stopped or descheduled cannot act until scheduled. Timer expiration is not atomic with target execution/commit, a child can run between pre-exec check and exec. Already committed effects are not rolled back: target can commit and exit before coordinator resumes after deadline, coordinator reports timeout. No descendant/process-group revocation, hostile namespace sandbox, physical durability, production signing or hardware/OS acceptance. Linux x86-64 kernel/procfs plus clock_gettime, clock_nanosleep, timerfd_create/settime, poll, existing syscall set; one static ELF with zero shared runtime libraries.
