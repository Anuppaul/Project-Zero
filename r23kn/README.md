# R23-K-N · Native generation-guarded quarantine restoration

[ABI](ABI.md) · [Plan](PLAN.md) · [Research evidence](../research/R23-K-N.md)

Explicitly restore an exact nonconflicting KL retained stage to its original private stage name, independent of activation. Global KM-style validation under the parent lock precedes one no-replace rename. Destination identity and parent fsync precede acknowledgement.

```sh
./r23kn/restore-native EXPECTED_CURRENT RETAINED_BASENAME 3< /path/to/private-parent
./r23kn/restore-native inspect RETAINED_BASENAME 3< /path/to/private-parent
./r23kn/verify.sh
```

Replace placeholders with exact canonical values; require exit 0 and complete acknowledgement. Inspect is pair-local evidence only, not recovery by retry. Use on a trusted disposable private parent until production gates are satisfied. Python layout/testing and conventional C comparisons remain external; runtime is machine-code authored.
