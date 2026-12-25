# R23-K-R — explicit interrupted kit installation recovery

Byte-authored Linux x86-64 tool for the fixed KQ lab kit. Read-only inventory distinguishes missing, exact, unverified and unsafe roots. Explicit retention vacates a blocked stage without deletion; exact retained kits can be restored to stage, never published by this tool.

Example on an owned mode-0700 `installation` directory (after an interrupted KQ stage):

```sh
./r23kr/recover-native inventory 3<installation > inventory.bin
python3 r23kr/decode.py inventory.bin
python3 r23kr/decode.py inventory.bin --token 0 > guard.bin
./r23kr/recover-native retain-0 3<installation <guard.bin
./r23kr/recover-native inventory 3<installation > inventory.bin
python3 r23kr/decode.py inventory.bin
```

For exact retained slot 0, when stage and final are absent, extract token index 2 and use `restore-0`. A fresh successful inventory is required. Incomplete residues stay retained, and a new KQ stage may be explicitly started. Three slots; exhaustion refuses. No cleanup, automatic publication or production durability claim.

The optional Python report renderer is external tooling, never a runtime dependency. Reproduce `./r23kr/verify.sh`; see [ABI](ABI.md), [research](../research/R23-K-R.md), [cases](run/cases.csv), [timings](run/benchmark.csv).
