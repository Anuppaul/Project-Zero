# R22-J — native version-aware package lifecycle

[ABI](ABI.md) · [Frozen plan](PLAN.md) · [Research report](../research/R22-J.md)

Two exact pinned SDK images (v1.0 and metadata-only v1.1), two independent native consumers, and 3,029-byte isolated lifecycle manager. No global install or production update mechanism.

```sh
bash r22j/verify.sh
# Optional full prior regression:
bash r22j/verify.sh --full
# Isolated local lifecycle:
d=$(mktemp -d)
r22j/lifecycle "$d" i r22h/network-sdk.bin
r22j/lifecycle "$d" u r22j/network-sdk-v1.1.bin
printf '\003\000\000\000\000\000\000\000abc' | r22j/exchange "$d/active.pkg" a | od -An -tx1
r22j/lifecycle "$d" r r22h/network-sdk.bin
# Diagnostic before/after executables deliberately SIGSTOP; use test harness, not normal updates.
mkdir -p /tmp/r22j-results
python3 r22j/bench.py /tmp/r22j-results/transactions.csv
python3 r22j/memory.py /tmp/r22j-results/memory.csv
```

Native source snapshot pin, staged file pin and intended minor rechecked, cooperative local directory lock, same-directory rename and both fsync calls. Rollback requires caller-provided approved v1.0; no signature/hostile path or writer isolation/power-loss guarantee.
