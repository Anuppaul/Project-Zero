# Native report publisher ABI (Linux x86-64)

New separate artifact, unchanged R28-Y supervisor and embedded Inventory Tally v7, Summary and CSV Profile v2. Native workflow: summary|profile seconds output-name; exactly three arguments, seconds canonical 1..3600. fd0 cookie, fd3 connected authorized blocking display transport, fd4 explicit output directory. Fds 0..4 open for workflow; fd1/fd2 retained, publisher emits no stdout/stderr. Child stdout is private pipe as in R28-Y. Resync: resync output-name expected-hex; requires fd4 only of these authority fds; fd3 not required or used. Expected hex canonical lowercase, even 2..1024 digits, exact 1..512 bytes.

Output name first character ASCII letter/digit; rest ASCII letters/digits/dot/hyphen/underscore, max64 bytes. No slash, leading dot, empty, traversal, whitespace or non-ASCII. Directory descriptor must be readable non-O_PATH directory owned by effective UID, not group/other writable. Stable authorized directory inode and cooperative same-UID actor assumed (not hostile same-UID protection). FD4 set CLOEXEC in publisher's private descriptor table, verified; close_range from 5 drops unrelated inherited fds, both children close fd4. No borrowed open-file-description flag modification. Ambient cwd not used. Existing names of any type refused before launch, final link no-replace enforced independently against concurrent creators.

## Workflow state

Both raw child wait statuses must be zero. Read exactly the approved consumer's 1..512-byte admitted report from private pipe, after both reaped and no remaining writers. Before opening any file check monotonic workflow deadline and signals. Open anonymous regular O_TMPFILE relative to fd4 ("." as fixed directory component), set fchmod 0600 even restrictive umask; check euid owner, mode 0600, zero nlink/size, same directory device. Write exact report and fsync inode; check identity, zero nlink and size. Recheck deadline/signal immediately before linkat(tmpfd,"",fd4,name,AT_EMPTY_PATH). Atomic link is commit point. EEXIST is conflict; no fallback to rename or replacement. Before commit, ordinary failure or process exit closes anonymous inode without named residue. After successful link, verify name via nofollow stat (same device/inode, euid, mode0600, single link, exact size), fsync file metadata again then fsync directory, reverify exact identity; never unlink on post-link uncertainty. INT/TERM blocked, cancellation checked before commit; after link, finish sync rather than deliberately abandon publication. SIGKILL/SIGSYS uncatchable; after commit a complete file may be visible even without success exit. Kernel/FS support required; no procfs, pathname fallback or hard real-time guarantee for filesystem syscalls or uninterruptible states. System-level core collection outside native publication contract (external crash tests disable core files).

## Resync

Explicit caller supplies exact expected bytes, not a digest or inferred report. Nofollow name stat and open relative fd4; require regular effective-UID-owned mode0600 single-link file of expected size, preserve device/inode identity. Read exact bytes plus EOF probe; compare to supplied bytes, verify fd/name identity and size, fsync file and directory, verify name again. No write/create/unlink/replace, no schema or workflow provenance certification, no automatic recovery of missing bytes or arbitrary stale files. Existing file mismatch returns 9. Stable cooperative directory/file assumed; identity checks do not defeat hostile same-UID in-place writes. Recovery uses fixed 30s pre-sync deadline checks, not a hard bound on filesystem sync.

| Exit | Meaning |
| ---: | --- |
| 0 | Committed file and required syncs/identity checks succeeded, or exact-byte resync succeeded |
| 1 | Invalid args or required descriptor/directory authority |
| 3 | Setup, pre-commit I/O, read/write or cleanup failure |
| 4 | Workflow monotonic deadline before link |
| 5 / 6 | Producer / consumer nonzero raw wait status |
| 7 | Existing name / atomic link conflict (no overwrite) |
| 8 | Post-link metadata/sync uncertain, or resync sync/identity failure; inspect, do not delete blindly |
| 9 | Explicit resync target or exact-byte mismatch |
| 130 / 143 | SIGINT / SIGTERM before commit |

R28-Y child supervision, raw status admission, signal handling and two-second cleanup budget preserved. Producer process success does not attest every GUI export click; a visible zero-byte export failure followed by normal GUI close is possible. Report certifies only actual accepted records and process status. File fsync + directory fsync are lab kernel calls, not actual power-loss or physical disk guarantee.
