# R22-K confined package ABI (experimental)
Linux x86-64, 4 KiB pages, openat2-capable kernel and trusted mounted procfs. No dynamic linker or shared userspace library. Existing frozen R22-J package images and version policy unchanged.

## Raw loader
`loader.bin` offset 0: System V AMD64 `void *load_at(int rootfd, const char *component)`. Caller supplies a readable NUL-terminated component, length 1–64 ASCII bytes, only A-Z a-z 0-9 . _ -, not "." or "..". No nested paths. Rootfd must refer to an euid-owned directory of exact 0700; caller retains descriptor ownership. Returns private 8,192-byte RX snapshot with exact 6,335-byte package, or NULL. Caller munmaps successful result. File must be euid-owned regular mode 0400 or 0600, one link, exact size. openat2 uses O_PATH|O_CLOEXEC and BENEATH|NO_SYMLINKS|NO_MAGICLINKS|NO_XDEV. No permissive fallback. Only after initial stat passes, reopen using /proc/self/fd/N, O_RDONLY|O_NONBLOCK|O_CLOEXEC; repeat file trust and same device/inode checks. Exact read and EOF, two SHA-256 pins and version-specific metadata, then RX. No package code called. Kernel and procfs must be trusted; permissions checked at observed points rather than immutable proof of ownership.

## Manager
`lifecycle ROOT_FD i|u|r SOURCE_NAME` with decimal inherited descriptor >=3; independent open directory description via openat(fd,".",O_DIRECTORY|O_CLOEXEC), validate owner/mode, then nonblocking exclusive flock. No cwd change. Reject reserved source names active.pkg and stage.pkg. Use same loader for source, existing active, and stage. Stage created exclusively mode 0600 subject to umask, fsync/close, rechecked, renameat2 within root, fsync root. All mutations use dirfd-relative calls; same R22-J version transitions/status meanings. Root is selected and opened by caller, not a path string provided to manager. Passing unrelated trusted root is caller authorization error. Root rename does not redirect descriptor. Cooperative locking, no adversarial same-UID writer guarantee between stage recheck and rename, no privileged/mount attacker guarantee. Hardlinked package names rejected; removing stale reserved symlink only unlinks that entry. Local storage may block.

| Exit | Meaning |
|---:|---|
| 0 | Activation and sync completed |
| 1 | Malformed CLI |
| 2 | Lock, stage or precommit I/O error |
| 3 | Root/source/active policy, file trust, pin or version failure |
| 4 | Rename completed; postcommit sync/checkpoint failure |

Diagnostic variants only: lifecycle-before stops before staged revalidation; lifecycle-after stops after rename; lifecycle-open stops immediately after O_PATH trust check for every package load. SIGSTOP is not normal behavior. No signatures, anti-rollback authority, whole-process sandbox, physical power-loss or cross-UID validation claim.
