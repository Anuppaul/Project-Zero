# R33-C — native persistent application registry

This implements a bounded record-native package authority over the verified
R33-B2 scheduler and dynamic two-slot runtime pool. There is no GTK, Pango,
Wayland, Xorg, Linux runtime, compiler, assembler or interpreted guest runtime.
All resident and application instructions are literal x86-64 bytes. Python is
used only for external byte placement, relocation, disposable signing fixtures,
whole-media verification, and QEMU orchestration.

## Persistent layout (512-byte sectors)

| Region | Sectors | Purpose |
| --- | --- | --- |
| Earlier PZFS | 0–63 (existing write ranges unchanged) | Boot-service packages and filesystem |
| Identity 0x1001, bank 0/1 | 64–73 / 80–89 | One seal and nine body sectors per bank |
| Identity 0x1002, bank 0/1 | 96–105 / 112–121 | Same, isolated from first identity |
| Identity 0x1001/0x1002 staging | 128–136 / 144–152 | Read-only source from the OS viewpoint |
| Other sectors | unchanged | No new write authority |

Every committed body is 4,608 bytes. Installed format `PZAPP003`: 32-byte
little-endian header (magic, format, identity, requested SDK rights, executable
length, version, reserved zero), 4,096-byte canonical code/padding area,
256-byte RSA-2048 signature in little-endian order, 224 zero bytes. The
signature covers the first 4,128 bytes using RSA PKCS#1 v1.5/SHA-256.
Identity A allows rights subset 5 and initial version >=2; B subset 1 and
initial version >=3. Every successful later installation requires a strictly
higher version than the retained version floor. Package code is not embedded
in the resident; admission re-verifies the staged or mounted signed bytes.

The seal `PZREGC01` contains generation, body FNV-1a, complement generation,
complement body hash, bank, identity, and FNV-1a over the first 56 bytes; the
remaining 448 bytes must be zero. Generation 1 starts at bank 0 and alternates.
FNV is a torn/corrupt record detector, not a cryptographic trust anchor.
An uninstall publishes canonical `PZDEAD03` with the current version and zero
rights/code, retaining its version floor. It does not securely erase the
previous bank. Tombstones rely on the trusted storage/update domain; offline
hostile modification and replay of both banks require external anti-replay.

## Native transaction and authorization

Only the actual authenticated boot manager can access registry operations,
using existing capability object 4, current generation and the distinct rights
128/256/512. Ordinary apps cannot use these rights, even when claiming the
manager's object/epoch. A live or pending same-identity app prevents package
mutation. The manager can close the older instance with its exact generation,
then install and launch the replacement. Changes are handled in the trusted
resident context after the scheduler slice; the saved manager return register
receives the actual completion result.

- INT 0x80 operation 0x2a: install staged signed package; 0 success, -116
  stale version, -74 malformed/authentication/policy failure, -13 denied.
- Operation 0x2b: uninstall installed inactive identity; 0 success, -2
  not installed, -13 denied.
- Operation 0x2c: query; RAX state (0 absent, 1 installed, 2 tombstone,
  3 quarantined), RDX retained version, R8 rights.
- Storage failure latches registry closed; -5 is returned on unavailable
  registry. Native code does not blindly retry uncertain writes.

Transaction: invalidate inactive bank seal, flush, write nine body sectors,
flush, write new seal, flush, then publish the new supervisor active copy.
Mount independently validates both banks, generation parity, canonical
record shape, checksums and signatures. Two valid adjacent generations must
have monotone versions (equal permitted only install-to-tombstone). A dirty
bank without a usable peer quarantines its identity. Invalid newer storage
can fall back to the previous valid bank; this is recovery, not protection
against hostile disk rollback. Read-only mount never repairs or overwrites
banks. Per-identity private active storage is supervisor RW/NX; runtime code
copy becomes kernel R/NX before user RX mapping with no writable alias.

## Reproduction

From repository root, with QEMU/OVMF installed, set QEMU, QEMU_DATA,
QEMU_MODULE_DIR, OVMF_CODE and OVMF_VARS as necessary:

```sh
python os33c/repro_check.py
python os33c/vm_check.py
python os33c/vm_check.py --live-upgrade
python os33c/crash_check.py
python os33b2/vm_check.py --case cycle
(cd os33c && sha256sum -c SHA256SUMS)
```

`public_fixtures.json` contains public modulus/signatures only. The private
test key was generated transiently and not written. The verifier reconstructs
the exact body from archived literal code inputs and checks signatures with
an independent external crypto library. Every runtime fixture is absent
from the PE output. A separately supplied modulus can build a test image:
`python os33c/layout.py --modulus public-modulus.bin --mode launch --output BOOTX64.EFI`.

The external boot-test profiles have different pinned manager programs.
Switching profiles updates the pinned PZFS fixture and read-only stage input
only, preserving registry banks byte-for-byte. An additional identical
EFI/disk reboot is tested with no fixture alteration. This is not a claim that
a general-purpose native package import UI exists. The package registry
supports exactly two registered identities and two simultaneous runtime
slots, one executable page per application, and a fixed trusted public key.
Larger multi-segment executables, an extensible catalog, arbitrary native
package-source file handles, installed package key rotation/revocation,
SMP, production TPM/Secure Boot policy and physical power-loss
qualification remain separate gates.
