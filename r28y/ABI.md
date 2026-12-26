# Native workflow supervisor contract (Linux x86-64)

Arguments: exactly `summary|profile` and canonical unsigned decimal deadline seconds 1..3600, no leading zero. Fds 0, 1, 2, 3 must be open; stdin cookie framing and connected blocking display fd 3 follow Inventory Tally v7. Writable pipe/FIFO stdout only; reject regular file/device/socket before any child starts. Supervisor closes unrelated process-local fds >=4 with close_range, does not modify borrowed open-file-description flags. Stderr is retained but no status text is emitted. Empty environment for children. Only exact embedded reviewed images; memfd_create(CLOEXEC|ALLOW_SEALING), write_all, F_ADD_SEALS=15, F_GET_SEALS=15, then execveat(AT_EMPTY_PATH). No arbitrary paths, argument injection or dynamic loader. The supervisor itself must be reviewed/authenticated by the caller; embedding is not cryptographic authentication of a modified supervisor.

A private kernel pipe connects GUI to selected native consumer, with a separate private consumer-report pipe. Parent closes workflow endpoints, its display and cookie copies, and memfds after fork. Consumer gets stdin/stdout pipe endpoints and no display fd; producer gets fd 0 cookie, fd 3 display and stdout workflow pipe. Internal descriptors are CLOEXEC. SIGINT/SIGTERM/SIGCHLD are blocked in parent and consumed by nonblocking signalfd; child mask restores other inherited bits, unblocks the three controlled signals. SIGCHLD disposition reset; SIGPIPE ignored. Each child sets PR_SET_PDEATHSIG=SIGKILL and checks exact parent PID before exec.

The absolute CLOCK_MONOTONIC deadline starts after initial descriptor/signal setup and is never extended by progress. Parent waits exact child PIDs with wait4(WNOHANG); only raw wait status zero admits each. Any producer or consumer nonzero raw status prevents report publication, even if the other reached zero. Report FIONREAD must be 1..512 bytes after both reaped; only then transfer using SPLICE_F_NONBLOCK with remaining-byte tracking. Poll intervals ≤50 ms and deadline/signal checks before each transfer. No guarantee of user-space delivery, storage durability, or report rollback after partial publication failure. No report on child failure/cancellation **before publication**; a signal or I/O error during report publication may leave a prefix, caller must discard on nonzero exit. No real kernel-induced positive short transfer observed.

| Exit | Meaning |
| ---: | --- |
| 0 | Both raw child statuses zero, complete admitted report transferred |
| 1 | Invalid arguments or required fd/stdout type preflight |
| 3 | Setup, syscall, cleanup or report publication failure |
| 4 | Workflow deadline |
| 5 | Producer nonzero raw status |
| 6 | Consumer nonzero raw status |
| 130 / 143 | Supervisor SIGINT / SIGTERM |

On failure/cancellation, kill only recorded unreaped child PIDs (SIGKILL), then reap exact children within separate 2s monotonic cleanup budget; cleanup failure exits 3. Ordinary scheduling/kernel responsiveness required; uninterruptible kernel state or denied cleanup syscall cannot guarantee reaping before exit. SIGKILL of supervisor is uncatchable; tested child parent-death behavior, not guaranteed orphan reaping by external init. No guarantee each GUI export action succeeded: the v7 application intentionally permits a zero-byte export failure followed by normal close, so status admission certifies **process statuses and validated actual report**, not an unobservable user action receipt. Stable descriptor identities and no unrelated concurrent stdout writers required.

Static frame 1024 bytes: deadline +0, producer/consumer PID +8/+12, sealed memfds +16/+20, workflow pipe +24/+28, report pipe +32/+36, signalfd +40, wait status +44, failure code +48, parent PID +52, selector +56, timeout +60, masks +64/+72, sigaction +80, clock +112, stat +128, signal record +288, pollfds +416, remaining +432, child argv +448 and empty env +480. Existing SDK component 101 write_all only, pinned v1 catalog. All native logic direct literal machine bytes.
