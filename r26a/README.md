# SDK stable catalog handoff v1 (R26-A)
Native pz-sdk builds a deterministic ELF from an external independently digest-pinned PZCAT01 catalog and a PZSDK01 selection/relocation request. It verifies all catalog entries, exact target, ABI versions, component metadata and digests, links with the frozen native Core linker and inspects using the exact native Core inspector. See [ABI](ABI.md), [R23-A artifact inventory](inventory.json), [report](../research/R26-A.md).

From repository root:
```sh
PIN=f15162054c7418f592916ae4386881cceeaad1fd1c2e8b816d9ab51fb9d83c50
r26a/pz-sdk "$PIN" < r26a/fixtures/v10.pzs > /tmp/exportquery
cmp /tmp/exportquery r26a/fixtures/v10.elf
r25g/pz-core inspect < /tmp/exportquery > /tmp/report
```
For a different catalog use its independently trusted SHA-256 pin. Do not derive trust from unknown request bytes. The initial catalog includes SHA-256, write32, resolver and two SDK images as read-only data; extended catalog introduces actual independent add64 callable ID 77 without changing the selector. New ExportQuery hashes 16 bytes at a resolved export for valid 8-byte little-endian ID, ABI inputs; returned pointer is bounded and network exports are never executed. Native tools do not execute linked input code. Reviewed fixtures are tested separately. Check exit codes before publication. The existing Core/PZFLOW1 remains unchanged.

Rebuild with python3 r26a/sdk_layout.py /tmp/pz-sdk (external explicit packing/fixups), verify with sh r26a/verify.sh (Linux x86-64, Python for external tests, namespace/chroot). No C benchmark, no runtime Python/compiler/assembler/third-party library. No automatic registration of untrusted components, signature authentication or universal ABI claim.
