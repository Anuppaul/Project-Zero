# R32-A isolated service recovery — bounded boot-lab checkpoint

This is a separate unsigned PC/OVMF lab variant of R31-K, not a replacement for the R31-O-C signed Q35 release. The saved [architecture](../os31/TARGET-ARCHITECTURE.md) governs future work. The native opcodes in `layout.py` reuse the existing authenticated ring-3 scheduler and measured immutable PZFS loader; Python performs byte placement and external verification only.

The native supervisor admits the original two SDK applications and one diagnostic service, observes the service's private write and genuine #UD, closes its generation-1 grant, and requires the original cohort's complete cleanup. It captures historical receipts, reinitializes only the three resettable metadata pages, and admits only slot 2 again. The restarted service sees a fresh private data page and generation 2. Operation 0x23 passes existing caller/root authentication and then checks the supervisor-only generation, fixed subject and grant state. The old generation is denied; the current generation succeeds. After service completion the grant closes and all slot pages are scrubbed again. Exactly one restart is supported.

The VM verifier checks actual CPU interrupt traces, QMP physical memory, the previous SDK results, the final loader state, all VGA pixels, two UART replies, and unchanged PZFS media. Missing and altered packages fail closed. The result is a completed narrow diagnostic checkpoint, **not** the full R32 isolated persistent-service acceptance. There is no concurrent surviving ring-3 application or live post-ready recovery; the two SDK applications already completed. The rebootless restart is before desktop readiness. The grant is a test operation, not a general object-capability API.

## Run

From the repository root with the VM prerequisites described in R31-K:
```sh
python os32a/layout.py --output /tmp/pz-r32a
python os32a/vm_check.py
```
Use the existing QEMU/OVMF environment overrides if required. No compiler or assembler is involved. See [VM evidence](vm_check.log), [build reproducibility and TPM preflight](rebuild.log), and [research notes](../research/R32-A.md). The file hashes cover checked-in source and evidence; the generated EFI hash is in the rebuild log.
