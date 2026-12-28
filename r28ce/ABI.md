# dbes-receipt-publish ABI

Linux x86-64, static literal machine-code executable. Same exact selector and observed-supervisor-exit arguments as R28-CC; FD0 regular receipt input; FD3 is an already-open caller-owned directory (exact mode 0700, non-O_PATH). It must be owner-controlled, stable, on a filesystem providing Linux renameat2 RENAME_NOREPLACE and fsync semantics. No arbitrary names, paths, overwrite or payload execution. FD0 is read from offset zero with bounded pread; the same private verified byte buffer is written, avoiding verify-then-reread source substitution. FD4+ closed before creation.

Fixed stage .pz-receipt.stage (openat O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC, mode 0600, umask 077); final receipt.pzrsup. Stage is created only after complete inline R28-CC verification. Write loop, file fsync, complete chunked byte reread and EOF check; stage identity/mode/owner/link count/size checked immediately before renameat2(RENAME_NOREPLACE); directory fsync after rename. No final name is created by this invocation before successful rename. On precommit errors cleanup only attempts to unlink the original checked stage identity; no stale-stage scavenging or overwrite.

Exit contract:
- 0: exact verified receipt renamed without replacement, file and directory fsync returned success. Valid negative supervisor receipt is not a successful build.
- 1: invalid arguments, nonregular input, or invalid FD3 directory.
- 2: invalid receipt/framing/identity/digest/semantic mismatch.
- 3: input syscall or SHA failure.
- 4: stage/final collision; any newly created stage cleaned and directory synced. Existing names untouched.
- 5: precommit syscall/write/readback/rename failure; no final committed by this process; no newly created stage remains after successful cleanup.
- 6: rename succeeded but directory fsync failed; final exists, durability uncertain; do not blindly retry or delete.
- 7: stage identity/cleanup uncertainty; operator must inspect the owner-controlled directory. Never assume a fresh publication.

No stdout/stderr. Unkeyed receipt hashes are not producer authentication; supplied supervisor exit must come from actual caller observation. Does not defend against hostile same-UID mutation of private directory/name between identity check and rename/unlink, arbitrary filesystem semantics, power-loss, or malicious kernel. Crash before rename may leave a stale stage, which later calls refuse. Exit 6/7 are implemented but not independently injected in this lab.
