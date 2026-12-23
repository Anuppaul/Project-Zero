# R20-C1 pre-implementation protocol

Frozen main: c0d2d38649ab0ba812d47e8f9a376a54ffc3ea1b. R20-B stats
(hash in r20b/SHA256SUMS), unchanged stream/entry and native CLI SDK.
Question: can a baseline-x86-64 SSE2 mask classifier accelerate the stats
hot loop without changing any R20 ABI semantics or dependencies?

Implement only stats v1 component, including a scalar tail; no POPCNT, AVX,
compiler, assembler or new imports. Use SSE2 byte masks and portable SWAR
population counting. Existing scalar implementation remains available.
Compare R20-B and R20-C1 against the existing conventional -O2 -s C baseline.
The C compiler must only build that baseline. Compare empty input and
8 MiB each of seeded random bytes, repeated text, all ASCII whitespace,
and one uninterrupted word; 12 matched triples per condition (six orders twice).
Record wall/child CPU, file/dependency footprint, and separate blocked-read
RSS/PSS samples from /proc. No cache flush; no CPU pinning.

Acceptance: exact stdout, exit and error behavior, same stream and ABI
including arbitrary split, zero-length, modular counts, no out-of-bound
reads, preserved nonvolatile registers. Reproduce via frozen native SDK.
Exercise all byte values and vector/tail boundaries and the prior ABI fixture.
Boundary and randomized direct ABI checks must be independent of app outputs.
Report any regression across workloads; throughput preference is >=20%
median wall reduction versus R20-B random 8 MiB, with no correctness regression.
No claim of physical Ubuntu validation, model telemetry, or release readiness.
Separate subsequent independent stream consumer into R20-C2 so this test
changes only the stats hot path.
