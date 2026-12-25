# R23-K-M · Native quarantine-aware reconciliation and inventory

[ABI v2](ABI.md) · [Plan](PLAN.md) · [Research evidence](../research/R23-K-M.md)

Read-only reconciliation for Project Zero DBES's laboratory SDK lifecycle. It recognizes exact KL generation-bound retained names, checks all frozen stage bytes and metadata, and independently correlates original nonce, state pointers and validated receipts. It never changes the namespace or executes stage content.

```sh
./r23km/inventory-native 3< /path/to/private-parent > inventory.bin
python3 r23km/decode.py < inventory.bin
./r23km/verify.sh
```

Require exit 0 and the complete ABI report, not simply a valid-looking record. The optional external decoder understands both KK v1 and KM v2; KK remains available unchanged. Python and C are external layout/test/comparison tools only, never part of the delivered native runtime.
