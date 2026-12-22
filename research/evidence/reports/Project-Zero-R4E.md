# Project Zero · R4-E | Unseen program compositions

**All 15 held-out utilities worked in both formats. C used fewer output tokens in every case.** Native PZN1 used 39.28% more payload tokens and had a 42.52% higher pooled median generation time. Direct output avoided compiling C. These conclusions concern small byte-stream utilities with a fixed Linux ELF layout.

## Results

| Metric | C | Native PZN1 Copy |
|---|---:|---:|
| Payload tokens for one instance of each program | 998 | 1,390 |
| Model steps including five stage stops per app | 1,073 | 1,465 |
| Actual payload across 450 generations per arm | 29,940 | 41,700 |
| Pooled median generation per application | 1.556 ms | 2.217 ms |
| Mean generation | 2.122 ms | 2.847 ms |
| Faster within paired trial | 324 | 126 |
| Lower median by application | 14 | 1 |
| Programs with all checks passing | 15/15 | 15/15 |
| Independent input checks | 480/480 | 480/480 |
| Executable size per program | 16,048–16,088 B | 392 B |
| Median preparation after rendering | 171.945 ms | 0.082 ms |

Preparation was sampled once per program. C includes writing source and running GCC 14.2 with -std=c17 -O2. PZN1 includes writing bytes and setting execute permissions. These timings exclude rendering. The direct executable uses Linux syscalls and processes one byte per read. C uses buffered standard I/O and dynamically linked libc. No application throughput or size-optimized C claim is made.

## Per-application results

Each row covers 30 paired generations. Time is the median in milliseconds. Every program passed 32 cases per arm. The operation list specifies the input to the model.

| Program | Operations | C tokens | PZN1 IDs | C ms | PZN1 ms |
|---|---|---:|---:|---:|---:|
| slug | lower untab dash emit | 77 | 88 | 1.887 | 2.149 |
| public-log | drop_cr mask_digits upper emit | 75 | 88 | 2.207 | 2.090 |
| initials | capitals lower emit | 63 | 83 | 1.427 | 2.136 |
| compact-id | drop_space drop_dash upper emit | 73 | 88 | 1.542 | 1.964 |
| hide-letters | upper mask_caps emit | 64 | 83 | 1.399 | 1.955 |
| clean-text | untab printable lower emit | 76 | 88 | 1.524 | 2.158 |
| digit-count | digits count | 55 | 94 | 1.557 | 2.317 |
| letter-count | letters count | 64 | 97 | 1.537 | 2.266 |
| non-space-bytes | untab drop_space count | 67 | 99 | 1.646 | 2.357 |
| printable-count | printable count | 55 | 94 | 1.257 | 2.171 |
| numeric-byte-sum | digits sum | 57 | 94 | 1.358 | 2.286 |
| casefold-letter-sum | letters lower sum | 79 | 102 | 2.080 | 2.552 |
| unix-byte-sum | drop_cr sum | 56 | 94 | 1.180 | 2.015 |
| compact-sum | untab drop_space drop_lf sum | 80 | 104 | 2.011 | 2.704 |
| capitals-sum | capitals sum | 57 | 94 | 1.099 | 1.973 |

## What was unseen

The split and protocol were hashed before model fitting. The 20 training programs each have zero or one filter. Nine tests combine two or three filters in previously unseen sequences. Six more combine a known filter with a new terminal action. Every stage was known. The model receives an ordered list of operations, without the application name. For example, public-log removes carriage returns, masks digits and converts lowercase ASCII to uppercase. It maps the line “user 123” to “USER ***”.

The trainer deduplicates supervised stages from the training applications. The shared recurrent network learns 44 format/operation labels with 178 active output classes. It uses a fixed 256-dimensional cyclic reservoir and a trained multiclass linear readout. There are 591 supervised decisions including stage stops. Each native ID consumes one prediction. The same model emits o200k_base text IDs for C. The driver chooses the order, resets state between stages, fills unused slots and concatenates predictions. Consequently this is compositional reuse of learned routines. It does not demonstrate discovery of new algorithms, interpretation of free-form instructions or autonomous program planning. The model rejects unknown operations.

The training labels are reviewed C and hand-written x86-64 fragments. During an early training-only smoke test, the binary had a wrong end-of-input address and file size. The shared header was corrected to 392 bytes with the exit routine at offset 0x128, then retrained before the held-out run. No held-out output was patched. All 35 tasks had distinct behavior signatures on the empty input and 256 singleton bytes. The final test outputs were also distinct from every training output in both formats.

## Measurement and validation

The isolated timing directory contained only the model, codec, weights, runner and held-out operation lists. PZN1 encoding was disabled at inference. Each arm had one warm-up per application. A seeded shuffle interleaved 450 pairs with equal first-position counts for each arm within each task. The clock covered planning and prediction through all five stage stops. Rendering, disk writes, compiler invocation and functional testing were outside that interval. These are repeated timings of deterministic generation using one trained model, not 450 independently learned programs.

All 900 generated artifacts matched the hashes of the corresponding tested C source or ELF. A post-generation gate required exact agreement with reviewed fragments before execution. The reference never replaced model output. Each distinct application was exercised with 16 fixed inputs including empty, non-ASCII, NUL, all byte values and long repetitions, plus 16 seeded random inputs. A separate Python oracle checked exact stdout, exit status and empty stderr. The corpus covers small successful byte streams. Error handling for broken pipes and very large inputs was not evaluated. Sum adds byte values, so digits sum on 2 and 3 yields 101.

## Why the small ELF cost more tokens

The prologue consumed 47 native IDs versus 28 C tokens. The count or sum routine cost 36 IDs versus 15 or 17 C tokens. These costs outweighed compact operations such as uppercase, which required seven IDs versus 13 text tokens. Each binary reserves three 32-byte filter slots. Re-encoding the complete files after generation lowered the total to 1,274 PZN1 IDs versus 998 C tokens. Those figures are a diagnostic only. The measured generation counts include all segmented payloads.

## Reproduction

Use Linux x86-64 with Python 3.12, the packages in requirements.txt and GCC for the C arm. Cache the o200k_base vocabulary for offline text runs. From the unpacked directory run the following commands. The example uses the trained weights and does not invoke a compiler.

```sh
sha256sum -c SHA256SUMS
python3 model.py pzn1 my-log drop_cr mask_digits upper emit
cmp my-log apps/public-log.pzn1.elf
chmod +x my-log
printf 'user 123\r\n' | ./my-log
python3 verify.py -v
sh replay.sh fresh-run
```

The replay destination must be new. See evidence/apps.csv for program metrics, evidence/trials.csv for raw timings, apps/checks.csv for per-input hashes and apps/ for source, executables and model IDs. Each line of test-results.txt lists program, arm, passed cases, total cases, render nanoseconds, preparation nanoseconds and executable bytes. The test and training lists, model weights, training logs and replay scripts are included.
