# Project Zero · R4-F
## How a shared runtime changes C and native PZN1 generation

**On 15 held-out byte-stream utilities, optimized PZN1 needed 140 payload tokens and optimized C needed 204.** That is 31.37% fewer tokens. Including one stop decision per filter, the saving falls to 27.47%. Median generation time was 25.91% lower and the mean was 11.53% lower. Both passed every input check.

### Comparison under the same model

| Profile | C tokens | PZN1 IDs | C median ms | PZN1 median ms | PZN1 faster pairs | C / PZN1 checks |
|---|---:|---:|---:|---:|---:|---|
| Full program | 998 | 1,390 | 1.3992 | 2.0656 | 129/450 | 480/480 each |
| Shared runtime | 373 | 164 | 0.4527 | 0.2010 | 397/450 | 480/480 each |
| Shared and compact | 204 | 140 | 0.2438 | 0.1806 | 314/450 | 480/480 each |

The full baseline was rerun with the R4-F checkpoint. Payload counts cover one generation of each of the 15 applications. Times are pooled across 450 runs per arm per profile. Each profile uses the same ordered operation lists. The compact comparison is primary because both sides also receive filter optimizations. PZN1 had lower token counts for 13 applications and tied on two. It had lower median generation time for 13. C was faster on initials and numeric-byte-sum.

### What the model had to generate

| Compact profile | C | PZN1 |
|---|---:|---:|
| Payload for one set of 15 | 204 | 140 |
| Stop decisions | 29 | 29 |
| Total model steps | 233 | 169 |
| Payload across all 450 generations | 6,120 | 4,200 |
| Mean generation time, ms | 0.4151 | 0.3673 |
| Median decoding and wrapping, ms | 0.0154 | 0.0091 |
| Median file preparation after wrapping, ms | 166.7991 | 0.0654 |
| Correct programs | 15/15 | 15/15 |

Generation timing covers planning and recurrent inference through the last stop. Preparation includes source writing and GCC -O2 for C, or writing ELF bytes and setting executable permissions for PZN1. Preparation was measured once per application. It is excluded from generation timing. Model loading, training and test execution are also excluded. These are local CPU measurements of a small model, not hosted LLM latency or billing.

The runtime is shared across applications in each format. The same contract supplies startup, input loop, output action, EOF and termination. C uses a source wrapper and standard library functions. The binary wrapper uses a fixed ELF header, Linux syscalls and padding. It reserves 96 bytes for filters and produces a 392-byte executable. There is no external runtime process. The runtime receives the output mode and generated filter bytes only. It never receives filter names. It contains no library of prebuilt application filters.

The ordered filter list and terminal mode (emit, count or sum) are supplied as input metadata. On both shared profiles the model generates only the filters. The terminal mode is selected outside the model. For example, digits followed by count and digits followed by sum yield the same payload. Their runtime tails differ. This deliberately moves work outside generation. It is why the result cannot be read as a full-program token saving.

The shared profile strips padding from the original filter instructions. The compact variant also uses standard C character tests and transformations, shorter equality checks, and compact formatting. Binary equality checks use immediate byte comparisons. C runs in the default C locale. The application still has the same per-byte semantics. PZN1 uses unbuffered syscalls while C uses buffered stdio. Application throughput was not compared.

### Compact results by application

| Application | C tokens | PZN1 IDs | C median ms | PZN1 median ms | PZN1 faster / 30 |
|---|---:|---:|---:|---:|---:|
| slug | 21 | 11 | 0.3341 | 0.2026 | 24 |
| public-log | 21 | 14 | 0.3362 | 0.2484 | 24 |
| initials | 13 | 11 | 0.1930 | 0.2081 | 16 |
| compact-id | 19 | 13 | 0.3167 | 0.2462 | 23 |
| hide-letters | 14 | 10 | 0.2358 | 0.1506 | 22 |
| clean-text | 21 | 14 | 0.4779 | 0.2674 | 22 |
| digit-count | 7 | 6 | 0.1020 | 0.0991 | 20 |
| letter-count | 8 | 8 | 0.1295 | 0.1172 | 18 |
| non-space-bytes | 15 | 7 | 0.2126 | 0.1391 | 23 |
| printable-count | 8 | 6 | 0.1279 | 0.1046 | 20 |
| numeric-byte-sum | 7 | 6 | 0.1002 | 0.1178 | 14 |
| casefold-letter-sum | 13 | 13 | 0.2157 | 0.1881 | 18 |
| unix-byte-sum | 7 | 4 | 0.1042 | 0.0702 | 26 |
| compact-sum | 22 | 11 | 0.3199 | 0.2001 | 23 |
| capitals-sum | 8 | 6 | 0.1126 | 0.0945 | 21 |

### Scope and validation

The split is unchanged from R4-E. Twenty training utilities contain at most one filter. Nine held-out tasks combine filters in unseen sequences and six combine familiar filters with new output actions. Every primitive was known. A single 256-dimensional recurrent model, conditioned on profile, format and operation, was trained on 112 unique stage labels. The driver resets its state for each requested stage. This tests composition of learned routines under explicit instructions. It does not establish independent planning, generation of new algorithms, or results for GUI applications.

PZN1 Copy IDs map directly to model tokens. C uses o200k_base. The stage-stop counts include padding stages for the full profile. Encoding the concatenated compact payloads after the fact yields 192 C and 133 PZN1 tokens. The reported counts use the actual predictions before such repacking.

The isolated run contained the checkpoint, model, fixed runtime, codec, benchmark and test operation lists. The PZN1 encoder was blocked during measurement. After warm-up, 30 blocks per application included all six conditions, with balanced order within each application. A seeded shuffle produced 1,350 paired comparisons and 2,700 timed generations. They are repeated deterministic inferences from a single model. Sub-millisecond timing can vary with scheduling and host load.

Every timed output hash matched the corresponding evaluated artifact. A separate execution gate required byte equality with the reviewed construction before launching any program. The 90 distinct application/profile/format cases each ran against 32 inputs, including empty input, binary bytes, control characters, long repetitions and seeded random data. An independent Python oracle checked stdout, stderr and exit status. All 2,880 checks passed. This is bounded functional evidence.

### Reproduction on Linux x86-64

Use Python 3.12, the dependencies in requirements.txt and GCC. The recorded run used GCC 14.2. Cache the tiktoken o200k_base vocabulary for offline C tests. In the unpacked directory, generate a direct binary and verify it before running.

```sh
sha256sum -c SHA256SUMS
python3 model.py compact pzn1 my-slug lower untab dash emit
cmp my-slug apps/compact/slug.pzn1.elf
chmod +x my-slug
printf 'Hello INDIA\t42\n' | ./my-slug
python3 model.py compact c my-slug.c lower untab dash emit
gcc -std=c17 -O2 my-slug.c -o my-slug-c
printf 'Hello INDIA\t42\n' | ./my-slug-c
python3 verify.py -v
sh replay.sh fresh-run
```

Both programs print hello-india-42. Choose new output names for each replay. The ZIP includes the model weights, training labels, source wrappers, generated source and ELF files, model ID lists, raw payloads, trials, builds and per-case hashes. See evidence/summary.json and evidence/apps.csv for the measured aggregates.
