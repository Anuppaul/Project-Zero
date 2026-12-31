# R33-B2 — native dynamic application pool

Preserves the [original architecture](../os31/TARGET-ARCHITECTURE.md). Four isolated scheduler slots are admitted under one resident: two boot identities, and two dynamically assigned runtime slots. Runtime identity does not determine a physical slot. The authenticated Ring 3 manager requests a package identity; the native resident selects the first vacant slot. It rejects invalid/duplicate identity (while capacity remains) and returns a distinct full-pool result when both are occupied. Two independently signed applications execute concurrently by time slicing on the same CPU, with independent private roots, stacks, code and data.

## Native ABI

The actual caller is authenticated by scheduler-selected physical root, record, object subject, generation, active bit and required right. Ordinary self-capability objects are slot 0–3; manager object 4 is valid only for the boot manager (slot 1). For manager operations RCX=4 and RDX=manager epoch. For self-capability calls RCX=self object and RDX=that slot's current generation.

| INT80 | Input | Result |
| --- | --- | --- |
| 0x23 | self object and epoch | use; foreign, stale or revoked denied |
| 0x26 | self object and epoch | revoke own grant |
| 0x27 | RBX=package identity | selected slot 2 or 3 (queued, not resident-ready); -11 full, -13 invalid/duplicate/denied |
| 0x28 | RBX=slot, RSI=exact live generation | selected nonrunning app marked terminal; native cleanup follows |
| 0x29 | RBX=slot | RAX=last generation, RDX=0 vacant, 1 live, 2 pending fault decision, 3 last admission refused |
| 0x24 | manager object and epoch | RAX=slot of pending fault or 0; RDX=exact generation, R8=fault reason if pending |
| 0x25 | RBX=slot, RSI=exact fault generation, R8=0 quarantine or 1 restart | exact qualified decision; stale, foreign and over-budget decisions denied |

A successful new admission verifies manifest/signature before building private mappings, increments slot generation, creates a new capability, and initializes fresh Ring 3 context. Identity and generation are separate; the user copy in private data is informational and cannot alter authority. The signed SDK permission bits are read only from the supervisor loader receipt. A runtime app cannot use another subject's grant. Every restart reauthenticates the signed package.

Faults are independently journaled per slot. The isolated manager polls and decides; the resident enforces exact generation, a 100-tick deadline, and a two-restart bound per manually admitted service. Denial/quarantine or expiry leaves the slot vacant. Normal exit never auto-restarts. Reclamation revokes the selected capability and user root, unseals the supervisor alias only after revocation, zeroes all seven private pages and clears only the selected scheduler/SDK record; surviving slots are neither remapped nor reset.

## Memory and media

The previous three-slot data region expands from 0x38d000 to 0x394000 bytes. Scheduler and private region base stay 0x373000 and 0x375000; each slot occupies 0x7000. Loader, lifecycle and SDK supervisor pages become 0x391000, 0x392000 and 0x393000. The runtime per-slot authority/recovery rows occupy journal +0x800 and +0x880. The layout still has exact supervisor-only aliases, no writable/executable page and no extra user mapping.

The eight-record PZFS volume contains root, two pinned boot packages, two 192-byte signed manifests named appa.pza/appb.pza, two 192-byte signature prefixes named appa.sig/appb.sig, and appt.sig (128 bytes: first app's 64-byte tail then second app's 64-byte tail). Both RSA signatures cover the exact independent 192-byte PZAPP002 record. Native lookup chooses names by requested identity, not slot. The same authorized identities, version floors and distinct SDK permission ceilings from R33-B1 apply. Signature parts are exact-length checked; failure in one identity does not admit it or invalidate the other identity's signed bytes. No private signing key is stored.

## Reproduce

From repository root with the inherited QEMU/OVMF requirements:

```sh
python os33b2/vm_check.py --case all
python os33b2/q35_check.py
python os33b2/repro_check.py
(cd os33b2 && sha256sum -c SHA256SUMS)
```

Python is external byte placement, disposable fixture signing, VM control and verification only. Native loader, scheduler, RSA, policy checks, resource authority, retirement and context switching execute direct literal x86-64 bytes. The public fixture JSON contains no private keys; do not use the fixture modulus for production trust.

## Scope

This gate implements dynamic allocation within a verified bounded pool of **two simultaneous runtime apps plus two boot services**, not unbounded processes or multicore execution. The storage catalogue, package size, signer and two signed identities are still provisioned for the lab. Dynamic installation, persistent package registry/key lifecycle/anti-rollback, arbitrary larger executable packages, additional device-resource classes and physical hardware qualification are not verified. The old desktop header is a startup boot cohort count, not a live process manager. Q35 is an enrolled direct-resident Secure Boot profile, not TPM-backed release-manager proof. R31-O trust remains open. No historical OS acceptance gate count promoted.

External direct image placement: `python os33b2/layout.py --modulus /path/to/public-modulus.bin --output /tmp/pz-r33b2.efi` (256-byte little-endian RSA public modulus).

**Final evidence:** [12 PC profiles](final_vm.log), [one enrolled Q35](q35.log), [three predecessor regressions](regression.log), [ten paired deterministic rebuilds](rebuild_final.log). All 16 final VM profiles passed. The firmware/VM wall time includes independent oracles, not isolated native scheduling latency.
