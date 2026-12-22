# Project Zero · R4-H
## Full standalone ELF generation with an instruction-aware tokenizer

22 December 2026 · Linux x86-64 · PZ-002 calculator

**The complete, byte-identical 5,888-byte calculator was generated in 1,135 native model tokens.** That is 17.87% fewer payload tokens than the original complete C source, 7.87% fewer than lexically compacted C, and 1.30% fewer than PZN1 Copy. This is a reproduction experiment on a trained target. It is not evidence of independently synthesizing an application from an unseen specification.

### Actual generation measurements

| Format | Payload tokens | Steps incl. EOS | Median ms | Mean ms | 25th–75th percentile ms |
|---|---:|---:|---:|---:|---:|
| Full C | 1,382 | 1,383 | 141.720 | 154.960 | 105.075–169.912 |
| Compact C | 1,232 | 1,233 | 106.673 | 115.310 | 84.893–137.312 |
| PZN1 Copy | 1,150 | 1,151 | 92.413 | 117.624 | 80.690–122.591 |
| Instruction-aware PZN1 | 1,135 | 1,136 | 100.892 | 109.699 | 83.560–117.800 |

Median generation was 28.81% lower than full C and 5.42% lower than compact C. Against PZN1 Copy the median was 9.18% higher, although the mean was 6.74% lower. Instruction-aware PZN1 won 26/30 comparisons against original C, 19/30 against compact C and 15/30 against Copy. The small advantage over compact C has timing variability. We do not claim a statistically established improvement over Copy.

| End-stage measure | Full C | Compact C | Copy | Instruction-aware |
|---|---:|---:|---:|---:|
| Median decode ms | 0.385 | 0.490 | 0.995 | 0.861 |
| Median compile/link or file write ms | 2,575.474 | 2,227.407 | 0.149 | 0.074 |
| Executable bytes | 22,224 | 22,232 | 5,888 | 5,888 |
| Keypad checks | 430/430 | 430/430 | 430/430 | 430/430 |
| GTK callback harness | Pass | Pass | Pass | Pass |

Preparation samples (six per arm) were taken while functional testing was in progress and should not be interpreted as isolated compiler throughput. Generation was measured earlier in a separate isolated run. Full C and compact C require a compiler and linker. Both PZN1 variants require only byte decoding and file writing.

### What the executable contains

The complete R4-B calculator is the reference target. It includes ELF headers, dynamic loader records, the native GTK window and keypad construction, callback code, error handling, calculator state, arithmetic machine instructions and data. The inference loop emitted the whole sequence, starting from a single format signal and ending at EOS. All 5,888 bytes are reconstructed from the emitted IDs by a deterministic decoder.

There is no Python application runtime, interpreter for application logic, shared calculator module or compiler in the PZN1 path. The executable uses the Linux dynamic loader, GTK 3 and glibc supplied by the host. The generated binary is SHA-256 a23b5415c2fc07e38b7eeb9596cc47324b5b54294efd41bd324a3b25666dc6fc, identical to the reference R4-B artifact. The C variants are the same full source and a whitespace-compacted version. The latter retains the preprocessor directives and C lexical token boundaries for this fixture.

### Instruction-aware tokenizer

PZIA1 extends the existing 197,120-ID PZN1 Copy vocabulary by 3,104 literal byte expansions. The dictionary was frozen before the model training data was prepared. It consists of 2,048 whole instruction patterns, 1,024 adjacent instruction sequences and 32 generic floating-point constant encodings. Training corpus hashes identify the ten unrelated coreutils executables used by vocab.py. The vocabulary builder uses objdump to inspect those existing binaries. It does not assemble instructions, resolve symbols, or compile the target. Source corpus executables are not distributed.

The exact-byte dynamic program minimizes ID count across single bytes, pairs, zero runs, earlier-byte copies and dictionary patterns. Instruction candidates are derived from disassembled boundaries in the corpus. Matching in the target can occur at any byte offset, including data. The tokenizer does not infer target code boundaries or perform semantic rewriting. All dictionary expansions preserve bytes. The original Copy IDs remain unchanged. The full native vocabulary has 200,224 entries.

