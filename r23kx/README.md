# R23-K-X — procfs-independent guarded signed installation
[ABI](ABI.md) · [Plan](PLAN.md) · [Evidence](../research/R23-K-X.md)

93,048-byte directly authored Linux x86-64 static guarded install coordinator embeds exact KV/KW; KJ journal and ACK protocol preserved. Actual first installation and replacement plus recovery work without procfs with inherited signature libraries provisioned. Frozen downstream tools remain unchanged.

Run ./verify.sh (Linux x86-64, Python 3, GCC for comparison only, user namespace/chroot support, inherited signature libraries). Rechecks KX suite, exact output and pinned unchanged upstream hashes. Prior KW/KV recursive suites separately verified at their published checkpoints; no claim of a new full recursive run. Benchmark refresh: python3 build_baseline.py /tmp/kx-c && python3 bench.py /tmp/kx-c. See [cases and timing evidence](run/). Production/physical gates and downstream launcher dependencies remain open.

Research priority now returns to native model-neutral authoring and independent application generation, not incremental installer variants.
