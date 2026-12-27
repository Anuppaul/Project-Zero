# R28-AW guarded stored-envelope resync ABI

Invocation:
`envelope-resync.elf name token raw-wait-status stored-name body-sha256 device inode`.
Arguments and FD1/4/5/6 follow [R28-AV](../r28av/ABI.md).
Additional expected body digest is exactly 64 lowercase hex digits
(the R28-AT envelope_body_sha256 field, not the full-file digest).
Expected device and inode are canonical unsigned 64-bit decimal
0..18446744073709551615, no leading zeros except 0. Explicit caller
expectations can come from an independently admitted inspection.
No assertion about the trustworthiness of their source.

Perform fresh complete R28-AV admission: no-follow preflight,
owner-only 0600 single-link regular file, expected dev/ino before
open, O_RDONLY|O_NONBLOCK|O_NOFOLLOW|O_NOATIME|O_CLOEXEC, exact
bounded first read, independent full envelope semantics and digest,
explicit original recovery context and expected body SHA-256,
second exact pread and all identity/context checks. No fsync before
all these checks.

Then fsync admitted held file, compare held/named metadata and exact
reread, revalidate all three directory authorities, check storage
again. Only if all checks agree, fsync held FD6 storage directory
and perform same complete checks once more. No changes to evidence
bytes, namespace or mode, no replacement or automatic cleanup.
After first sync attempt all subsequent check or sync failures are
uncertainty. No rollback or assertion that a failed fsync did nothing.

After both completed checked stages emit canonical JSON fields:
`resync` (stored-envelope-resynced), `sync_attempted` 2,
`sync_completed` 2, `sync_checked` 2, `stored_name`,
`stored_device`, `stored_inode`, `stored_bytes`, `envelope`
(nested exact R28-AT consistency object). Exit and full report are
both required. Evidence records historical recovery content: resync
does not execute or change that recovery.

| Exit | Meaning |
|---:|---|
| 0 | Completed checked resync for successful recovery evidence |
| 10 | Completed checked resync for non-success recovery evidence |
| 1 | Invalid invocation/descriptor/initial authority |
| 3 | Pre-sync I/O failure |
| 7 | Initially absent name |
| 8 | Changed/indeterminate observation or sync/check uncertainty |
| 9 | Invalid initial shape or internally inconsistent envelope |
| 13 | Expected digest, identity or historical context mismatch before sync |
| 14 | Final report write failure after completed sync/checks |

Failure reports emit no canonical success output (write failure may
expose prefix). A killed process may have attempted or completed
syncs; no implicit success. No automatic retry. No extra file
writes, creation, chmod, link, unlink, fork, flock or exec of
another image. No target file lookup. A racing writer can act
between or after checks; these are ordered observations, not an
atomic snapshot or hostile filesystem sandbox. No hard deadline
for blocking kernel I/O. No guarantee of physical survival,
authenticated origin, or authorized external filesystem behavior.
No O_NOATIME fallback or privilege escalation.
