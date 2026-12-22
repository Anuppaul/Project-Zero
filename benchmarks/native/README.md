# PZN1 · Binary-native token benchmark

**The 6,144-byte calculator fits below 1,949 native IDs.** On 22 December 2026 the fixed byte vocabulary produced 1,761 IDs. Enabling backward references reduced the sequence to 1,248 IDs. Both restored the [original PZ-002](https://github.com/Anuppaul/Project-Zero/blob/a50be0f2a24d14d5250c8321b5e833001cef3d93/pz002/calculator) exactly. No calculator bytes, training corpus, program-specific dictionary or pretrained model are embedded in the codec.

## Comparable counts

We evaluate the same profiles on the executable and both C files. The source and header are encoded separately with no shared history. Each count includes only the token stream. The packed sizes include one 48-byte header per file, plus final byte alignment.

| Profile | Vocabulary | PZ-002 IDs | C source | C header | C total | PZ-002 packed bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| byte | 256 | 6,144 | 5,289 | 1,457 | 6,746 | 6,192 |
| pair | 65,792 | 3,072 | 2,645 | 729 | 3,374 | 6,576 |
| static | 66,048 | **1,761** | 2,645 | 729 | 3,374 | 3,791 |
| copy | 197,120 | **1,248** | 1,236 | 380 | 1,616 | 2,856 |

[Native results and hashes](results.csv) · [Base64 transport results](transport.csv) · [Original R4-A counts](../r4a/results.csv)

PZ-002 contains 3,301 zero bytes. The static profile covers the executable with 1,601 pairs and 160 zero runs. The copy profile uses 13 literals, 895 pairs, 64 zero runs and 276 backward references. Its 1,248 IDs are 22.77% fewer than the C total under the same profile. If the header is already available, the C source alone uses 1,236 IDs, 12 fewer than the ELF.

## What the target means

R4-A counted 4,711 o200k_base tokens for editable hex and 1,949 for C plus header. The native benchmark uses the actual ELF bytes. Its IDs belong to a different vocabulary. Comparing ID counts across these systems does not establish a reduction in AI usage.

For a text-only control we Base64-encoded the entire PZN1 file without line breaks and used the R4-A tokenizers. The copy stream costs **2,468 o200k_base** or **2,607 cl100k_base** tokens. The static stream costs 3,308 or 3,500. Neither crosses the original 1,949 threshold as text. A model would need support for PZN1 IDs to emit them directly. The experiments measured neither model generation time nor billing, prediction accuracy or training cost. The copy profile is a context-dependent compression scheme. This is one ELF with substantial zero padding, so the findings may differ for other files.

## Reproduce offline

From the repository root with Python 3.12, run

```sh
python3 tests/native_tokens.py -v
python3 benchmarks/native/benchmark.py --check
python3 benchmarks/native/benchmark.py
python3 benchmarks/native/tokenizer.py count pz002/calculator --profile copy
tmp=$(mktemp -d)
python3 benchmarks/native/tokenizer.py encode pz002/calculator "$tmp/demo.pzn" --profile copy
python3 benchmarks/native/tokenizer.py decode "$tmp/demo.pzn" "$tmp/restored"
cmp pz002/calculator "$tmp/restored"
sha256sum "$tmp/restored"
```

The CLI defaults to static. Output paths must be new. Decoding creates a non-executable file. The standalone codec and native measurements require only the Python standard library. To reproduce the text control, follow [R4-A setup](../r4a/README.md#reproduce) once, then run `python benchmarks/native/benchmark.py --text --check` with the prepared cache.

The [acceptance workflow](../../.github/workflows/pz002.yml) compares decoded bytes before granting execute permission and running 430 terminal sequences plus GTK button, keyboard and recovery checks for each restored profile. The expected executable SHA-256 is `bd918ea1461bf1002bdf925b82e1f93c95705bde960d8b175bf64e5b9decc01f`.

## Token format

Each profile adds IDs to the previous one. All byte values have a literal fallback.

| ID range | Meaning |
| --- | --- |
| 0–255 | Literal byte |
| 256–65,791 | Two bytes, big-endian value of ID minus 256 |
| 65,792–66,047 | 3–258 zero bytes, length = ID − 65,792 + 3 |
| 66,048–197,119 | Let x = ID − 66,048. Copy 4 + floor(x / 4096) bytes from distance 1 + (x mod 4096). Overlapping copies repeat bytes as they are decoded. |

The encoder minimizes ID count using dynamic programming over suffixes. At each position it selects the cheapest valid continuation, preferring longer tokens and then the lowest ID on ties. All matching distances of a fixed length reconstruct the same prefix, so only the nearest matters. A copy entirely covered by a zero run cannot improve its cost. The search uses bounded lengths and a 4,096-byte window. It stores a cost and choice per input position and targets small research artifacts.

The header stores ASCII PZN1, three unsigned 32-bit big-endian integers (vocabulary size, restored byte count, ID count) and the 32-byte SHA-256 digest of the original bytes. IDs are packed most significant bit first using 8, 17, 17 or 18 bits by profile. Unused final bits must be zero. The decoder rejects invalid ranges, impossible backward references, inconsistent lengths, bad padding and digest mismatches. The default decoded size limit is 64 MiB. The digest is an integrity check and does not authenticate the producer.
