# R31-B · Project Zero resident entry

This lab image boots through x64 UEFI and stays in its own polling loop. After a successful `ExitBootServices` it switches to a private 64 KiB stack, revalidates the physical map and services COM1 requests using the R31-A authority, dispatch and queue code. It uses the firmware's existing identity mapping for now. [Gate ledger](../os31/ARCHITECTURE.md) · [Results](../research/R31-B.md) · [Raw log](verification.log)

## Replay on Linux x86-64

Use an isolated VM with unsigned, non-Secure-Boot OVMF, one virtual CPU and TCG. No KVM, physical disk, network interface, privileged host install or persistent NVRAM is required by the tests. Keep this experimental image off physical boot media.

From the repository root with Python 3.12, QEMU system x86 and OVMF available, run

```sh
(cd os31b && sha256sum -c SHA256SUMS)
sh os31b/verify.sh
```

The default firmware files are `/usr/share/OVMF/OVMF_CODE_4M.fd` and `/usr/share/OVMF/OVMF_VARS_4M.fd`. Override `QEMU`, `OVMF_CODE`, `OVMF_VARS` and, if needed, `QEMU_DATA` with local paths. The harness copies the variable store and uses a temporary snapshot of the disk. It needs local FIFOs and Linux executable memory for host tests. All inputs are local. Missing VM tools cause a failed run. The debugger tests assume the preferred PE load base at 4 MiB as observed with the recorded firmware. The ordinary q35 runs discover the actual load address.

For a serial-only black-box test on emulated i440FX/IDE, run `python3 -B os31b/serial_check.py`. It deliberately terminates QEMU after verifying all replies. The signal 15 diagnostic is host teardown. To rebuild just the two binary files, run `python3 -B os31b/layout.py /path/to/existing/output/directory`. The layout tool places literal bytes, fixes offsets, embeds the unchanged [R31-A payload](../os31/payload.bin) once and packs the PE and GPT/FAT32 disk. It does not emit a Python runtime. No compiler or assembler is needed.

## Transition

Firmware calls use the Microsoft x64 ABI. The loader validates the PE relocation anchor, table signatures, minimum sizes, reserved fields and required entry pointers. Firmware must supply mapped, trustworthy tables. The loader accepts version 1 descriptors with a multiple-of-eight stride in 40..4096 and a nonempty map of up to 65,536 bytes. The existing native consumer verifies physical ranges and the queue contract. The last map key goes directly to the firmware exit call with no intervening firmware call.

Before an exit attempt, errors return to UEFI. After the first attempt, only an invalid key causes a fresh map capture and another exit attempt, up to four attempts total. Terminal failure records the status and halts with maskable interrupts disabled. The success branch clears IF and DF, installs the private stack and drops protocol pointers from the handoff. No Linux or firmware service runs in the resident loop.

### Image-owned state

Offsets are bytes relative to the start of the writable PE data section. The section is 0x22000 bytes long, with a 256-byte initialized prefix and zero-fill.

| Offset | Meaning |
|---|---|
| 0..95 | [PZBOOT01](../os31-boot/README.md) during admission. Upon successful exit, system table, handle and Boot Services fields become zero. Flags become 12 (map validated and ownership acquired). |
| 96 | Relocated self-anchor |
| 104, 112, 120 | Exit attempts, last failed exit status and corresponding captured key |
| 128 | Phase. 1 means stack switched, 2 means serial ready, all ones means terminal failure |
| 136, 144, 152 | Initial private RSP, RFLAGS and inherited CR3 |
| 160, 168, 176, 184 | Poll iterations, completed events, rolling value and denied requests, all u64 |
| 192..255 | [PZMEM001](../os31/ABI.md) computed again on the private stack |
| 0x100..0x100ff | Firmware map buffer |
| 0x11000..0x11fff | Queue, request, selected record and response |
| 0x12000..0x21fff | Descending stack, initially empty at 0x22000 |

### Resident protocol

The guest announces readiness on COM1 (115200 8N1). Send one byte and wait for one 32-byte response before sending another. Bytes 1..255 submit an event with the byte as its ID and the current completed count as its ready tick. The dispatcher checks subject 1's permission, then the consumer checks every field returned by the queue. Zero exercises subject 2's denial and leaves the sequence and value unchanged. This is a local fixture for exercising the event path. It offers no identity authentication or access isolation.

Each response contains ASCII `PZACK002` and three little-endian u64 fields (input, completed count, rolling value). Both counters start at zero. After a successful take, advance the count and compute `value = (rol64(value XOR input, 7) + count) mod 2^64`. UART line errors, a bounded transmit timeout or inconsistent state cause terminal failure. The protocol provides neither retransmission nor burst buffering.

Port 0xe9 provides VM diagnostics. `PZLIVE02` carries the record address, original table address and PE entry address. `PZFAIL02` carries status, attempt count and record address. Each field is u64. The verifier checks CPU state, firmware-owned data and guest memory independently of these markers.

## Boundary

Single-core, polling only. No kernel-owned page tables, guarded stack, interrupt handlers, preemption, hardware isolation, general device services or physical-machine qualification. The next declared gate is OS-03, protected memory management.
