# PZTV1: bounded native versioned multi-object transaction store

Linux x86-64, SSE4.2 (CPUID checked), glibc 2.34+ loader. All app instructions
are manually authored native bytes; the R20-B CLI resolver supplies ELF
layout. Runtime syscalls and shared input/output and publication primitives
are reused from R21-A/B. No Python or compiler needed to run the native apps.
These are CLI contracts, not yet a public reusable function ABI.

## Command interface

Every app accepts exactly one argument: an existing dedicated directory.
Reserve `versions.pzt` and `.pz-txn-pending` exclusively. Do not rename the
directory, mutate published inodes, hardlink them, or allow uncooperative writers.

| App | Standard input | Standard output |
|---|---|---|
| commit | Exactly one 4096-byte transaction, then EOF | None |
| get | 16 bytes: LE u64 generation + LE u64 object ID, then EOF | Exact value, including empty value |
| snapshot | Ignored | Entire validated immutable journal image |
| check | Ignored | None |
| recover | Ignored | None |

Generation 1 is the first transaction. A commit's generation must equal
current generation + 1. This is an optimistic concurrency precondition:
only one of two competing commits for the same generation can succeed.
A reader can select generation 1..current; UINT64_MAX means latest.
Object IDs are nonzero unsigned 64-bit integers; IDs not yet set or
tombstoned at the requested version return status 4. Historical values remain
queryable even after deletion. Snapshot gives a consistent multi-object
read, including history, without a race between independent get calls.
Client can decode a snapshot or pin its explicit generation for multiple
gets. No write output is returned until the acknowledgement boundary.

| Status | Meaning |
|---|---|
| 0 | Complete validation/read, or both durability barriers acknowledged |
| 1 | Invalid input/store, unsupported CPU, I/O failure before publication |
| 2 | Rename attempted or directory fsync failed: outcome uncertain |
| 4 | No store, generation, or object at the requested version |
| 5 | Well-formed transaction has unexpected generation (conflict) |
| 6 | 256-generation capacity reached |
 
On 2 recover and inspect snapshot before making another decision; never blindly retry.
A successful process exit does not establish physical device guarantees.

## On-disk and wire format (little endian)

Snapshot: 16-byte header (8 bytes `PZTV1\0\0\0`, u64 count 1..256),
followed by exactly count 4096-byte records. No trailing data or empty file.
Header count and exact length are validated; each record must have the
expected consecutive generation and valid CRC. Maximum snapshot 1,048,592 bytes.

| Record offset | Size | Field |
|---|---:|---|
| 0 | 8 | Generation (u64) |
| 8 | 4 | Count (u32, 1..15) |
| 12 | 4 | ASCII PZT1 |
| 16 | 256 × count | Active object entries (sorted strictly by ID) |
| 16 + 256 × count | Remaining through 4091 | Unused bytes; zero recommended |
| 4092 | 4 | CRC32C (Castagnoli, init/final XOR all ones) over bytes 0..4091 |

Each entry: u64 object ID at +0, u32 length at +8 (0..240 bytes, or
0xffffffff for tombstone), u32 reserved zero at +12, payload at +16.
Unused payload bytes ignored (zero recommended) but CRC-covered. A tombstone
may delete a nonexistent key. IDs must be unique per transaction. CRC detects
accidental corruption, not authentication; historical rollback to a fully
valid earlier snapshot cannot be detected without external trusted state.

## Atomicity, recovery and limits

Directory flock serializes cooperating writers and recovery. Reader opens
a stable regular-file descriptor (O_NONBLOCK/O_NOFOLLOW); validates the
entire journal before emitting anything. Writer loads and validates existing
snapshot, validates incoming transaction and checks generation/capacity,
then creates exclusive pending (0600), writes whole updated journal,
fsyncs file, checks close, renames pending over current, fsyncs directory.
Recovery discards pending, syncs directory and validates current; never
promotes pending or repairs a corrupt snapshot. Initial directory creation
must already be durable. Reader may observe new image after rename before
writer acknowledgement. Crash before rename leaves old current or absence;
after rename but before dir fsync, durability outcome depends on filesystem.
File/dir fsync failures are handled as defined above. Snapshot output to
an external pipe is not atomic against output-device failure.

Bounded 256 transactions, 15 changes per commit, 240 bytes/value, ~1.06 MiB
stack; copy-on-write O(history) work and space. No compaction, external
blob store, cryptographic auth, hostile-directory sandbox, transaction
across directories, or hardware failure repair. CRC32C requires SSE4.2;
no fallback in this milestone. This is a lab storage contract, not an
unbounded production database. Actual QEMU and physical power cut tests
are separate evidence gates.
