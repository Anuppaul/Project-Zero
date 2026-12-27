# R28-AG source replay ABI

Linux x86-64, no arguments: fd0 v3 receipt to EOF, fd3 exact Inventory Tally CSV
to EOF, fd1 replay record. No path lookup, file creation or extra output by the
verifier itself. Input limits: v3 receipt 129..640 bytes, CSV 0..65,520 bytes
(0..3,120 complete 21-byte records). A one-byte overflow probe detects excess.
Source record: exactly six ASCII digits, comma, six ASCII digits, comma, six
ASCII digits, LF. No BOM, whitespace, CRLF, headers, NUL, empty field or partial
row. R28-AF exact semantics and all v3 image pins remain.

For summary, recompute and compare rows, first, last, min and max per column.
For an empty CSV, require rows=0; v3 independently requires all four null
fields. For profile, fixed row grammar and exact count imply all eight
v3 profile fields (bytes=21*rows, fields=3*rows, zero extra/empty/quoted/ragged
fields, column counts 3 or 0). No output until both streams have reached EOF
and matched.

## Output: PZWRPL01 (128 bytes exactly)

| Offset | Bytes | Meaning |
|---:|---:|---|
| 0 | 8 | ASCII PZWRPL01 |
| 8 | 4 | version 1 |
| 12 | 4 | v3 receipt selector (0 summary, 1 profile) |
| 16 | 4 | exact validated CSV row count |
| 20 | 4 | exact CSV byte length |
| 24 | 4 | exact v3 receipt byte length |
| 28 | 4 | reserved zero |
| 32 | 32 | SHA-256 of entire supplied receipt |
| 64 | 32 | SHA-256 of entire supplied CSV |
| 96 | 32 | SHA-256 of exact report bytes |

Integers unsigned LE. SHA-256 uses exact frozen SDK component ID 1; write uses
ID 101. Receipt and source bytes already read into a bounded private frame;
no re-read of a potentially changing input during hashing. This is not
authenticated metadata and contains no trusted timestamp, signature or
claim that the given source was captured during the original publication.
Source-only aggregate collisions are intentionally accepted and distinguished
by source digests. V1/v2/probe receipt domains are rejected.

| Exit | Meaning |
|---:|---|
| 0 | Exact proof record written |
| 1 | Invalid arguments, receipt framing/integrity/domain/semantics |
| 2 | CSV exceeds 65,520 bytes |
| 3 | Input/output or signal setup failure |
| 6 | Malformed CSV or truncated row |
| 7 | CSV-derived report metrics differ |

Raw reads retry EINTR; EAGAIN or other I/O failure returns 3. SIGPIPE ignored
for output failure. Blocking input and output are caller-managed and may wait
without a deadline. Output failure may leave a partial record; discard on
nonzero exit. Fd0/fd3 are borrowed streams; the tool consumes their contents
without changing file status flags. No source identity, immutability or
independence claim beyond the bytes actually read.
