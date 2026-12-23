# R20-C1 · SIMD streaming statistics

[Report](../research/R20-C1.md) · [Frozen plan](PLAN.md) · [Raw process timings](run/samples.csv) · [Direct component timings](run/component.csv) · [Memory](run/memory.csv)

Drop-in replacement for the R20 v1 statistics component. Identical CLI behavior and context layout; the R20-B native resolver and shared reader are unchanged. Uses baseline x86-64 SSE2 (no AVX or POPCNT requirement) and an exact scalar tail. Requires Linux x86-64 and glibc 2.34+ as in R20-B.

```sh
printf 'a b\nc\n' | ./r20c/stats
# 6 2 3
bash r20c/verify.sh
```

The [literal component bytes](stats.z) are linked by the existing native resolver. [Original ABI](../r20/ABI.md) remains authoritative. The label offsets in the [disassembly](run/disassembly.txt) are file offsets, not virtual addresses. Only execute trusted reviewed binaries and use disposable test files.

```sh
bash r20c/build.sh stats > /tmp/pz-stats-new
chmod +x /tmp/pz-stats-new
# Optional: a fresh output directory; compiler builds ONLY the C comparison.
python3 r20c/bench.py r20c/local-run
python3 r20c/profile.py r20c/local-run/component.csv
python3 r20c/summarize.py r20c/local-run process
```

The external ABI tests and component profiler copy the already emitted, position-independent machine code into an anonymous mapping, then change it from writable to executable (not RWX). Python performs independent assertions and timing; it does not generate native instructions. Guard-page tests may terminate a broken implementation, so run them in an isolated test process. The extended native fixture additionally checks the vector path and boundary state before testing nonvolatile registers. No new loader, pointer validation, sandbox, OS, or production compatibility guarantee is introduced.
