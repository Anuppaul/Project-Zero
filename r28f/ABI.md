# R28-F exact native tree admission (read-only)

Linux x86-64, 4 KiB pages, static ELF, no loader/library. Run the
separate, independently trusted `dbes-verify-tree` executable with no
arguments and an already-open FD3 to the candidate root (owned by the
effective user, mode 0700). FDs 0–3 must exist; extras are closed.
Opens a fresh descriptor to ".", takes a nonblocking shared flock,
and verifies the entire fixed tree. Cooperating writers must honor
the same lock, and caller must prohibit concurrent tree mutations,
untrusted same-UID processes and namespace/mount replacement.
No mutation, extraction, signing, activation or candidate execution.

Every directory is opened anchored to its parent using O_NOFOLLOW,
requires the exact owner/type/mode, and is enumerated with getdents64.
All expected relative paths are fixed in the verifier; count must match
each directory, including empty ones. Each file must be a regular
single-link owned file of exact size/mode, opened no-follow and
nonblocking; fstat identity matches pre-open metadata and the
post-hash metadata. Read exact bytes and compare SHA-256 against the
literal embedded file pin. Excludes no file, including MANIFEST.json.
Kernel syscalls, stable caller-protected tree, process stack and file
descriptor limits must support this operation. No guarantee of
coherent snapshot against an uncooperative writer or hostile owner.
A successful verification is identity evidence, not code safety,
signature validity or production authorization.

Exit 0 and stdout exactly `VERIFIED f91d7dd9f626b4c4a373912fc2aa86c127e8e5ba5e927f52e44e1a37d6076739` plus LF.
Exit 1 on mismatched argument/metadata/hash/count/lock or syscall
failure; no success acknowledgment on ordinary failure (output
failure may yield a partial acknowledgment). No input on stdin is
interpreted. The verifier has no generic path or catalog selection.
Old RC1/RC2 native deploy/transition managers are not updated.
