# PZ-002 · Qwen3 0.6B cloud CPU pilot

**Project Zero · 22 December 2026 · Exploratory study**

**Result — 0 of 2 working calculators in the completed streaming pair.** The model spent 1,112 tokens on the C request and 947 on the ELF request. The second response was C text. Neither candidate reached functional testing. The observed 165-token difference cannot establish a saving per working application.

## 1. Fresh generation with complete counters

| Metric | C17 request | Direct ELF hex request |
| --- | ---: | ---: |
| Prompt tokens | 307 | 366 |
| Cached prompt subset | 3 | 272 |
| Generated tokens | 805 | 581 |
| **Total tokens** | **1,112** | **947** |
| Prompt evaluation | 10.514 s | 2.510 s |
| Output generation | 109.897 s | 65.983 s |
| Output tokens per second | 7.325 | 8.805 |
| Request wall time | 120.666 s | 69.275 s |
| Ollama done reason | stop | stop |
| Returned content | Fenced C | Fenced C |
| First failed gate | GCC build | Literal hex decoding |
| Terminal and GUI tests | Not reached | Not reached |
| Time to working application | Unavailable | Unavailable |

The two requests consumed 2,059 reported tokens, excluding warm-up, probes and the first incomplete pair. Total tokens equal input plus generated tokens. Cached input is already included. Output seconds use Ollama eval_duration divided by 1 billion. Request time uses a monotonic client clock and excludes validation. The fixed order and prefix caching favor the second prompt. Latency varies with shared CPU load.

### Validation

The C response started with a Markdown fence. It also passed four arguments to GTK_BOX and had malformed GTK calls. The ELF response started with C includes and used printf to print an ELF prefix. It did not supply an executable byte image. Raw outputs were kept unchanged. No automatic repairs or retries within this pair were allowed.

Validation ran separately in a restricted Bubblewrap environment with process isolation, socket creation blocked, read-only inputs and temporary working storage. GCC 14, C17, -O2, GTK 3 headers and explicit shared library names were used for C. The repository literal decoder was used for hex. Before generation the existing C and direct-hex fixtures each passed 430 terminal cases in that environment. Those controls are separate from the generated candidates.

## 2. Reading existing PZ-002 representations

| Raw input | Qwen3 prompt tokens | Difference from C total |
| --- | ---: | ---: |
| calculator.c | 1,649 | — |
| runtime.h | 339 | — |
| **C total, files counted separately** | **1,988** | 0 |
| Editable ELF hex | 8,892 | +6,904 |
| ELF Base64 | 3,625 | +1,637 |
| PZN1 copy stream as Base64 | 2,617 | +629 |

Each input was sent separately after the first pair with raw prompts, no thinking and one requested output token. Only the prompt counts enter this table. All five server records show no truncation. PZN1 copy Base64 reduced raw ELF Base64 input by 1,008 tokens. It still used 31.64% more tokens than the two C files. The 1,248 native PZN1 IDs of the reference ELF belong to a different vocabulary. Qwen3 was never trained to emit those IDs in this test.

## 3. First attempt and change of protocol

| Initial arm | Prompt | Generated | Total | Outcome |
| --- | ---: | ---: | ---: | --- |
| C17 | 307 | 8,192 | 8,499 | Hit the output cap and failed GCC |
| ELF hex | 366 in server log | At least 7,745 in progress log | Unknown | Client timed out after 1,800 s |

The initial C response contained 217 copies of the same signal connection line. The first ELF response never returned a final usage record. It is excluded from numerical comparisons and is never treated as zero. The original 8,192-token ceiling was below the 8,892-token editable reference. This observation motivated a separate streaming pair. The results of the two configurations must not be pooled.

| Configuration | Initial pair | Streaming pair |
| --- | --- | --- |
| Output ceiling per arm | 8,192 | 12,288 |
| Streaming | Off | On |
| CPU threads | 4 | 1 |
| Repeat penalty / history | 1.00 / 64 | 1.12 / 128 |
| Deadline | 1,800 s socket timeout | 600 s per socket read |

Both used Ollama 0.40.25 with qwen3:0.6b (Q4_K_M), CPU only, temperature 0, seed 42, thinking off and a 16,384-token context. The environment reported AMD EPYC 7763, Linux x86-64, Debian 13. The model manifest digest is 7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435. Runtime and weights were downloaded into the temporary cloud workspace. The model layers were verified against the registry manifest. An initial backend loading failure was corrected before measurement.

Both pairs used the same PZ-002 task, C first, separate generation requests and a short excluded warm-up. Each format had its own output instructions. Neither generation request included a reference solution. These are estimates for one model and task under the reported conditions. There is no valid estimate of tokens or time per successful calculator, and no evidence of a general advantage.

## Evidence and replay

The evidence ZIP includes exact requests, model responses as untrusted text, server timing excerpts, per-arm counters, hashes, validation diagnostics and the streaming client. No model weights, compiled executables or credentials are included. Run `python3 verify.py` from the extracted folder to check the counters and hashes offline. To repeat the streaming pair on a compatible machine with this model already installed in local Ollama, run `python3 replay/stream.py initial new-run` from that folder. Replaying makes new inference requests to loopback and saves text only. Do not execute generated code on the host.

The initial pilot is included as a reference for use within Project Zero. No Git CLI, GitHub Actions, paid inference service or user machine was used in this cloud measurement.
