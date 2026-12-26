# R28-T — native resize and disconnect acceptance

[Research](../research/R28-T.md) · [ABI](ABI.md) · [Plan](PLAN.md) · [Dependencies](DEPENDENCIES.md) · [Grown display](resize.png) · [Undersized display](undersized.png)

Inventory Tally v4 is a distinct direct-machine-byte revision, preserving all R28-S/frozen release artifacts. The same canvas is centered on supported resize, including odd sizes; undersized/unsupported geometry suspends control actions without losing logical state. Display disconnects fail closed without implicit export.

Run `./r28t/verify.sh` from a trusted Linux x86-64 checkout, with the dependencies described above. `--new-only` omits the separately retained full R28-S replay. Freshly native-installed signed public-lab MCP authoring; mode-0600 explicit saves and reviewed executable copies; real authenticated Xorg resize and disconnect tests; synthetic peer framing/failure/bounds checks; frozen R24-D case identities (with a stricter settled-pixel oracle adapter) and unchanged R28-S keyboard harness against v4. Screenshot image bytes are captured actual evidence, not an environment-portable golden image; live pixel and state comparisons are independently required.

This is bounded lab verification, not physical/production or hosted model certification. Existing released DBES packages remain frozen.
