# R23-K-F — native canonical USTAR reader/validator

**Lab verified** against parent `7a4a0dc645b8031b0cc7ad07ae1a0d49c62ac5a2` (R23-K-E). [Artifact and reproduction](../r23kf/) · [ABI](../r23kf/ABI.md) · [Plan](../r23kf/PLAN.md).

## Hypothesis and selected design

A profile-specialized native read-only validator can replace reliance on a general TAR parser for the isolated decoded-archive gate while keeping the signed release/staging boundary unchanged. It is not a general USTAR reader. The frozen catalog is pinned at layout time (10116 B, SHA-256 `313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f`). Offline Python derives each of 31 sorted exact canonical headers and expected length, rounded length and payload hash. Native code reads a bounded complete decoded archive (194560 B exactly, one extra byte detection), compares all 512 header bytes, hashes payloads using the preexisting exact 965-byte SDK raw SHA-256 function, checks zero payload padding and all final zero record bytes (4608 B, includes two end markers). No untrusted numeric field is used to calculate memory spans. Exact names/order deny duplicates, aliases, traversal, links and extension headers. Every payload digest includes the catalog itself. Only after full validation and EOF does stdout emit the fixed TSV index with 31 entries (payload byte offsets, sizes and modes), useful to later staging code. No file writes.

```
R23-E signed admission -> sealed artifacts -> R23-K-E gzip decoding
                                            |
                                            v
        decoded TAR -> exact canonical headers -> SHA-256 + padding/end
                                            |
                                            v
                                     verified TSV index
```

R23-F remains authoritative for extraction/staging and independently verifies canonical compressed encoding; this reader alone does not authenticate the signature or the compressed representation. Callers must use the same immutable archive bytes for any later index use.

## Executable and provenance

| Metric | Measured / contract |
|---|---:|
| Static ELF | 12,099 B |
| Pinned existing SHA-256 code | 965 B |
| Exact catalog-derived table | 9,455 B (31 × 305) |
| Dynamic shared libraries | 0 |
| Input mapping | 196,608 B RW + 4,096 B PROT_NONE |
| Accepted archive | 194,560 B |
| Catalog entries | 31 |
| Index SHA-256 | `7c8764e7e81a32db5b50f307e78013e2b853a702e40d58dbb3d1d8d0c67bb06f` |
| ELF SHA-256 | `bc297da865bae92bbe766f8331ed294e69354df4bc1f62e95a9bc0cd6845ed5c` |

The new runtime is literal machine bytes with rel32 fixups, ELF layout and constant packing only. SHA code is copied from the frozen SDK after checking its pinned digest `e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000`. No compiler, assembler, external runtime interpreter or file dependencies. Rebuild byte-identical; hex and hash manifest checked. RX ELF plus non-executable stack and anonymous data mapping. Independent Python oracle uses tarfile parsing, SHA-256, canonical reconstruction, exact bytes and same index output; it does not import native layout/table. It is an external test baseline, not a runtime component.

## Verification

| Suite | Passed |
|---|---:|
| Differential seed 2306 | 1,576 (2 accepted, 1,574 rejected) |
| Differential seed 2307 | 1,576 (2 accepted, 1,574 rejected) |
| One bit flipped at every header byte | 15,872 |
| One bit flipped at sampled payload offsets (512-byte steps) | 340 |
| One bit flipped at every payload padding byte | 9,001 |
| One bit flipped at every final marker/padding byte | 4,608 |
| Live guard, streaming, I/O and no namespace writes | 55 |
| Real signed E admission, KE decoding, R23-F independent catalog verification and index checks | 44 |
| Frozen KE decoder regression | 2,907 |
| **Total primary assertions/cases** | **35,979** |

Differential tests cover recalculated checksums on mutated metadata, alternate type/magic/size encodings, traversal, reordered/duplicate/omitted entries, malformed padding/end, truncation and overflow, and seeded multi-byte mutations. Same stdout/refusal parity against independent oracle, no partial index on invalid input. Real signed-admission tests refuse tampered envelopes; valid gzip integrity alone does not accept a modified TAR payload. Live mapping and no stdout before EOF observed. These are finite tests (not proof against all flaws); exhaustive scope is single selected bit per covered byte, not all 256 values or all bit flips. Payload samples and seeded mutations are not exhaustive. Preliminary integration harness import-name collision with another test module was corrected by renaming the independent oracle; native executable unchanged. The primary suites were also supplemented with a clean reproducible verify-script rerun (not double-counted).

Evidence: [seed 2306](../r23kf/run/cases-1.csv), [seed 2307](../r23kf/run/cases-2.csv), [edge compressed CSV](../r23kf/run/edge.csv.gz), [edge summary](../r23kf/run/edge.txt), [stream](../r23kf/run/stream.csv), [admission](../r23kf/run/admission.txt), [index](../r23kf/run/index.tsv), [KE regression](../r23kf/run/ke-regression.csv), [rebuild/verify](../r23kf/run/verify.txt).

## Paired fresh process benchmark

Debian 13 x86-64 lab, not physical Ubuntu 26.04 acceptance. Two repeats × three scenarios × 30 pairs × two implementations = 360 timed launches. Input files pre-opened, output captured and checked byte-for-byte, implementation order alternated, wall and wait4 CPU recorded. Compared a fresh native process with a fresh Python interpreter + strict equivalent-policy oracle (not optimized C/libarchive; includes interpreter startup). Initial benchmark overlapped the mutation run; discarded and reran after test jobs finished.

| Scenario | Native wall medians (ms) | Python oracle wall medians (ms) | Native CPU medians (ms) | Oracle CPU medians (ms) |
|---|---:|---:|---:|---:|
| Valid frozen | 1.254 / 1.224 | 35.247 / 33.403 | 1.110 / 1.096 | 34.882 / 33.158 |
| Early bad header | 0.449 / 0.543 | 34.284 / 32.755 | 0.301 / 0.370 | 34.115 / 32.523 |
| Late bad payload | 1.273 / 1.434 | 33.376 / 34.996 | 1.130 / 1.232 | 33.242 / 34.832 |

Blocked-input process smaps_rollup RSS/PSS medians of ten observations per implementation: native 24/24 KiB, oracle 11,236/8,504 KiB. This is idle-before-input memory, not peak or memory during hashing. wait4 maxRSS recorded but parent launch high-water effects prevent attributing the similar ~15 MiB values to the native working set. No general performance claim.

[Raw timing rows](../r23kf/run/benchmark.csv) · [Summary](../r23kf/run/benchmark-summary.txt) · [Live memory](../r23kf/run/live-memory.csv).

## Next step

R23-K-G: design and verify native read-only admission-to-index orchestration on a bounded immutable archive snapshot, combining existing admission and validation gates without writing a stage; establish safe authority transfer and preserve independent R23-F staging before any extraction milestone. Still no arbitrary-I/O deadline, generic profile negotiation, physical durability, or production acceptance. 
