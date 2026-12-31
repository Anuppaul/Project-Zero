# R32-C — isolated recovery policy and bounded capability table

The [saved architecture](../os31/TARGET-ARCHITECTURE.md) moves ordinary recovery decisions outside the privileged core while retaining kernel authority over actual resource changes. This candidate keeps the R32-B resident, selected-slot loader and time-slice mechanism. It adds a separately admitted Ring 3 policy package in slot 1, a persistent SDK worker in slot 0 and restartable service in slot 2. All runtime instructions are literal x86-64 bytes; Python performs external layout, VM observation and disposable signing only.

## Native record interfaces

Four 64-byte capability records live in supervisor-only memory: subject, object, generation, rights, active flag, successful use/revoke count and two reserved qwords. Self objects 0–2 carry use and self-revoke rights. Object 3 belongs to the isolated policy subject and carries poll and decide rights. The original scheduler authenticates the caller's root, frame, admitted slot and current record. The new table checks full-width object bounds, subject, object identity, generation, active state and the requested operation's rights before action.

| INT80 operation | Input | Output/action |
| --- | --- | --- |
| 0x23 | RCX object, RDX capability generation | use diagnostic object (0 or -13) |
| 0x24 | RCX policy object, RDX capability generation | positive pending token in RAX, reason in RDX; zero if absent/expired |
| 0x25 | RCX policy object, RDX capability generation, RBX event token, RSI action | 0 quarantine, 1 restart; invalid, foreign, stale, duplicate or expired decision rejected |
| 0x26 | RCX self object, RDX capability generation | close that capability, subsequent use/revoke denied |

After an actual service fault the core first closes the capability, validates/revokes the selected mappings and scrubs all seven pages. It then offers a pending event with the exact generation token, fault reason and 100-tick deadline. No automatic restart is performed. The isolated policy polls and chooses restart or quarantine; normal policy checks #UD/watchdog reasons and the two-retry policy. The core validates one unexpired decision, constrains the maximum retries, and consumes it once. A restart loads the exact package, advances the generation and reopens its fresh self capability. A quarantine or timeout leaves the slot entirely unmapped and closed. The policy itself cannot directly access the kernel journal, physical memory or loader. If it is absent, faulted, or nonresponsive, the core fails closed, not by silently choosing to restart.

## Reproduce

From repository root with R31-K QEMU/OVMF prerequisites, and R31-O disposable signing tools for the Q35 profile:

```sh
python os32c/layout.py --output /tmp/pz-r32c
python os32c/vm_check.py --case all
python os32c/q35_check.py
python os32b/vm_check.py --case normal
(cd os32c && sha256sum -c SHA256SUMS)
```

Eight unsigned PC variants and the Q35 normal variant rebuild byte-identically. [Build hashes](rebuild.log), [actual PC VM evidence](final_vm.log), [signed Q35 direct resident evidence](q35_check.log) and [R32-B regression](r32b_regression.log) are archived. A disposable Secure Boot signature varies per test run.

The bounded milestone demonstrates independent recovery policy and table-based capability enforcement. It is not a general capability allocation/delegation API. The policy slot is statically trusted by the resident allowlist; its own fault causes closure, not a second policy restart. The event channel has one outstanding service fault, no arbitrary dynamic app/package launch, no concurrent device/DMA recovery, no production trust anchor, and no positive TPM-backed release-manager chain. R32-B's two-worker SDK fixture is preserved separately; R32-C substitutes the isolated supervisor for the second SDK worker. The old OS acceptance count is unchanged.
