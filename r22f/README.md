# R22-F — same-process native session engine

[ABI and output contract](ABI.md) · [Frozen plan](PLAN.md) · [Results](../research/R22-F.md)

One 6,192-byte Linux x86-64 executable receives PZE1 data on 1–16 already-connected inherited Unix stream descriptors. A reusable 974-byte position-independent engine advances a caller-owned session without waiting. The executable embeds the exact R22-D2 bootstrap and its SDK. No dynamic user-space library is required. The broker must establish and exclusively hand over each FD; see ABI for records, exit status and trust boundaries.

```sh
bash r22f/verify.sh
mkdir -p /tmp/r22f-c /tmp/r22f-results
cc -O3 -march=native -s r22f/baseline.c -o /tmp/r22f-c/dynamic
cc -O3 -march=native -s -static r22f/baseline.c -o /tmp/r22f-c/static
python3 r22f/test.py /tmp/r22f-c
python3 r22f/bench.py /tmp/r22f-results /tmp/r22f-c
```

Native instructions are literal bytes; Python performs layout, byte packing, relocation and independent verification. Compiler is for conventional comparator only. Benchmarks use independent wire peers, deterministic data, one allowed CPU, rotated order, and verify every output and receipt. Memory observed separately while withholding EOF. No real listener or remote authentication, and no durability guarantee.
