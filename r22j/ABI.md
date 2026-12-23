# R22-J experimental native package lifecycle and two-consumer integration

Linux x86-64, 4 KiB pages. The two allowed images have exact 6,335-byte layouts and identical R22-H public component code/ABI. Version 1.1 is an experimental metadata-only minor bump (byte 12 changes from 0 to 1), not a new component capability. Digests:

| Package | SHA-256 |
|---|---|
| [v1.0](../r22h/network-sdk.bin) | a6c3d2b09f394f52b06ba9b422c570506c627a3c4a6f06b2e84a8fb6da85d290 |
| [v1.1](network-sdk-v1.1.bin) | f05bb7c70dd09cab494415b4d87d36ff6ea9ff3ed3e68e3370de33ef5a862cd6 |

## Version-aware loading

`loader.bin` offset zero has same call contract as [R22-I loader](../r22i/ABI.md): load(path) -> private 8,192-byte RX snapshot or null. One bounded read, exact EOF and regular file size, SHA-256 match against either pinned digest, exact header match selected by minor, then RW->RX seal. `resolver.bin` offset zero accepts same R22-H structural lookup arguments and either exact header; version-specific offsets unchanged. Caller must use validated immutable snapshot; structural resolver alone is not payload authentication. Caller owns mapping lifetimes. No native signature trust, generic version negotiation, or hostile path confinement.

## Manager CLI

`lifecycle DIRECTORY i|u|r SOURCE_PACKAGE`. Directory is an existing caller-owned private local directory with cooperative writers; no global installation, user system paths or external commands. SOURCE_PACKAGE is resolved relative to original cwd (or absolute), before changing cwd to opened directory. Fixed names `active.pkg` and `stage.pkg` are reserved for this tool. Directory final symlink rejected; intermediate paths not confined. R22-I source path restrictions apply; source file opened before fstat, arbitrary devices not safe path choices.

| Operation | Required current | Required candidate | Result |
|---|---|---|---|
| i | absent | v1.0 | v1.0 |
| u | v1.0 | v1.1 | v1.1 |
| r | v1.1 | v1.0 | v1.0 |

No implicit rollback backup; caller provides exact approved prior package for explicit rollback. A normal update cannot downgrade; corrupt/unapproved active files fail closed. No anti-rollback protection against a hostile writer changing directory contents; explicit authorized rollback permits reinstalling v1.1 later.

Acquire trusted directory FD, nonblocking exclusive flock and fchdir; validate current active where required. Remove stale reserved stage under lock after validation. Exclusive new stage file (0600 requested, affected by umask), nofollow, write exact validated source snapshot, fsync file and close. Re-open and re-validate stage pin/metadata and intended minor immediately before activation; discard validation mapping. Atomically rename stage to active in same directory with renameat2 (NOREPLACE on install); fsync directory. Existing readers retain prior inode or private snapshot. No code execution from any package by manager. Kernel reclaims FD/locks and mappings on exit; before-rename error attempts stage cleanup, later valid operations recover leftover reserved stage. Directory fsync failure after rename gives distinct status: active already changed, durability unconfirmed; no automatic compensating rename.

| Exit | Meaning |
|---:|---|
| 0 | Completed rename and file/dir sync |
| 1 | Invalid arguments |
| 2 | Local I/O, lock, stage validation, or pre-commit failure |
| 3 | Invalid source/current version/policy |
| 4 | Rename completed, directory sync/after-commit checkpoint failed |

No stdout. Diagnostic `lifecycle-before` stops at SIGSTOP after writing/fsync/close and before stage revalidation/rename; `lifecycle-after` stops immediately after rename before directory fsync. These are deliberate test binaries, not distribution requirements. SIGKILL tests prove observed process interruption/atomic name behavior, not physical power-loss durability. No uncooperative-writer guarantee between stage revalidation and rename.

## Independent consumers

- `exchange PACKAGE [a|b|f]` derives R22-I's binary consumer; uses the two-version loader and resolver. Same local framing and protocol.
- `ping PACKAGE FD` is independent fixed-payload native client. Decimal inherited connected Unix stream FD 3..INT_MAX, exclusive descriptor ownership; uses loader, boot, client init/progress exports; sends exact ASCII `PZ-PING-1` via PZE1, requires receipt and EOF, closes FD, stdout 12 bytes: u32 LE catalog minor, u64 LE validated FNV-1a receipt. Exit 0 success, 1 invalid args, 2 transfer/output failure, 3 invalid package. Peer policy, deadline, kernel restrictions inherited from R22-G/D2. No listener, remote authentication or durability.

Both may load the same active file independently at process startup. Each owns a private RX snapshot, not a shared live mapping, and existing processes are not hot-patched by activation. Local file and output operations may block.
