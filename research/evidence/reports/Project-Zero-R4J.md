# Project Zero — R4-J: Example-driven standalone binary synthesis

**Date:** 2026-12-22 • **Status:** bounded prototype verified; unrestricted general-purpose neural generation not achieved.

## Research question
Can a generator infer a previously unprovided algorithm from examples and produce a complete executable directly, without retrieving a target or compiling generated source?

## Experimental design
- Generic 18-production grammar of unsigned 32-bit operations frozen before target definitions; no training corpus, target labels, target executable, named algorithm or target code at inference. The model is an enumerative, example-conditioned symbolic synthesizer, not a trained neural model.
- Each arm receives exactly the same 20 input/output triples per task (8 edges and 12 seeded random pairs), with a five-node search budget. Candidate signatures are deduplicated and exact example matches stop search. An independent seed provides 128 additional random cases plus eight edge cases; eight truncated-input checks add up to 144 per runnable artifact.
- Both arms share the search grammar and semantics, so search cost is intentionally comparable. Native productions are literal x86-64 instruction packets; the complete output includes a generic Linux I/O envelope and ELF header. There is no compiler, assembler, external runtime, or application-specific prebuilt binary in this arm. The I/O envelope **is fixed code embedded in every app**; it is not learned or searched.
- The native output stream extends frozen PZIA1 with 18 literal machine-instruction packet IDs. ELF metadata and generic I/O bytes are tokenized with PZIA1, and selected packet IDs are emitted directly. C output uses o200k_base. These are actual emitted serialization IDs, not LLM API or neural-softmax token counts. Vocabulary sizes and token semantics differ; savings are not proof of inference-cost savings.
- Each task has 30 fresh, counterbalanced pairs (420 attempts, 360 successful, 60 budget failures). Search plus token emission defines generation time; decoding and C compilation are separately logged. No attempt is repaired. The app is a standalone CLI accepting an 8-byte little-endian pair of unsigned 32-bit integers, returning a 4-byte little-endian result. No desktop UI. The successful C baseline uses GCC -O2 -s and libc stdio. Native uses Linux syscalls only. Different I/O library strategies affect executable size.
- The first 30-pair run was superseded by a clean rerun after an overlapping primitive test; only the second run is the headline dataset. Timings reflect this host, not accelerator or provider latency.

## Results
| Task | C tokens | Native IDs | C median ms | Native median ms | C bytes | ELF bytes | Tests C / native |
|---|---:|---:|---:|---:|---:|---:|---|
| gray_encode | 71 | 70 | 8.686 | 8.538 | 14480 | 230 | 144/144 · 144/144 |
| isolate_lowest_set_bit | 70 | 70 | 10.539 | 10.780 | 14480 | 230 | 144/144 · 144/144 |
| clear_lowest_set_bit | 71 | 71 | 75.994 | 76.639 | 14480 | 234 | 144/144 · 144/144 |
| bitwise_difference | 70 | 70 | 8.250 | 8.989 | 14480 | 230 | 144/144 · 144/144 |
| wrapped_half_sum | 70 | 70 | 6.920 | 7.658 | 14480 | 230 | 144/144 · 144/144 |
| mask_mismatching_high_bytes | 71 | 70 | 11.090 | 12.180 | 14480 | 231 | 144/144 · 144/144 |
| integer_remainder_7 | — | — | 169.943 | 158.215 | — | — | No program / no program |

| Aggregate (six successes, equally weighted) | C | Native |
|---|---:|---:|
| Output tokens/IDs across distinct apps | 423 | 421 |
| Pooled median generation time (180 runs per arm) | 9.8575 ms | 10.2877 ms |
| Pooled mean generation time | 23.4157 ms | 22.5310 ms |
| Sum of executable sizes | 86,880 B | 1,385 B |
| Independent runtime checks | 864/864 | 864/864 |
| Task coverage, including failure | 6/7 | 6/7 |

Native serialization uses 0.47% fewer IDs; its pooled median generation time is 4.36% higher, although its pooled mean is lower (timing skew). Native was faster in 73 of 180 successful pairs. Its executable files are 98.41% smaller than this conventional C baseline. No comparison to a freestanding hand-optimized C executable was performed. A separate compilation observation per C application is recorded, not part of the paired generation-time statistic. No successful executable is produced for the remainder-by-seven task under the fixed budget.

## What was independently verified
All 12 complete executable outputs pass 144 cases each (1,728 combined); additionally, 18 primitive packets each pass eight randomized native execution cases, a fragmented stdin read succeeds, and inconsistent examples are rejected. Every recorded successful ID stream reconstructs the exact stored output. ELF program headers indicate a single load segment and no interpreter or shared library requirement. The generated C expressions reveal valid modular-arithmetic identities for the six targets, including clear-lowest-bit using x & ~(-x). Tests are finite, not a formal correctness certificate.

## Limitations and interpretation
Algorithm names and reference expressions never enter inference, but example-driven search is bounded to a hand-designed operation vocabulary. All six successes are straight-line expressions of four or five grammar nodes; no general control flow, arbitrary memory, complex data structures, GUI, or natural-language understanding is implemented. The model has no learned weights and the I/O envelope is fixed, so this is evidence for direct machine-token program induction, not a demonstration of a trained general-purpose binary LLM or fully learned ELF generation. The token comparison measures emitted representations and cannot establish neural inference efficiency. The failed remainder task is included rather than discarded as an unsupported case. The full Project Zero success criterion remains open.

## Reproduce
From this directory on Linux x86-64, use Python 3.12+, GCC and tiktoken 0.14.0:
```sh
python -m pip install -r requirements.txt
sha256sum -c freeze.sha256
sha256sum -c task-freeze.sha256
python test_model.py
python verify.py
python benchmark.py --pairs 30 --output rerun
```
Use `python generate.py native examples.json result` to synthesize another app from a JSON array of [x,y,result] triples. Unsupported examples return exit 2 without writing an executable. Run research binaries only in an isolated Linux test environment. Review bytes and replay verification before executing. Software: Apache-2.0, with original research documentation under the project's CC BY 4.0 convention.
