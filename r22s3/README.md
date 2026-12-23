# R22-S3 — absolute supervisor deadline and parent-death verification

[Research](../research/R22-S3.md) · [Plan](PLAN.md) · [Verification](run/verify.txt)

The two Linux x86-64 literal-byte ELFs retain the [S2 CLI and role policy](../r22s2/README.md). The supervisor creates a nonblocking close-on-exec CLOCK_MONOTONIC timerfd; each accepted authorized request arms a one-shot absolute deadline six seconds ahead **before fork**. Parent polls signalfd, pidfd and timerfd with no relative timeout to reset. An EINTR retry leaves expiry unchanged. Shutdown has priority; an expired timer kills and reaps the worker. The child closes its timerfd copy and retains the five-second worker alarm, parent-death SIGKILL and parent PID race check.

```sh
bash r22s3/verify.sh
python3 r22s3/bench.py
python3 r22s3/resources.py
# On a permitted host:
python3 -u r22s3/test.py listener
```

The external lifecycle harness makes itself a Linux child subreaper to collect the actual worker status after unpredictable supervisor death. This is a test-only facility; in deployment, the normal supervisor/service manager or designated reaper is responsible for orphan reaping. No claim of exact timeout while the parent is suspended or blocked in uninterruptible kernel I/O. Real named listener acceptance remains blocked by this host's AF_UNIX socket permission policy.
