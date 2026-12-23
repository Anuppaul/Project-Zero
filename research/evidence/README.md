# Project Zero — historical evidence

All measurements, including failures, interrupted runs, limited-domain successes and superseded experiments, are retained. A research **pause is not cancellation or retraction**. Full archives are the original reproducibility bundles (sources, model weights where applicable, executable outputs, test logs, and raw trials). Separately viewable report/CSV copies are preserved byte-for-byte. In-report relative links can be resolved from the corresponding extracted archive. SHA-256 checksums are in [SHA256SUMS](SHA256SUMS). Existing PZ-001/PZ-002 records, screenshots, R3 engine, R4-A token counts and PZN1 benchmarks remain in their original locations.

| Study | Primary result / caveat | Evidence |
|---|---|---|
| R17 | 27 rotated Apps observations and 256-worker interactions, including CPU threshold misses during churn and typing | [Study](../R17.md) · [Data](../../r17/run/) |
| R16 | Native UI invalidation: 6/6 below 1% CPU in the 40-sleeper Xvfb lab; mixed comparative CPU, fewer setter calls | [Paper](../R16.md) · [Evidence](../../r16/) |
| R15 | 92 native live intervals; 16 controls; sparse and fixed-population studies; no production speed claim | [Paper](../R15.md) · [Evidence](../../r15/) |
| PZ-001 | 127/127 terminal cases; Ubuntu 26.04 user desktop validation | [Experiment](../../experiments/PZ-001.md) |
| PZ-002 | 430/430 terminal cases; working GTK calculator on Ubuntu 26.04 | [Experiment](../../experiments/PZ-002.md) |
| R7 | Five exact reconstructions, mixed token results | [Lab](../../framework/dictionary/README.md) |
| R8 | Static GTK board reuse, SDK and GUI tests | [Paper](../R8.md) · [Timing CSV](../../r8/timings.csv) |
| R3 | Automated paired benchmark infrastructure, not proof of savings | [Benchmark](../../benchmarks/README.md) |
| PZ-002 size | 6,144 B vs 18,040 B standard C, 8,576 B smallest tested C | [Archive](archives/PZ-002-size-comparison.zip) |
| R4-A | Offline hex 4,711 vs C 1,949 o200k tokens | [Results](../../benchmarks/r4a/README.md) |
| PZN1 | 1,248 copy IDs; transport 2,468 o200k tokens | [Results](../../benchmarks/native/README.md) |
| Ollama pilot | Attempts retained; no successful matched full calculator pair | [Report](reports/PZ-002-Qwen3-Cloud.md) · [Archive](archives/PZ-002-Qwen3-Evidence.zip) |
| R4-B | Self-draft interval and offline counts, not provider metrics; C fewer tokens | [Report](reports/PZ-002-R4B.md) · [Archive](archives/PZ-002-R4B.zip) |
| R4-C | Reference-assisted PZN1 stream; C fewer transport tokens | [Report](reports/PZ-002-R4C.md) · [Archive](archives/PZ-002-R4C.zip) |
| R4-D | Known-target recall; optimized native 1,150 vs C 1,382 model tokens | [Report](reports/PZ-002-R4D.md) · [Archive](archives/PZ-002-R4D.zip) |
| R4-E | 15/15 held-out compositions each; C fewer tokens | [Report](reports/Project-Zero-R4E.md) · [Archive](archives/Project-Zero-R4E.zip) |
| R4-F | Shared runtime compact profile: native 140 vs C 204; not full standalone generation | [Report](reports/Project-Zero-R4F.md) · [Archive](archives/Project-Zero-R4F.zip) |
| R4-G | Six shared-runtime GUI apps, native 172 vs C 108 | [Report](reports/Project-Zero-R4G.md) · [Archive](archives/Project-Zero-R4G.zip) · [GUI](archives/Project-Zero-R4G-GUI.png) |
| R4-H | Known calculator reproduction: native 1,135 vs full C 1,382, compact C 1,232 | [Report](reports/Project-Zero-R4H.md) · [Archive](archives/Project-Zero-R4H.zip) |
| R4-I | 12/12 bounded held-out compositions; native 624 vs C 492 | [Report](reports/Project-Zero-R4I.md) · [Archive](archives/Project-Zero-R4I.zip) |
| R4-J | Example-driven symbolic synthesis: 6/7 each; native median slower; no neural model | [Report](reports/Project-Zero-R4J.md) · [Archive](archives/Project-Zero-R4J.zip) · [superseded run](archives/Project-Zero-R4J-superseded-run.zip) |
| R5 | Bounded structured-input neural model: 12/12 native, 6/12 C; native-favorable specification order | [Report](reports/Project-Zero-R5.md) · [Archive](archives/Project-Zero-R5.zip) |

[Raw CSV directory](data/) · [Original archives](archives/) · [Active direction](../../framework/README.md)

The superseded R4-J run is kept for audit and is not pooled with the clean headline rerun. No comparison of tokenizer IDs with provider tokens is treated as proof of hosted-model cost savings. Original archives may contain experimental executables; inspect and test inside an isolated environment, not on a production system. Existing repository software and research licensing applies as mapped in each package; external artifacts retain their original notices.
