# R31-O-C — counter-directed signed policy transactions in a disposable lab

This implements the first part of the [target architecture](../os31/TARGET-ARCHITECTURE.md) after commit 4ea9a89369023e1ea23903da214a700a84e9c7d5. Scope is the three existing signed policy epochs, two release keys and two exact resident versions. The previous R31-N fixture and prior release images are unchanged.

## Wire correction

The older synthetic password-session fixture encoded a zero attribute byte. Real libtpms replies to the fixed commands have a zero-length nonce, continueSession set and a zero-length HMAC. The former parser rejected successful replies. The literal x86-64 parser now checks the exact five-byte trailer 00 00 01 00 00. The [parser test](../os31o/tpm_cpu_check.py) includes captured 19- and 29-byte replies and rejects the old all-zero trailer. See the TCG [TPM Library, Part 1, password authorization response](https://trustedcomputinggroup.org/wp-content/uploads/Trusted-Platform-Module-2.0-Library-Part-1-Architecture_Version-185_pub.pdf#page=114).

## Control flow and ownership

The native [policy variant](../os31o/authority_o.py) uses the existing manager, release engine, native RSA verifier and signed policy format. After authenticating both sectors, [the selector](../os31o/anchor_select.py) accepts the exact policy matching the independent counter. A valid staged successor grants no new rights. Empty install media require an explicitly initialized lab counter at 1. The guest cannot define or reset the index.

| Signed slots A, B | Counter | Effective key rights |
| --- | --- | --- |
| 1, empty | 1 | A |
| 1, 2 | 1 | A |
| 1, 2 | 2 | A and B |
| 3, 2 | 2 | A and B |
| 3, 2 | 3 | B |

The manager checks the active release before rotation or revocation. Authenticate the successor, revalidate the current counter, write the alternate sector, flush, verify all 512 bytes, check the counter again, request one increment and confirm the new value. Only then publish the new in-memory policy. On error clear rights and require a fresh read. A torn or malformed nonempty slot fails closed and may require recovery. Single writer and a trusted lab transport are assumptions.

## Actual Q35 execution

[14 VM cases](../os31o/counter_vm.log) passed with full target byte comparisons. One TCG2 build refused on a machine without a TPM. The other 13 used the dedicated COM2 lab image with one independent libtpms engine kept running across fresh QEMU processes. There were two forced QEMU process terminations.

1. After a verified policy write and before the increment, the engine still reported 1. B remained unauthorized, A booted with the full SDK oracle, and a fresh explicit rotation advanced to 2 once. An old epoch 1 disk was refused.
2. After the next increment and before its response, the engine reported 3. Repeating the revocation request left the counter at 3. The previous epoch 2 disk, rollback to revoked A and a corrupted policy were refused. B booted with the full SDK oracle. Both resident checks included live COM1 acknowledgement and all 307,200 VGA pixels.

The first development runs saw OVMF console bytes on COM2 and an incomplete UART reply. The final lab transport frames each command, paces reply chunks and saves/restores the guest interrupt flag around bounded test transfers. The harness checks policy failure state separately from transport failure. Only the final completed run is counted. Process termination leaves the host page cache and TPM engine alive.

## Verification and limits

[Adapter test](../os31o/counter_abi_check.log) exercises the native TCG2 call path on CPU with synthetic EFI function tables and captured libtpms replies. It checks the GUID, protocol pointer, command, fifth argument, result, and error paths. [Timing](../os31o/counter_bench.log) compares the two signed-policy open routines with RAM fixtures in alternating order. The benchmark excludes hardware, TPM transport and firmware. No speed or production security claim follows from it.

- [137 parser checks](../os31o/tpm_cpu_check.log) and [343 selector cases](../os31o/anchor_select_check.log).
- [86 native CPU scenarios](../os31o/counter_cpu_check.log) combine signed sectors with RAM-backed I/O. These include failure injection at ten I/O boundaries for each transition, a lost increment response, counter drift, wrong active release and corrupted records.
- The [transport emitter](../os31o/counter_io.py) produces separate native TCG2 and test-only COM2 variants. There is no runtime downgrade between them. The [VM harness](../os31o/counter_vm.py) uses temporary enrolled firmware keys and disposable state. The test adapter relays exact read/increment commands to libtpms. Only the external fixture performs setup. It can terminate the VM at a counter request boundary. The guest owns signature checks, disk mutation, parsing, selection and authorization.
- The [TCG2 retry](../os31o/tcg2_retry.log) confirms missing TPM refusal and the swtpm Unix socket failure on this executor. The COM2 fixture has no authenticated channel. An empty lab owner password and fixed index do not establish production authority. Never use this experiment with a physical TPM.

The acceptance ledger is unchanged. Pending work includes positive TCG2 with persistent independently protected state, authenticated enrollment and counter identity, reset/replacement handling, release-generation protection within a policy epoch, joint disk/virtual-TPM rollback resistance and physical durability. There is no claim of universal crash recovery or production anti-replay.
