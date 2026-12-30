# R31-A firmware-entry snapshot (PZBOOT01)

Original literal x86-64 EFI application foundation, not a certified firmware
boot or resident OS. Python builds PE metadata and patches relative
displacements around hand-authored instruction bytes. No import table,
OS-host runtime, compiler or assembler output. PE32+, AMD64, EFI application.
Four sections: RX code, R constants, RW/NX record+map, R relocation data.
A DIR64 self-anchor exposes missed relocation to native entry.

Build reference: python3 -B os31-boot/build.py os31-boot/BOOTX64.EFI

Build integrated: python3 -B os31-boot/build.py os31-boot/INTEGRATED.EFI --payload os31/payload.bin

The packer accepts a conforming position-independent raw x86-64 payload up
to 65,536 bytes, and does not prove arbitrary executable semantics.
Reference payload returns EFI_SUCCESS. Integrated payload is the original
Project Zero native handoff consumer.

Entry validates EFI_SYSTEM_TABLE and EFI_BOOT_SERVICES signatures,
minimum header sizes, reserved fields and mandatory GetMemoryMap pointer.
Firmware pointers are trusted according to EFI execution context; arbitrary
malicious address safety and table CRC verification are not claimed.
Optional console output occurs before map capture. GetMemoryMap receives
a bounded aligned 65,536-byte buffer. Nonzero firmware status (including
BUFFER_TOO_SMALL or warnings) returns unchanged. Successful metadata
requires nonzero map bytes <=65,536, stride 40..4096 divisible by 8, exact
descriptor count and version 1. Physical and virtual starts must be
page-aligned, page counts nonzero, exclusive physical end representable.
Unknown types are retained, but no ownership or usable-memory inference
is made in the entry (separate payload validates resources).

## Native handoff ABI

Microsoft x64 ABI, RCX=record pointer, RDX=map pointer, R8=map bytes,
R9=descriptor stride. Caller supplies 32-byte shadow space and normal
16-byte call alignment. Consumer preserves Win64 nonvolatile registers
and returns EFI_STATUS in RAX. Record/map are readonly by consumer
contract, despite RW image pages for construction. Pointers remain valid
during invocation; image reclamation after returning belongs to firmware.

| Offset | Width | Value |
|---:|---:|---|
| 0 | 8 | ASCII PZBOOT01 |
| 8 | 4 | version=1 |
| 12 | 4 | bytes=96 |
| 16 | 8 | EFI_SYSTEM_TABLE pointer |
| 24 | 8 | EFI_HANDLE |
| 32 | 8 | map pointer |
| 40 | 8 | used map bytes |
| 48 | 8 | map key |
| 56 | 8 | descriptor stride |
| 64 | 4 | descriptor version |
| 68 | 4 | validated descriptor count |
| 72 | 8 | status, zero on payload entry, overwritten with return EFI_STATUS |
| 80 | 8 | EFI_BOOT_SERVICES pointer |
| 88 | 8 | flags: bit0 table admission/boot services active; bit1 console succeeded; bit2 map structurally validated |

Header failures return EFI_INVALID_PARAMETER. Malformed successful map
responses return EFI_COMPROMISED_DATA. Inconsistent self-anchor returns
EFI_LOAD_ERROR without constructing the record. Capture failures never call
the consumer. No ExitBootServices, interrupt setup, page-table replacement
or resource activation occurs. Map key is a snapshot, not authorization for
later ExitBootServices.

## Verification

Run python3 -B os31-boot/verify.py. External verifier maps sections, applies
DIR64 relocation, and establishes actual mmap RX/RO/RW page permissions
and outer inaccessible guard pages. Literal test thunks bridge SysV into
Win64 and back to independent EFI fixture callbacks. Exact PE entry bytes
execute natively on x86-64. A literal status probe checks consumer call
arguments. Success cases cover maximum 64KiB map, 40-byte stride, optional
console; refusals cover missed relocation, malformed headers, firmware
errors, metadata, descriptor alignment and arithmetic overflow.

Run python3 -B os31-boot/verify.py --image os31-boot/INTEGRATED.EFI --integrated
to verify the actual integrated image: normal map, no-console map, and
overlap refusal in native payload. This is host execution, not firmware boot.

QEMU, OVMF, Bochs and /dev/kvm absent in this executor; real UEFI execution
is a pending acceptance witness. Future authorized host must put exact
image at EFI/BOOT/BOOTX64.EFI on bootable FAT ESP, validate firmware-origin
report without mock callbacks and capture results.
