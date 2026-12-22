# Project Zero · R4-I
## Held-out complete standalone executable generation

22 December 2026 · Linux x86-64 · Small byte-stream command-line applications

**All 12 held-out program compositions worked in both formats.** The full application byte sequences were absent from training. Instruction-aware PZN1 used 26.83% more payload tokens and 16.62% more median generation time than compact C. This is evidence of generalization across combinations of known primitives within a small structured domain. It does not establish general-purpose unseen algorithm generation.

### Actual benchmark

| Measure | C | Instruction-aware PZN1 |
|---|---:|---:|
| Training applications | 24 | 24 |
| Held-out applications | 12 | 12 |
| Payload tokens per application | 41 | 52 |
| Payload tokens across one set of 12 | 492 | 624 |
| Model decisions incl. EOS across 12 | 504 | 636 |
| Payload tokens over 360 generations | 14,760 | 18,720 |
| Pooled median generation | 3.557 µs | 4.148 µs |
| Mean generation | 36.522 µs | 8.672 µs |
| Median sum of 12 generation intervals per repetition | 52.742 µs | 60.745 µs |
| Median decoding | 6.362 µs | 17.012 µs |
| Median file preparation (compile/link or byte write) | 191.152 ms | 0.127 ms |
| Executable size | 16,096–16,104 B | 196 B |
| Exact-reference matches | 360/360 | 360/360 |
| Functional cases | 3,264/3,264 | 3,264/3,264 |
| Fully correct applications | 12/12 | 12/12 |

The binary arm was faster in 43 of 360 pairs. C had a few very long elapsed-time observations, notably a 7,352 µs maximum versus 785 µs for the binary arm. Those observations explain the reversal in the mean. The median is the primary descriptive time statistic. Measurements in microseconds are sensitive to process scheduling and timer overhead. They are not LLM serving latency.

### Unseen applications

The structured specification consists of a selection rule and a byte transformation. Every application reads bytes from stdin, keeps those satisfying the rule, transforms them and writes raw bytes to stdout. All operations are modulo 256 where needed.

| Selection | Transformation | C tokens | PZN1 IDs | C median µs | PZN1 median µs | Tests per arm |
|---|---|---:|---:|---:|---:|---:|
| below_32 | xor_32 | 41 | 52 | 3.477 | 4.123 | 272/272 |
| below_32 | subtract_19 | 41 | 52 | 3.663 | 4.715 | 272/272 |
| above_96 | add_17 | 41 | 52 | 3.662 | 4.193 | 272/272 |
| above_96 | and_127 | 41 | 52 | 3.496 | 4.113 | 272/272 |
| not_32 | subtract_19 | 41 | 52 | 3.632 | 4.128 | 272/272 |
| not_32 | or_128 | 41 | 52 | 3.482 | 4.043 | 272/272 |
| only_65 | and_127 | 41 | 52 | 3.486 | 4.168 | 272/272 |
| only_65 | xor_85 | 41 | 52 | 3.532 | 4.068 | 272/272 |
| below_128 | xor_32 | 41 | 52 | 3.527 | 4.072 | 272/272 |
| below_128 | or_128 | 41 | 52 | 3.551 | 4.263 | 272/272 |
| above_47 | add_17 | 41 | 52 | 3.597 | 4.689 | 272/272 |
| above_47 | xor_85 | 41 | 52 | 3.537 | 3.997 | 272/272 |

### Model design and how it differs from a complete-program replay

The frozen split forms a six-by-six grid of selection and transformation rules. It holds out 12 combinations. Each known primitive occurs in multiple training examples. The 36 application specifications have distinct behavior signatures on all 256 possible input bytes taken together. Every generated held-out source and executable also has a distinct hash from all corresponding training artifacts and the other held-out artifacts.

The model is a small supervised, position-conditioned categorical decision-tree decoder, not a neural LLM. For each possible output position it learns a tree using only the two prompt features. The training objective is conditional entropy of token labels. A leaf predicts a single token ID by learned category frequencies. Both arms use the same algorithm. Output stops on a predicted EOS. It uses no target fragments, app names, application templates, compiler, assembler, or ELF wrapper at inference. The model was fitted on complete source and complete ELF token sequences. It learns common positions and positions dependent on one or both prompt factors. The output tree checkpoint is 1,835 bytes. All training sequences happen to have equal lengths within each arm. This makes the task substantially easier and limits generalization to the tested domain. The predictor is position-conditioned and does not feed previous outputs back into a recurrent network.

