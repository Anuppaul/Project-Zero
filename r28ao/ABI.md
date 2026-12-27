# R28-AO recovery plan ABI

Invoke `recovery-plan.elf` with no arguments, readable explicit bundle
directory FD4 and distinct authority journal directory FD5. Same owner,
permission, descriptor and nonblocking shared flock admission as R28-AN;
stdout must be a blocking writable pipe/FIFO. No target path lookup outside
the explicit directory authorities. Leases remain through final output.

Output is canonical single-line JSON with snapshot "leased-observed-stable",
policy "PZWPLAN1", and sorted entries with name, journal, bundle, pair,
action and token. State codes inherit R28-AL: 0 absent, 1 valid/matched,
2 invalid/mismatch, 3 indeterminate (whole report refused).

| Journal | Bundle | Pair | Action | Token |
|---|---|---|---|---|
| 1 | 1 | 1 | retry-resync | SHA-256 hex |
| 1 | 1 | 2 | preserve-mismatch | null |
| either invalid | | | preserve-invalid | null |
| 1 | 0 | 0 | preserve-journal | null |
| 0 | 1 | 0 | require-authority | null |
| 0 | 0 | 0 | hold-absent | null |

Retry means eligible for a fresh guarded retry, not an instruction to
automatically execute or certify durability. Exact independent journal
proof is required; quiet metadata or a valid bundle alone is insufficient.

## Intent commitment

SHA-256 of a fixed 504-byte little-endian record: 8 ASCII bytes PZWPLAN1;
four u64 (bundle directory device/inode then authority directory
device/inode); u32 name length and zero reserved u32; 64-byte zero-padded
ASCII name; exact independently admitted 232-byte PZWAUT01 journal; then
80-byte bundle and authority metadata records. Each metadata record
contains presence u32; device, inode, nlink u64; mode, uid, gid u32;
size u64; signed seconds/nanoseconds i64 for mtime then ctime.
No padding beyond explicit fields. Tokens are lower-case 64-hex strings.
Read journal through separately opened/pinned descriptor, compare token
and metadata on repeat passes. Same-byte replacement and metadata change
invalidate prior observations. No external secret or trust implied.

Exit 0 success; 1 invalid usage/authority or output shape; 2 capacity;
3 other I/O/admission fault (including incomplete output); 8
indeterminate/changed observation; 12 lease busy. Up to 256 admitted sorted names; no
partial report on pre-output failure. A downstream I/O failure can expose
a prefix; require EOF, exit zero and exact canonical parsing. Reads may update filesystem atime; no explicit target writes. Shared
advisory locks protect only cooperating operations; no atomic snapshot,
durability, authenticated provenance or external acceptance claims.
