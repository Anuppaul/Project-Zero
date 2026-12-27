# R28-AK native proof-journal authority ABI

Publisher: `authority-publisher.elf summary|profile seconds name`;
R28-AI fd0 cookie, fd3 authorized connected display, open fd1/fd2.
Recovery: `authority-recover.elf name`; no cookie/display/std streams.
Both require readable FD4 (bundle directory), FD5 (independent proof directory),
distinct dev/inode, effective-UID-owned directories not group/other writable.
Names: R28-AI 1..64 canonical ASCII safe basename. Children receive neither
directory; descriptors above FD5 closed. No path traversal or fallback.

## PZWAUT01 journal

Exactly 232 bytes, unsigned little-endian; filename is the same basename
in FD5 as bundle in FD4.

| Offset | Bytes | Meaning |
|---:|---:|---|
| 0 | 8 | PZWAUT01 |
| 8 | 4 | version 1 |
| 12 | 4 | reserved 0 |
| 16 | 8 | FD4 device |
| 24 | 8 | FD4 inode |
| 32 | 4 | name length 1..64 |
| 36 | 4 | reserved 0 |
| 40 | 64 | exact ASCII name, zero padded |
| 104 | 128 | exact PZWRPL01 proof |

## Publication order

Preflight both directories and reject existing names in either.
Capture exact same-session bytes and validate same frozen consumer/receipt/
proof. Stage and sync anonymous 0600 bundle inode as R28-AI; stage independent
anonymous 0600 journal, write exact bytes and validate shape, sync, no-replace link into FD5,
verify name/held identity and bytes, fsync journal file and FD5, repeat
validation. Only then link bundle into FD4; verify and fsync bundle file and
FD4, verify both directory authorities and journal again. No rollback or
unlink of linked entries. Synchronous filesystem calls may exceed deadline.
No two-directory atomic transaction is claimed: an authority-only residue
is intentional and cannot recreate missing bundle bytes.

Exit 0 complete sync; before journal link R28-AI statuses 1 usage,
2 cap, 3 I/O, 4 deadline, 5/6 child failed, 7 conflict, 9 invalid report/source,
130/143 cancel. Once linked, phase results override underlying failure:
10 journal linked but durability/validation uncertain (bundle not linked);
11 journal sync sequence completed, bundle not linked by this invocation;
8 bundle linked, subsequent validation/sync uncertain. A crash may occur
at any boundary; inspect both names independently, never infer success.
A competing external bundle can exist even when this invocation did not link.

## Recovery order

FD5 is an independently trusted authority chosen by the caller. Check name,
record prefix, destination directory identity, padding, shape/owner/device/
single-link/size; open nofollow read-only, pin inode, read exact record.
Then open FD4 bundle and independently validate canonical framing, receipt,
CSV and recomputed proof against the journal. Revalidate both, fsync held
journal then FD5, recheck, fsync held bundle then FD4, reread exact held
bundle, revalidate directory, names and journal bytes. No mutation except
possible read atime. Exit 0 complete sequence, 1 usage/authority, 3 early I/O,
9 invalid/missing/mismatch, 8 sync/post-sync uncertainty. Missing bundle
remains missing; journal is not backup. Untrusted storage, malicious same-UID
writers, device/inode reuse over time and changes after final checks are not
excluded. SHA-256 proof is not a signature or physical witness. No actual
power-cut, hosted AI, accessibility or production acceptance promotion.
