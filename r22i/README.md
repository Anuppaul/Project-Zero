# R22-I — native pinned external SDK loader

[ABI](ABI.md) · [Frozen plan](PLAN.md) · [Research report](../research/R22-I.md) · [Pinned package](../r22h/network-sdk.bin)

- 965-byte direct-machine-byte SHA-256 routine.
- 1,736-byte native loader, including SHA-256 and frozen structural resolver.
- 3,422-byte external exchange consumer, plus existing 6,335-byte package (9,757 bytes total for one consumer). Embedded R22-H stays unchanged.

```sh
bash r22i/verify.sh
# Optional full prior executable regression
bash r22i/verify.sh --full
# Frame abc and run with exact external package:
printf '\003\000\000\000\000\000\000\000abc' | r22i/exchange r22h/network-sdk.bin a | od -An -tx1
mkdir -p /tmp/r22i-results
python3 r22i/bench.py /tmp/r22i-results/launch.csv
python3 r22i/memory.py /tmp/r22i-results/memory.csv
```

Exact trusted-loader pin, no signature or generalized package path sandbox. Private RW read snapshot, digest + metadata validation, RX seal before consumer invocation; no file-backed executable package mapping. All native code authored as literal bytes or reused unchanged; Python performs layout, external tests and measurement.
