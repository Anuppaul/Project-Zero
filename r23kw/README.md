# R23-K-W — procfs-independent native lifecycle stage verification

[ABI](ABI.md) · [Plan](PLAN.md) · [Research evidence](../research/R23-K-W.md)

22,915-byte static Linux x86-64 literal-byte coordinator preserves KD lifecycle semantics and checks unchanged signed installed B/C tools. The independently sealed KT verifier uses a held profile FD instead of a pathname/cwd/procfs adapter. Actual no-procfs/no-library chroot lifecycle verified on stages created by KV. Installed downstream launchers unchanged.

Reproduce using `./verify.sh` (Linux x86-64, Python 3, C compiler for comparators, user namespace/chroot support, inherited prior regression signature dependencies). Test-only interruption probes are generated from layout in temporary directories. Re-run timings using `python3 build_baseline.py /tmp/kw-c && python3 bench.py /tmp/kw-c`; regenerating samples changes retained hashes. [Case outputs](run/) · [Raw samples](run/benchmark.csv).

No physical durability or production acceptance; trusted stable namespace and KT second-name-open limitation remain. Signature-library dependency in admission and procfs in downstream sealed launchers are separate.
