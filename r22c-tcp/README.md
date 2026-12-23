# R22-C-TCP · Native strict versioned network envelope

[Research](../research/R22-C-TCP.md) · [Wire and peer policy](ABI.md) · [Frozen plan](PLAN.md)

```text
Client                               Server
PZTX / v1 / request / length / data  ───► strict peer + envelope check
half-close                           ───► exact EOF, compute digest
strict peer + header + digest + EOF  ◄─── PZTX / v1 / response / length / digest
12-byte stdout record                    close
         └──── shared one-second budget per endpoint ────┘
```

This independently tested TCP alternative is separate from the canonical R22-C inherited Unix-stream implementation. In its original raw CSVs, the label R22-C refers to this TCP variant only.

Both endpoints enforce exact 127.0.0.1 from kernel getpeername.
This is **not peer authentication**. Same-host processes are untrusted;
do not expose privileged operations. Old unversioned peers are rejected.

```sh
python3 r22c-tcp/layout.py
bash r22c-tcp/verify.sh
python3 r22c-tcp/bench.py r22c-tcp/local-run 32
python3 r22c-tcp/bench.py r22c-tcp/local-run summary
```

The layout script packs literal instruction bytes, relative offsets, and
ELF metadata; no native instructions are compiler/assembler generated.
The test/benchmark scripts are external Python; only conventional
comparison C builds are compiled. The benchmark requires the preserved
R22-B binary pair as a weaker-semantics reference.

In separate terminals:
```sh
./r22c-tcp/server 12345
printf hello | ./r22c-tcp/client 12345 | xxd
```

[Wire and peer checks](run/wire.csv) · [Deadline](run/deadline.csv) ·
[Benchmark 1](run/summary.csv) · [Benchmark 2](repeat/summary.csv).
No physical Ubuntu, privileged/remote networking or production claim.
