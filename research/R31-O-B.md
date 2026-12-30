# R31-O-B — qualified Q35 Secure Boot resident SDK compatibility

Parent verified main commit: `b4278f556a4b7b3853282f24b14f55813b98719c`.
This is a bounded independently verified compatibility checkpoint, not completion
of the R31-O TPM/anti-replay gate or production OS release.

## Root cause and implementation

Original Q35 signed resident failed with PZFAIL02, EFI_ABORTED. PCI inventory
reported zero admitted controllers after scanning all 256 functions, -19,
and no ATA initialization. The existing PIIX3 8086:7010 at 00:06.0 had valid
class/header and I/O decode; secondary IDETIM was clear.

The native emitter `os31o/pci_q35.py` preserves prior admission logic and
checks the full bus inventory before any new register write. Only a unique
eligible PIIX3 on the precise Q35 host / ICH9 LPC / AHCI ID profile can receive
a secondary IDE timing-word enable write. No BAR or PCI command/status writes;
no primary timing change. Full timing dword is independently verified, and
the original CF8 latch and interrupt flag are restored. Unexpected readback
attempts to restore original timing and fails closed. The historical R31-K/L
binaries are unchanged; external deterministic layout produces new resident
variants. Python is external tooling only.

## Actual execution

- Q35/SMM disposable custom-key enrolled OVMF; native RSA and firmware image
  authentication through the existing release manager, not a host simulation.
- 9 signed release transactions: 6 accepted, 3 refused; entire target disk
  matches independent oracle each time.
- Both newly signed resident versions passed full VM memory and SDK checks,
  including all 1,048,576 frame states, 1,481 exact supervisor page-table leaves,
  nine guards, W^X, exact descriptor gates and five controlled exceptions,
  ten isolated task roots, native IPC and three isolated application outcomes,
  307,200 display pixels, and live COM1 acknowledgement.
- Native secondary IDETIM changes from 0x00000000 to 0x80000000 in both guests;
  independent live HMP configuration read verifies exact value and restored CF8.
- Two actual negative topologies (absent and ambiguous) halt before ATA
  initialization, with no timing initialization admitted.
- Legacy PC/PIIX VM regression with the new emitter passes full SDK oracle
  and retains existing IDE timing without a new initializer write.
- Unsigned deterministic resident sizes 1,140,224 bytes each;
  exact SHA-256 recorded in the build log. Disposable signing keys are not
  included. No TPM counter is used by this checkpoint.

[VM output](../os31o/pci_q35_vm.log) · [legacy VM](../os31o/pci_legacy_vm.log)
· [build hashes](../os31o/pci_q35_build.log) · [reproduce](../os31o/README.md)

## Remaining acceptance

The executor still refuses ordinary AF_UNIX socket creation (EPERM); no host
TPM device is available. The positive TCG2 VM test, authenticated persistent
counter binding, crash-safe anti-replay, and production security qualification
are not completed. No full OS gate increment, no production signing keys,
no assertion of physical qualification.
