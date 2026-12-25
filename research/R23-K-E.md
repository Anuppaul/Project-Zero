# R23-K-E — Native signed-stage archive decoding foundation

**Laboratory verified for declared isolated decoder.** Frozen parent `6ce5d05e7ab57e33e39768e9112ac4ee9d95ce9d`. Frozen R23-A archive (41,012 bytes, SHA-256 d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f) decoded to 194,560 bytes, SHA-256 d2d2464c74fe93416ba65ff91fc8aa4332262a61b63e96d27a633dab928c866b, byte-identical to the independent gzip oracle.

## Implementation

| Component | Measurement |
|---|---:|
| Static native decoder ELF | 3,533 bytes |
| Installed shared runtime libraries | 0 |
| Compressed member budget | 4,194,304 B |
| Expanded output budget | 4,194,304 B |
| Anonymous guarded mapping (virtual, not RSS) | 0x805000 bytes |
| Guard pages | 2 × 4,096 B |

Literal x86-64 instruction bytes and direct system calls. Stored, fixed and dynamic DEFLATE; canonical Huffman count/symbol decoding; malformed/oversubscribed/incomplete tree refusal; repeat and backreference bounds; reserved symbols refused. Gzip CRC32 (IEEE) and ISIZE, exact consumed payload byte boundary, full input read bounded by cap+1; no stdout before full validation. Anonymous non-executable mapping, PROT_NONE guards between input/output and after output, verified live. No runtime Python, C/Rust, compiler or assembler. Python only layout/constants, external fixtures, oracle and measurements. One RX LOAD and RW non-executable GNU_STACK; no PT_INTERP. Binary and hex byte reproduction verified.

Scope intentionally accepts only single-member CM=8 FLG=0 gzip, optional header flags/concatenation refused. Dynamic HDIST <=30 matches the selected zlib oracle rather than allowing two unused reserved distance slots. No wall-clock deadline or protection against arbitrary blocked stdin/stdout; failed output writes can leave partial output after successful verification. CRC is integrity checking, not authenticity. Existing R23-E signed admission and independent consumption preserve identity; R23-F still controls staging. No file extraction, catalog or TAR structural validation in this native decoder.

## Verification

| Test | Result |
|---|---:|
| Independent bounded zlib differential suite 1 | 2,907 (457 accepted, 2,450 rejected) |
| Independent bounded zlib differential suite 2 | 2,907 (457 accepted, 2,450 rejected) |
| Exhaustive small-member byte substitutions | 20,992 |
| Live guard, incremental stream and output-confinement assertions | 16 |
| Actual signed-admission/decoder integration | 11 |
| Frozen KD parity/consumer regression | 1,230 |
| Total assertions and cases | 28,063 |

Valid fixtures cover stored/fixed/dynamic and mixed multi-block streams, empty/singleton distance trees, long overlapping copies, compressed/expanded exact cap and cap+1, varied data/lengths and strategies. Malformed fixtures cover truncated input, reserved block/literal/distance, malformed Huffman tree, repeat before previous/overrun, absent EOB, bad backreference, header/trailer/scratch bytes, concatenated and surplus payload, seeded archive mutations. Exhaustive substitutions across three small members test byte-for-byte output or exit 1 with no stdout. Live maps confirm exact guard/output region; incremental stdin test confirms no prior stdout before EOF and validated final output. Actual signed E admission of release record feeds independent consumer's exact archive into the native decoder, checks frozen F archive contents against catalog, and rejects six mutated records. This is external test glue, not new runtime integration.

An initial harness expected compressed cap using one extra stored-block header; the test arithmetic was corrected before passing. A pre-final decoder passed 2,905 cases, then added guard mappings and a deliberate HDIST<=30 policy with explicit reserved-count negatives; both final repeats passed. No failed final case.

[Run 1](../r23ke/run/cases-1.csv) · [Run 2](../r23ke/run/cases-2.csv) · [Exhaustive aggregate](../r23ke/run/edge-summary.csv) · [Losslessly compressed raw assertions](../r23ke/run/edge.csv.gz) (uncompressed SHA-256 e1d0305be8219922cc554691fb3d04ebf45735e6845d0171c4d19ae82a4ff675) · [Admission](../r23ke/run/admission.txt) · [KD regression](../r23ke/run/kd-regression.csv)

## Matched resource evidence

Two repeats, 20 matched groups per scenario per repeat, 360 fresh-process executions (native / equivalent bounded Python/zlib oracle / installed GNU gzip 1.13). Same checked valid outputs, setup excluded, stdin/stdout temporary file I/O included, rotating order. GNU gzip is a valid-input comparison only, not semantically equivalent to strict caps or output-before-validation policy.

| Scenario | Native wall ms (1 / 2) | Python oracle (1 / 2) | GNU gzip (1 / 2) |
|---|---:|---:|---:|
| Frozen 41,012 B archive | 2.154 / 2.041 | 14.537 / 13.678 | 2.222 / 2.168 |
| 4 MiB repeated output | 19.977 / 19.437 | 23.933 / 24.664 | 19.487 / 18.798 |
| 3 MiB stored | 11.005 / 10.750 | 26.282 / 19.671 | 17.228 / 16.268 |

Python includes interpreter startup. GNU gzip slightly faster on repeated workload; no universal speed claim. Declared native executable 3,533 B vs installed gzip executable 102,200 B (executable only, not dependencies). In ten live blocked-input groups (30 samples), median manager RSS/PSS native 16/16 KiB, oracle 6,148/4,250 KiB, gzip 600/185 KiB. No claim of peak/loaded working-set reduction: wait4 maxRSS reflects inherited Python launcher high-water, and native output mapping is populated lazily. CPU and wait4 raw results retained. No AI token/time claim.

[Raw timing](../r23ke/run/benchmark.csv) · [Live memory](../r23ke/run/live-memory.csv) · [Summary](../r23ke/run/benchmark-summary.txt)

Environment Debian 13 Linux 6.18.64 x86-64, external Python 3.12.16 and zlib runtime 1.4, GNU gzip 1.13. No physical Ubuntu/power-loss, hostile namespace or production acceptance. Staging and native lifecycle unchanged.

## Next
R23-K-F: isolated native canonical USTAR reader/validator against the decoded frozen authenticated archive and pinned SDK catalog. Reject traversal/unsafe names, type or metadata mismatch, duplicates, missing entries, malformed sizes/checksums/padding/end markers, payload hash mismatch, bounds violations. No filesystem extraction until verified; preserve R23-F staging externally.
