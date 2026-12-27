# R28-AM — Native unified recovery inventory report

Bounded cloud candidate. One new **16,013-byte literal native static
inventory-report.elf** orchestrates the exact frozen R28-AL scanner and
classifier, embedded as reviewed machine-code binaries, sealed in memfds,
launched by execveat with isolated output pipes. Native orchestration only;
Python is external byte layout and tests. Prior binaries and release
acceptance stay unchanged.

Output one sorted canonical JSON report after four identical name scans,
two complete classifier passes, before/after object metadata comparison for
each entry, and a final metadata sweep. Failure or detected uncertainty
before report emission yields no output. No sync, repair, overwrite or
cleanup. A read can update atime. Not a locked or atomic snapshot; changes
between observations or after the final check may remain undetected.

25 candidate groups: 15 unified inventory/fault/race groups, 4 actual private
Xorg workflows, 6 installed native-author groups. Includes all 256 maximum
length names, both selectors at 3,120 rows, independently valid mismatched
pairs, exact repeat outcomes, real seccomp faults on sealing, fork, exec and
getdents, and six deterministic kernel-notification mutation cases including
same-name replacement retaining the same classification codes.

Run `./r28am/verify.sh` (private namespace, Xorg, seccomp notification,
existing lab dependency chain required). `--new-only` skips frozen replay;
`--require-external` returns 3 after lab verification. See [ABI](ABI.md).
No physical power-cut, hosted model, accessibility or production acceptance
promotion.
