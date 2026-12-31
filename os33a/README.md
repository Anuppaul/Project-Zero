# R33-A — post-ready application lifecycle

R33-A follows the [saved native architecture](../os31/TARGET-ARCHITECTURE.md) and preserves R32-C. This candidate reserves slot 2 at boot. The corresponding exact 192-byte PZFS package may already exist on disk, but its pages, root, capability and scheduler record are absent until the authenticated runtime manager requests admission. Slots 0 and 1 are the resident SDK worker and isolated manager/policy. All runtime instructions are literal x86-64 bytes. Python is external layout, verification and disposable signing only.

## Interface

The existing subject/object/generation/active/rights check authenticates every operation. The manager's resident-authorized object 3 now carries rights 16 (launch), 32 (close), 64 (query) in addition to its existing isolated recovery rights. No caller can pass an arbitrary physical address or change another slot.

| INT80 | Inputs | Result |
| --- | --- | --- |
| 0x27 | RCX=3, RDX=manager capability generation, RBX=expected previous application generation | queue one deferred-slot admission; 0 means request accepted, not application ready |
| 0x28 | same, RBX=exact live application generation | mark selected non-running application terminal for native cleanup |
| 0x29 | RCX=3, RDX=manager capability generation | RAX=last application generation; RDX=0 vacant, 1 live, 2 pending recovery, 3 last admission refused |

The resident processes the queued request after the authenticated manager returns to its slice boundary. The selected-slot loader validates the empty region, checks the exact package against the immutable resident allowlist, sets up private page tables and seals code. A successful manual admission advances the generation, seeds private data, creates the fresh capability and initializes a new execution context. Refused admissions retain the loader diagnostic (missing or altered), do not create a generation, capability, root or executable mapping, and can be retried without stale receipt contamination.

Close requires the exact live generation. It marks the selected non-running task terminal and invokes the existing reclamation path, which closes grants before revoking aliases and scrubbing seven pages. The manual close counter and heartbeat snapshot distinguish requested close from ordinary program completion. Relaunch after close obtains a new generation; a stale close cannot retire that new task. Faults after runtime admission retain R32-C's isolated policy decision, finite retries and deadline. Normal completion is reclaimed without automatic restart. The independent worker and manager keep their own mappings, stack and state throughout.

## Reproduce

From the repository root with the R31-K QEMU/OVMF prerequisites, and disposable R31-O signing prerequisites for the Q35 profile:

```sh
python os33a/layout.py --output /tmp/pz-r33a
python os33a/vm_check.py --case all
python os33a/q35_check.py
python os32c/vm_check.py --case normal
(cd os33a && sha256sum -c SHA256SUMS)
```

Six unsigned PC variants and the Q35 cycle variant are byte-reproducible. Archived [build hashes](rebuild.log), [actual PC VM evidence](verified_vm.log), [signed Q35 direct-resident evidence](q35_verified.log) and [R32-C regression](r32c_regression.log). The earlier eight-profile run is also retained as [initial full suite](final_vm.log); the final suite adds more exact TCG syscall assertions.

Scope: runtime admission of one fixed preauthorized application slot, not unrestricted installation, arbitrary signed manifest admission, dynamic slot allocation or arbitrary app launch endpoints. The firmware-signed Q35 direct resident is separate from TPM-backed signed release-manager qualification. The desktop startup summary purposely reflects two boot-admitted applications, not a live task manager. No OS gate-count promotion or production claim.
