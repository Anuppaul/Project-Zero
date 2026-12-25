# R23-K-V — synchronized native private stage without procfs

[ABI](ABI.md) · [Plan](PLAN.md) · [Research report](../research/R23-K-V.md)

61,816-byte directly authored Linux x86-64 coordinator embeds pinned KU rather than KH and retains the KI transaction protocol and explicit quarantine semantics. Both KI and KV can recover valid marked work from either version. No active publication. The unchanged signed stage still installs the original B/C tools; downstream consumers retain their original requirements.

Run `./verify.sh` for byte identity, native functional and real interruption tests, cross-version/C parity, actual no-procfs chroot, syscall denials and prior regression. Linux with user namespaces, chroot support, Python 3, C compiler for comparators, and inherited signature libraries required. Timing refresh: `python3 build_baseline.py /tmp/kv-c && python3 bench.py /tmp/kv-c`. Timing evidence is host-specific; regenerating it changes retained hashes.

[Case evidence](run/) and [benchmarks](run/benchmark.csv). Trusted stable namespace and KT second-name-open limitation remain. No physical power-cut/production acceptance claim.
