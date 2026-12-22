# R4-A · Offline token comparison

How many tokens does it take to represent the existing PZ-002 calculator? We counted the [editable hex](../../pz002/calculator.hex), three encodings of the [executable](../../pz002/calculator), and the [C implementation](../pz002-size/calculator.c) with its [runtime declarations](../pz002-size/runtime.h). The inputs are frozen at [fe405bd](https://github.com/Anuppaul/Project-Zero/tree/fe405bdeb737113a0fa2f20ccffd93c221027bfc). The [CSV](results.csv) includes input sizes, SHA-256 hashes, counts and differences.

## Results · 22 December 2026

| Representation | Bytes | o200k_base | cl100k_base |
| --- | ---: | ---: | ---: |
| calculator.c | 5,289 | 1,604 | 1,592 |
| runtime.h | 1,457 | 345 | 337 |
| **C total** | **6,746** | **1,949** | **1,929** |
| **PZ-002 editable hex** | **9,189** | **4,711** | **4,705** |
| Flat lowercase hex | 12,288 | 5,051 | 5,045 |
| Base64 | 8,192 | 3,389 | 3,544 |
| ASCII bits | 49,152 | 16,384 | 16,384 |

With o200k_base, editable hex took 2,762 more tokens than the C total (+141.71%). Base64 used the fewest tokens of the four binary representations and still exceeded C by 1,440 tokens (+73.88%). With cl100k_base, the corresponding increases were 143.91% and 83.72%. The [executable size comparison](../../experiments/PZ-002.md#executable-size-comparison) measures a different quantity.

## Reproduce

Use Python 3.12. From the repository root, install the tokenizer and prepare both public vocabularies once on a connected machine. No API key, inference service or model weights are needed.

```bash
python3 -m venv /tmp/pz-r4a
source /tmp/pz-r4a/bin/activate
export TIKTOKEN_CACHE_DIR="$HOME/.cache/project-zero/r4a"
python -m pip install -r benchmarks/r4a/requirements.txt
python benchmarks/r4a/count.py --prepare
```

The remaining commands work disconnected. Keep the same virtual environment and cache path. To run on an isolated host, transfer the prepared cache and install the pinned package and its dependencies from local wheels.

```bash
sha256sum -c SHA256SUMS
python benchmarks/r4a/count.py --check
python tests/r4a.py -v
python benchmarks/r4a/count.py > /tmp/pz002-tokens.csv
```

The default command writes CSV to stdout. `--check` fails if counts, bytes or hashes change. Only `--prepare` permits vocabulary downloads. The pinned tiktoken loader checks the cached data against its built-in SHA-256 values. The [tests](../../tests/r4a.py) exercise the counter with network connections blocked and check that a missing cache fails closed.

## Counting rules

- Use tiktoken 0.14.0 and `encode_ordinary` on UTF-8 text, with no chat framing, code fences, BOS or EOS. Preserve comments, whitespace and final newlines. Check that decoding each token sequence restores its bytes.
- Encode each C file independently and sum the two counts without separators. The aggregate has no separate file hash. The source-only row also covers the case where declarations are already available.
- Count the checked-in offset-addressed hex verbatim. Verify that the [literal decoder](../../verification/decode.py) reconstructs the ELF, including zero-filled gaps. Count the duplicate repository copy only once.
- Derive each alternative from all 6,144 ELF bytes, including metadata and padding. Use two lowercase hex characters per byte, standard Base64, or eight ASCII digits per byte (most significant first). Add no separators or newlines. Treat these as alternatives, never as cumulative costs.
- Compute the percentage as `100 × (representation tokens − C total) / C total`. A positive value means more tokens than C. Exclude shared libraries, compiler, byte decoder, tests and benchmark infrastructure on both sides.

The figures measure stored text under two encodings. They cannot recover historical model usage, prompts, reasoning, retries, tools, elapsed time or cost. The original binary work reused existing material. A future paired study must log generation from the start. R4-A supplies zero observations to the hosted R4 trials.
