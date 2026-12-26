# R28-P · Reproducible verified host-launch kit
Public laboratory verified. [Package contract](PACKAGE.md), [ABI](ABI.md), [dependencies](DEPENDENCIES.md), [plan](PLAN.md), [research report](../research/R28-P.md).
- Canonical archive 20,397 bytes, 13 files / 4 directories, 57,416 installed bytes; 10,216 B exact native R28-O source admitter and 8,993 B exact optional Python launcher.
- Native bootstrap 21,548 B deploy, 7,909 B recovery. Separate digest-pinned trust records in dist/BOOTSTRAP.json; acquire identities independently.
- With trusted bootstrap and archive, in a private administrative parent, use `exec 3<"$parent"` in a subshell, then native deploy admit/stage (archive on stdin), publish, inspect, sync-published. See ABI. The kit is not a replacement for the independently installed R28-K/R28-N planes.
- Run full `./r28p/verify.sh` from checkout. External verification independently validates both upstream archives and source snapshot; native bootstraps are reproducible literal byte layouts.
- 247 new groups (88 package, 101 native, 48 boundary, 10 integration), 74 installed host/loader replay, 786 prior R28-O regression replay. No production trust/continuous launcher seal, physical/hosted acceptance, dependency attestation or final C comparison.
