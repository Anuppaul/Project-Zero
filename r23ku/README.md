# R23-K-U — isolated procfs-independent native private stage
[ABI](ABI.md) · [Plan](PLAN.md) · [Research evidence](../research/R23-K-U.md)

The 53,123-byte directly authored x86-64 ELF stages the exact frozen signed release using a separately sealed FD-native KT verifier. The signed profile and installed tools remain unchanged. A real chroot with no procfs and only the inherited signature libraries accepts the stage, unlike frozen KH. The C -O0/-O3 comparators are external experiments; no compiled implementation is part of the native runtime.

Reproduce with `./verify.sh` (Linux x86-64, Python 3, C compiler for comparisons, unprivileged user namespace/chroot support, prior signature dependencies). The test suite includes a real no-procfs chroot, which is required rather than silently skipped. Re-run matched timings with `python3 build_baseline.py /tmp/ku-c && python3 bench.py /tmp/ku-c`; timing samples vary, and regenerating them changes the retained evidence. See [cases](run/cases.csv), [timings](run/benchmark.csv), [summary](run/bench-summary.txt).

No synchronized publication, crash/power-cut durability, production acceptance, or retirement of downstream procfs/signature-library dependencies is claimed. The trusted stable namespace requirement and KT name-reopen limitation remain.
