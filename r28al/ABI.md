# R28-AL read-only inventory/classification ABI

Both tools require explicitly granted readable directory FD4 (bundles) and
FD5 (independent journal), distinct device/inode, owned by effective UID,
not group/other writable; FD1 writable pipe/FIFO for the report.
No stdin, display or stderr needed; unrelated descriptors closed.
Output consumer must drain the pipe; synchronous calls do not guarantee a
wall-clock deadline. Discard incomplete output after a nonzero status.
Regular-file stdout is refused to avoid accidental mutation.

## Inventory

`inventory-names.elf` takes no arguments. Opens an independent directory
stream relative to each granted FD (dot, O_DIRECTORY), validates the held
directory identity, reads getdents64, admits canonical 1..64-byte R28-AK names
(no hidden names, whitespace or non-ASCII), skips only dot and dot-dot,
deduplicates and lexically sorts in unsigned ASCII order. All entry types
are listed so invalid objects are visible. Fixed table cap 256 unique names,
1,032 total observed directory records including dot entries (bounded scan).
One newline-delimited name per line; empty result for no names. No output
until enumeration/validation complete. No changes to borrowed directory
offsets. Final directory identity/shape checked. Exit 0 complete output,
1 usage/authority, 2 cap, 3 syscall/output failure, 9 unsupported name.
This is not an atomic directory snapshot; concurrent changes can be missed.

## Single-name classification

`inventory-classify.elf name` takes one canonical basename. Reports one
34-byte canonical JSON line on stdout:
`{"journal":1,"bundle":1,"pair":1}` plus LF. Each numeric code is as follows.

| Journal/bundle code | Meaning |
|---:|---|
| 0 | absent (ENOENT on initial and final name check) |
| 1 | admitted structure/content at observation |
| 2 | invalid or unadmitted (e.g. wrong mode/type/size, syntax or digest) |
| 3 | indeterminate due to I/O or detected identity/content change |

Journal code 1 checks exact R28-AK record prefix/name/directory binding,
proof header syntax/length/row count, and file identity/readback. It does
not authenticate or independently verify digest fields without bundle.
Bundle code 1 checks exact framing, canonical v3 report, CSV syntax,
computed aggregates, recomputed replay proof and exact second full read.
The two assessments are independent. A valid bundle without a journal is
not authorized; a valid journal without a bundle is not a backup.

| Pair code | Meaning |
|---:|---|
| 0 | not both admitted |
| 1 | both admitted and expected/recomputed proof matches |
| 2 | both admitted but expected proof mismatches |
| 3 | either side indeterminate |

Final checks revalidate admitted journal and named bundle identity and
absence; no operation-wide exclusion of external writers, no claim to
detect all races (including changes after final reads). A matched pair is
content-consistent, not a durability or authentication assertion. Reads may
change atime; no fsync or mutation of target files. Exit 0 report produced
(any state); 1 usage/authority; 3 directory authority changed or output
failure. Missing/invalid states are data rather than process failure.
