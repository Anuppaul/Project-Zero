# R31-K — record-native application admission and SDK ABI

Literal x86-64 application and OS code; Python is external byte placement, test/model and verification only. No compiler, assembler or language VM. The original record-native OS remains independent of Linux and other OS runtimes.

![Actual QEMU scanout after application execution](apps-screen.png)

## Reproduce

Linux x86-64, Python 3, QEMU system x86 (tested 10.0.13) and OVMF. Run `sh os31k/verify.sh` with the same QEMU/OVMF variables as R31-J. Individual suites can also run separately. The inherited full regression had an intermittent R31-I persistence marker assertion on the initial replay; the exact suite passed on immediate rerun and pending suites passed separately. See logs; no test was silently skipped or rewritten to force a pass.

`python3 -B os31k/layout.py DIRECTORY` builds a deterministic EFI and 64 MiB GPT/FAT32 image. Decompress `project-zero-r31k.img.gz` for boot media; `pzapps.img.gz` is the separate, disposable 2 MiB PZFS application volume. Use the existing single-vCPU i440FX/OVMF, standard VGA, COM1, PS/2 and secondary IDE PZFS topology. `--app2-mode budget` or `--app2-mode calls` produces separate test-only immutable permit variants; default executable admits neither alternate app2 package. `--lab` retains the prior filesystem workload option.

## Application records and ABI

- PZAPP001, exactly 192 bytes: 8-byte magic, six little-endian u32 fields (version, ID, rights, code bytes, entry offset, reserved), then 160-byte literal code area with zero padding. Version 1, entry offset 0; exact immutable package allowlist, not signature authentication or an arbitrary code loader.
- Three boot-time slots; names app0.pza through app2.pza. Native PZFS lookup/read selects only the matching exact authorized package body. PZLOAD01 at report +0x38a000: admission mask/count, missing, rejected, cleaned count/mask, filesystem errors, per-slot status, rights, code length and file ID. Status 1 admitted, 2 missing, 3 refused, 4 filesystem error.
- Each 0x7000-byte slot begins at report +0x375000: four paging pages, private data, private stack and immutable code. Guard holes, shared supervisor-only kernel leaves, private user RX code and RW/NX data/stack, code backing supervisor RO/NX while admitted. Revoke all private mappings before unseal and scrub all seven pages. Slots do not survive the execution batch.
- PZAPSC01 at +0x373000 with execution records at +0x374000. Authenticated active app ID and CR3, separate scheduler, integer GPR/RFLAGS/IRET frames. Real PIT preemption, bounded 32 delivered ticks or 128 calls per app, software timeout reason 0x100, isolated real #UD diagnostic. A defensive invalid saved-context fallback exists, not separately exercised.
- PZASVC01 at +0x38c000, with per-slot 64-byte receipts from +0x100. INT 0x80: RAX operation, RDX data-page offset or published scalar, RCX byte/element count (zero for publish). SDK UTF-8 scalar count 0x20 (catalog ID106), u32-vector sum 0x21 (ID232), result publication 0x22. No arbitrary caller pointer; explicit permission masks [5,6,0] and authenticated identity. Invalid -22, denied -13. Yield and completion are independent execution operations.
- App0 publishes 10 Unicode scalars for “Zero বাংলা”; app1 publishes 8589934593 from a five-element unsigned u32 vector; app2 has no SDK authority and intentionally faults. Native resident desktop and UART expose the bounded completed/admitted count; the applications do not own independent windows.

## Evidence

`app_check.log`, `loader_check.log`, `service_check.log`, `service_vm_check.log`, `budget_check.log`, `calls_check.log`, `integration_check.log` and `media_check.log` are actual external test output. Initial regression failure and successful exact-suite retry/remainder are retained in `regression_initial.log`, `lifecycle_retry.log` and `regression_replay.log`. See [research evidence](../research/R31-K.md).

This is bounded OS-11, not a general executable ABI or production OS release: one CPU, three preauthorized boot-time packages, at most 160 code bytes each, one data/stack page each, integer context only, no arbitrary ELF/PE, dynamic admission, app-owned windows, SMP, or physical hardware acceptance. OS-12 remains open.