The binary training labels are hand-specified x86-64 instruction bytes with ELF headers, built only for the training specifications. Compact C labels implement the identical selection and transformation rules. The reference code can construct held-out expectations for validation after the model is frozen, but the timing environment lacks that code. No target code is fed to the model at inference. Training has no held-out pairs. The split and dictionary hashes were recorded before fitting.

### Complete executable, no application runtime

Every binary is 196 bytes. Each includes the ELF header, program header, entry point, machine instructions, input loop, selection, transform, output and termination via Linux syscalls. It has one RX load segment and no dynamic interpreter. It runs without Python, a compiler, external user-space libraries or a prebuilt application runtime. The decoder is needed only to materialize the token stream and has no application semantics.

The R4-H dictionary is unchanged. Native IDs are directly predicted, and all 196 bytes are recovered through the byte codec. Re-encoding the 12 complete files with PZN1 Copy yields 672 IDs versus 624 with the instruction-aware codec, a 7.14% reduction. The generated streams contain 60 instruction dictionary IDs. These savings do not offset compact C's advantage for the tiny programs. C's size includes the ordinary dynamically linked C startup and executable format. No size-optimized or static C build was attempted. Disk size excludes the host operating system in both cases. Application throughput was not measured.

### Measurement and validation

The isolated timing run copied only the model, weights, codec, dictionary, timing runner and structured test prompts. Both encoders were disabled. There was one warm-up per test and arm. Thirty shuffled runs per test alternated which arm ran first. This gives 360 pairs and 720 timed generations. The monotonic clock measured the complete model prediction loop through EOS. Decoding was recorded separately. Reference hash checks, file creation, C compilation and test execution were outside that timer. Preparation was measured once per distinct app and format.

All generated artifacts passed a strict reference equality gate before execution. A mismatch would have failed that application and prevented execution, even if the output might have been semantically equivalent. The gate did not substitute target code or repair the model output. The independent Python oracle checked exact stdout, zero exit status and empty stderr. The 272-input corpus includes each singleton byte, exhaustive ascending and descending byte streams, empty input, boundary cases and seeded random data. The 24 application/format cases ran 6,528 checks in total. Each matched its oracle. All measured hashes matched the tested artifacts. Both ELF and C assets are generated by the model and retained in apps/.

### Stronger novelty check

After the primary benchmark, two separate probes requested primitives absent from training. They required selecting bytes below 16 and XOR with 7. Neither C nor binary reproduced the expected reference on either probe. All four were rejected by an exact-byte comparison and were not executed. This is a reference-gate failure, not an executed functional test result. The CLI now explicitly rejects unknown primitives instead of silently emitting a fallback. The main timing loop was unchanged. See evidence/ood.json.

This is an important boundary for Project Zero. New combinations are possible without training on their full application artifacts. A new algorithm or primitive still needs a more general learning system. The small model does not accept natural-language prompts. The task is CLI-only. It does not establish unseen GUI synthesis.

### Reproduction on Ubuntu x86-64

Extract the ZIP and verify the checksums. The following supplied executable needs only the Linux x86-64 kernel. For the example, it keeps bytes greater than 96 and clears the high bit.

```sh
sha256sum -c SHA256SUMS --quiet
printf 'Az09abc\377\n' | ./apps/above_96-and_127.binary.run | od -An -tx1
```

Expected output is 7a 61 62 63 7f.

To generate that complete ELF again from the learned model, use Python 3 and a new output path.

```sh
python3 model.py binary above_96 and_127 my-app
cmp my-app apps/above_96-and_127.binary.run
printf 'Az09abc\377\n' | ./my-app | od -An -tx1
```

The generation command does not invoke a compiler. For C generation, install tiktoken and cache o200k_base. For full replay use the requirements.txt dependencies, GCC 14 or compatible compiler, and a new directory.

```sh
python3 check_split.py
python3 verify.py -v
sh replay.sh fresh-run
```

The ZIP includes the frozen data split, model training code and weights, native tokenizer, independent oracle, generated files, per-case input and output hashes, paired timings, out-of-domain probes and verification logs. Running scope_test.py intentionally probes the low-level model without the normal CLI guard. It never executes the resulting output.
