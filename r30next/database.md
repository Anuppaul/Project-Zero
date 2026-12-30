# R30-L · Embedded transaction store

A single private directory contains a sorted, unique u32 primary key index with u32 values. The native store holds 1,024 records and accepts up to 256 operations per transaction. Key zero and the full unsigned range are legal. Both the application and the callable implementation use literal Linux x86-64 machine bytes.

## Reproduce

From the repository root, use a fresh private folder for the build.

```sh
dir=$(mktemp -d)
python3 -B r30next/build.py "$dir/out" database
python3 -B r30next/test_database.py "$dir/out"
```

The external test oracle uses Python dictionaries, sorted keys, bisect and zlib CRC-32. Verification covered 320 individual bit flips, 1,538 indexed lookups, 800 randomized transactions and four 256-operation transactions filling the database. A real SIGXFSZ interrupted staging after 17 bytes. A fresh process read the previous commit, retried the transaction and recovered. Further checks covered lock contention, stale writers, duplicate keys, failed predicates, corrupt generations, symlinks, capacity and generation overflow.

## Application and ABI v1

Run `pz-db` with a readable private directory on FD 3 and one binary request on stdin. Output goes to stdout. Exit status zero indicates success, one indicates failure. All wire integers are little-endian u32. Use the callable ABI to distinguish errors.

| Request words | Result |
|---|---|
| 0, key | generation, value |
| 1 | complete sorted snapshot |
| 2, expected generation, operation count, triples | new snapshot after commit |

Each triple contains opcode, key and value. Opcode 1 inserts or updates, 2 deletes an existing key with a required zero value field, 3 inserts only when absent, and 4 asserts a matching existing value. Operations see earlier changes in the same batch. A failed operation discards the entire batch. A successful batch increments generation once. An empty database begins at generation zero. Use the observed generation in the next write.

Snapshot bytes consist of ASCII `PZD1`, generation, count, sorted key/value pairs and a trailing CRC-32 over all preceding bytes. Total size is 16 + 8 × count. CRC checks accidental corruption and supplies no authenticity guarantee.

SysV AMD64 entry points return signed i64. All sizes and capacities use u64. Provide valid, stable mapped buffers of the stated sizes.

| ID | Arguments | Success |
|---|---|---|
| 247 | snapshot pointer, exact bytes, mode u32 (0 verify, 1 seal writable image) | generation after structural and CRC checks |
| 248 | sorted pair array pointer, count u32, key u32 | lower-bound index, including count at end |
| 249 | source snapshot, exact bytes, batch starting with expected generation, batch bytes, distinct writable scratch, capacity at least 8,208 | candidate snapshot size. Discard scratch on error |
| 250 | directory FD, request, exact bytes, distinct writable output, capacity at least 8,208 | output byte count. Uses 238–240 from the verified catalog and the transaction primitives internally |

Errors include -2 missing record, -11 lock unavailable or stale generation or failed predicate, -17 duplicate, -22 malformed input, -28 full, -74 no usable snapshot despite existing data and -75 generation overflow. Other negative I/O errors propagate. A -4096 result indicates rename succeeded but directory sync failed. Reread before deciding whether to retry, including after losing the output stream.

## Persistence boundaries

Use a dedicated directory on a local filesystem supporting directory flock, atomic rename and fsync. The store opens a separate file description for each call and acquires a nonblocking exclusive advisory lock through completion. All writers must cooperate. No unrelated process may use the reserved names `table.a`, `table.b` and `.pz-stage`. Entry 250 needs approximately 25 KiB of stack plus normal call overhead.

The greatest valid generation wins, even generations in A and odd in B. Each commit validates and builds a private candidate, clears abandoned staging under lock, then syncs and atomically replaces the alternating slot. Missing or malformed latest data can roll the visible state back one generation when a previous valid snapshot remains. Generation checks then apply to that recovered state. A successful next commit replaces the bad slot. Two absent slots initialize empty. With no valid copy and evidence of damage, or on a read I/O error, the store refuses to publish. The lab tested process interruption and injected file damage. Physical power loss, hostile directory changes, distributed locks and arbitrary SQL are outside this profile.