| Token category | Count | Reconstructed bytes |
|---|---:|---:|
| Single bytes | 13 | 13 |
| Byte pairs | 790 | 1,580 |
| Zero runs | 66 | 2,036 |
| Copy references | 235 | 2,142 |
| Instruction dictionary | 31 | 117 |
| Total | 1,135 | 5,888 |

No sequence or constant dictionary entry was selected for this target. They remain available and covered by decoding tests. The selected instructions yielded only a modest improvement over Copy. The packed PZIA file is 2,635 B, including the format header and dictionary and payload hashes. Its shared dictionary JSON is 300,313 B and is not included in that size. The decoder requires the matching dictionary during materialization. Running the resulting ELF requires neither dictionary nor decoder.

### Additional compression checks

| Prior executable | PZN1 Copy IDs | Instruction-aware IDs |
|---|---:|---:|
| Original PZ-001 | 570 | 554 |
| Original PZ-002 | 1,248 | 1,231 |
| R4-B calculator | 1,150 | 1,135 |

These additional rows are encoding measurements only. The first two were not model-generated in R4-H.

### Model and experimental scope

A shared 256-dimensional recurrent reservoir with a trained linear readout reproduced all four complete targets. It was trained on the target C files and two lossless representations of the target ELF. C uses o200k_base text IDs offset above the native vocabulary. Inactive classes are masked in the sparse model head. The trained head has 1,458 active classes and 373,248 output weights. Each native ID or text ID is emitted in one recurrent step. Full-vocabulary generalization and natural-language program synthesis were not tested.

Preprocessing took 1.09 seconds and fitting, verification and saving took 2.39 seconds in the recorded run. These costs, model loading, rendering and compilation are excluded from generation times. The model's known-program recall is a limitation of the experiment. It does not measure ChatGPT inference or billing.

The timing directory contained only the trained weights, model, codec, dictionary and benchmark script. No target files, training labels or compiled reference were available to inference. Both encoders were blocked. Each arm had one warm-up and 30 timed generations. Orders were randomized with reversed partners so each pair of formats was equally likely to precede the other. All 120 results matched the evaluated reference hashes. Generation included the EOS step. Decoding and writing were timed separately. Subsequent validation checked exact output bytes, every dictionary expansion, malformed IDs, output limits, corrupted envelopes, recurrent step counts and the paired schedule.

### Functional verification and GUI

The same full calculator keypad regression suite is used for all four arms. The GTK test double dispatches application callbacks and checks all button labels, arithmetic, pending expression, error recovery and keyboard input. This environment blocks the Unix sockets needed for a desktop display server. Live GTK rendering was not rerun. The earlier owner test of the original PZ-002 applies to that earlier version. R4-H reproduces the separate R4-B calculator byte for byte.

### Run on Ubuntu x86-64

Extract the ZIP. With GTK 3 and the standard Linux x86-64 dynamic loader available, the generated executable runs without Python or GCC.

```sh
sha256sum -c SHA256SUMS --quiet
chmod +x outputs/aware
./outputs/aware '25+15='
./outputs/aware
```

For generation again, install Python 3.12 and the packages in requirements.txt. Use a new output path. The full model generation command is:

```sh
python3 model.py aware calculator
cmp calculator outputs/aware
./calculator '25+15='
```

The packed ID format can be decoded without the model using python3 aware.py decode outputs/calculator.pzia decoded-calculator. The decoder alone reconstructs the exact same executable.

For all four arms install GTK 3 development headers, GCC and pkg-config and cache the tiktoken vocabulary. The benchmark uses system pkg-config by default and supports CFLAGS and LIBS for staged headers. Run sh replay.sh fresh-run using a new directory. It retrains the model, runs the isolated benchmark and checks the artifacts. Use python3 pz002_gui.py ./outputs/aware in a desktop environment with AT-SPI, pyatspi and xdotool for live GTK testing.

The package includes the original benchmark targets, both codecs, the frozen vocabulary and its builder, model weights, training scripts, raw timing CSV, generated ELF and C source, packed ID file and verification scripts.
