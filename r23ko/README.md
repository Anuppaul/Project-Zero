# R23-K-O · Unified native SDK lifecycle command surface

[ABI and commands](ABI.md) · [Plan](PLAN.md) · [Research evidence](../research/R23-K-O.md)

One self-contained static entry point selects an existing pinned verified native lifecycle component. Shared exact bytes are stored once; selected child reconstruction is sealed, then executed in the same PID without PATH lookup or shell. All component ABIs and mutation semantics remain unchanged.

```sh
./r23ko/sdk-native status 3< /path/to/private-parent
./r23ko/sdk-native inventory 3< /path/to/private-parent > inventory.bin
python3 r23km/decode.py < inventory.bin
./r23ko/verify.sh
```

Explicit install, recovery, activate, rollback, quarantine, inspection and restoration use the arguments documented in ABI.md. Require exit 0 and complete acknowledgement; do not retry uncertain mutation blindly. The signed lab input and production scope remain unchanged. C builds are only external comparisons of the dispatcher with the **same native payloads**, not independent C implementations of the lifecycle operations.
