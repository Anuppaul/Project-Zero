# R22-H — integrated native networking SDK v1.0

[ABI](ABI.md) · [Catalog](catalog.json) · [Research report](../research/R22-H.md) · [Frozen plan](PLAN.md)

- 6,335-byte immutable packed SDK image: frozen bootstrap, public receiver, public client.
- 267-byte strict native lookup routine; 5 versioned exports.
- 7,999-byte independent executable: all five exports resolved dynamically from embedded catalog, one shared RX SDK mapping, actual local bidirectional PZE1 exchange, no user-space library dependency.

```sh
bash r22h/verify.sh
# Optional full prior executable regression
bash r22h/verify.sh --full
# Run a fresh timing/memory experiment
mkdir -p /tmp/r22h-results
python3 r22h/bench.py /tmp/r22h-results/launch.csv
python3 r22h/memory.py /tmp/r22h-results/memory.csv
# Example: frame "abc", run native fixture and inspect length/digest/body
printf '\003\000\000\000\000\000\000\000abc' | r22h/exchange a | od -An -tx1
```

Exact catalog/version only. No generalized loader, signature check, trusted external package loading or release claim. All native instructions are literal machine bytes or unchanged prior machine bytes; Python is layout, external oracle and measurement only.
