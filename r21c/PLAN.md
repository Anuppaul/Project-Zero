# Frozen R21-C test scope
Hypothesis: bounded native versioned transaction journal can maintain all-or-none
publication and outperform optimized conventional C on matched operations.
Preserve R21-A/B without change. New separate filenames, wire format and apps.
One atomic snapshot of append-only generations; serial writer, CAS generation,
up to 15 unique sorted object IDs per transaction, 240 bytes per value,
tombstones, 256 generations. Full snapshot validation before output or mutation.
Copy-on-write replaces the snapshot only after file fsync; directory fsync
acknowledges durability. No retries on ambiguous rename. No in-place edits.
Compare same fixed format, CRC32C hardware instruction, bounds, fsync, validation,
and outputs. Benchmark paired launches and retain raw data.
Test malformed records, conflicts, history/deletion, capacity, concurrent writers,
readers, actual SIGKILL at each publication checkpoint and synthetic persisted
images. Native physical/VM power loss requires an isolated block device and
hypervisor, unavailable in this host; do not equate process kills with power loss.
